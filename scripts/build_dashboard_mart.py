"""One-time ETL builder: converts raw Instacart CSVs into compact Parquet marts for Streamlit.

Generates inside data/artifacts/:
1. product_catalog.parquet       - Official mapping of all 49,688 products (name, department, aisle)
2. holdout_sample_users.parquet  - 300 real Hold-Out users (SEED=42, HOLDOUT_FRAC=0.20) with exact
                                   37 Pipeline.ipynb features + ground-truth label for live XGBoost & TreeSHAP.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "instacart-market-basket"
ART_DIR = ROOT_DIR / "data" / "artifacts"

SEED = 42
HOLDOUT_FRAC = 0.20
DECAY = 0.80
N_SAMPLE_USERS = 300


def build_product_catalog() -> pd.DataFrame:
    products = pd.read_csv(
        RAW_DIR / "products.csv",
        dtype={"product_id": "int32", "product_name": "string", "aisle_id": "int16", "department_id": "int8"},
    )
    aisles = pd.read_csv(RAW_DIR / "aisles.csv", dtype={"aisle_id": "int16", "aisle": "string"})
    departments = pd.read_csv(
        RAW_DIR / "departments.csv", dtype={"department_id": "int8", "department": "string"}
    )
    catalog = (
        products.merge(departments, on="department_id", how="left")
        .merge(aisles, on="aisle_id", how="left")
        [["product_id", "product_name", "department_id", "department", "aisle_id", "aisle"]]
    )
    out_path = ART_DIR / "product_catalog.parquet"
    catalog.to_parquet(out_path, index=False)
    print(f"[OK] product_catalog.parquet: {len(catalog):,} rows ({out_path.stat().st_size / 1024:.1f} KB)")
    return catalog


def select_holdout_users(orders: pd.DataFrame) -> tuple[list[int], pd.DataFrame]:
    target_orders = (
        orders.loc[
            orders["eval_set"] == "train",
            [
                "order_id",
                "user_id",
                "order_number",
                "order_dow",
                "order_hour_of_day",
                "days_since_prior_order",
                "cum_days",
            ],
        ]
        .rename(
            columns={
                "order_id": "target_order_id",
                "order_number": "target_order_number",
                "order_dow": "tgt_dow",
                "order_hour_of_day": "tgt_hour",
                "days_since_prior_order": "tgt_gap",
                "cum_days": "tgt_cum_days",
            }
        )
        .reset_index(drop=True)
    )

    # Exact Pipeline.ipynb split (SEED=42, HOLDOUT_FRAC=0.20)
    cohort_users = np.array(sorted(target_orders["user_id"].unique()))
    rng = np.random.RandomState(SEED)
    shuffled = cohort_users.copy()
    rng.shuffle(shuffled)
    n_hold = int(len(shuffled) * HOLDOUT_FRAC)
    hold_users = set(shuffled[:n_hold].tolist())
    print(f"[INFO] Cohort={len(cohort_users):,} | Hold-Out={len(hold_users):,}")

    # Pin showcase users from Pipeline.ipynb (User #1 & #114641) + stratified hold-out sample across 4 segments
    hold_meta = target_orders[target_orders["user_id"].isin(hold_users)].copy()
    hold_meta["n_prior"] = hold_meta["target_order_number"] - 1
    hold_meta["seg"] = pd.cut(
        hold_meta["n_prior"],
        bins=[0, 5, 15, 30, 200],
        labels=["Ringan (3-5)", "Menengah (6-15)", "Aktif (16-30)", "Sangat Aktif (>30)"],
    )

    pinned = [u for u in [1, 114641, 49973] if u in hold_users]
    remaining_needed = N_SAMPLE_USERS - len(pinned)
    per_seg = remaining_needed // 4

    rng_pick = np.random.RandomState(SEED)
    picked: list[int] = list(pinned)
    for seg_label in ["Ringan (3-5)", "Menengah (6-15)", "Aktif (16-30)", "Sangat Aktif (>30)"]:
        pool = hold_meta.loc[
            (hold_meta["seg"] == seg_label) & (~hold_meta["user_id"].isin(picked)), "user_id"
        ].values
        k = min(per_seg, len(pool))
        chosen = rng_pick.choice(pool, size=k, replace=False).tolist()
        picked.extend(chosen)

    # Top up if rounding left < N_SAMPLE_USERS
    if len(picked) < N_SAMPLE_USERS:
        pool = hold_meta.loc[~hold_meta["user_id"].isin(picked), "user_id"].values
        extra = rng_pick.choice(pool, size=N_SAMPLE_USERS - len(picked), replace=False).tolist()
        picked.extend(extra)

    # Keep pinned users first (User #1 default), rest sorted numerically
    rest_sorted = sorted(u for u in picked if u not in pinned)
    final_uids = pinned + rest_sorted
    return final_uids, target_orders[target_orders["user_id"].isin(final_uids)].reset_index(drop=True)


def build_holdout_sample_mart(catalog: pd.DataFrame) -> pd.DataFrame:
    t0 = time.time()
    print("[STEP] Loading orders.csv ...")
    orders = pd.read_csv(
        RAW_DIR / "orders.csv",
        dtype={
            "order_id": "int32",
            "user_id": "int32",
            "eval_set": "category",
            "order_number": "int16",
            "order_dow": "int8",
            "order_hour_of_day": "int8",
            "days_since_prior_order": "float32",
        },
    )
    orders = orders.sort_values(["user_id", "order_number"]).reset_index(drop=True)
    orders["cum_days"] = (
        orders["days_since_prior_order"].fillna(0).groupby(orders["user_id"]).cumsum().astype("float32")
    )

    sample_uids, target_orders = select_holdout_users(orders)
    uid_set = set(sample_uids)

    orders_prior = orders.loc[
        (orders["eval_set"] == "prior") & (orders["user_id"].isin(uid_set)),
        ["order_id", "user_id", "order_number", "days_since_prior_order", "cum_days"],
    ].reset_index(drop=True)
    prior_order_ids = set(orders_prior["order_id"].tolist())
    print(f"[STEP] Streaming order_products__prior.csv for {len(sample_uids)} users ({len(prior_order_ids):,} prior orders) ...")

    chunks = []
    for chunk in pd.read_csv(
        RAW_DIR / "order_products__prior.csv",
        dtype={"order_id": "int32", "product_id": "int32", "add_to_cart_order": "int16", "reordered": "int8"},
        chunksize=2_500_000,
    ):
        sub = chunk[chunk["order_id"].isin(prior_order_ids)]
        if not sub.empty:
            chunks.append(sub)
    op_prior = pd.concat(chunks, ignore_index=True)
    print(f"[INFO] Filtered prior items: {len(op_prior):,} rows ({time.time() - t0:.1f}s)")

    prior = (
        op_prior.merge(orders_prior[["order_id", "user_id", "order_number", "cum_days"]], on="order_id", how="inner")
        .merge(catalog[["product_id", "aisle_id", "department_id"]], on="product_id", how="left")
        .merge(target_orders[["user_id", "target_order_number"]], on="user_id", how="left")
    )
    prior["orders_back"] = (prior["target_order_number"] - 1 - prior["order_number"]).astype("int16")
    prior = prior.drop(columns="target_order_number")

    # Exact product-level interval & recency weights from Pipeline.ipynb Cell 16
    prior = prior.sort_values(["user_id", "product_id", "order_number"]).reset_index(drop=True)
    u, p, c = prior["user_id"].values, prior["product_id"].values, prior["cum_days"].values
    same = (u[1:] == u[:-1]) & (p[1:] == p[:-1])
    interval = np.full(len(prior), np.nan, dtype="float32")
    interval[1:] = np.where(same, c[1:] - c[:-1], np.nan)
    prior["interval"] = interval
    prior["w"] = (DECAY ** prior["orders_back"].astype("float32")).astype("float32")
    for k in (1, 3, 5):
        prior[f"in_last{k}"] = (prior["orders_back"] < k).astype("int8")

    # 1. User x Product features (exact Pipeline.ipynb Cell 22)
    up = (
        prior.groupby(["user_id", "product_id"], sort=False)
        .agg(
            up_orders=("order_id", "count"),
            up_first_order=("order_number", "min"),
            up_last_order=("order_number", "max"),
            up_last_day=("cum_days", "max"),
            up_avg_cart_pos=("add_to_cart_order", "mean"),
            up_interval_mean=("interval", "mean"),
            up_interval_std=("interval", "std"),
            up_interval_min=("interval", "min"),
            up_recency_w=("w", "sum"),
            up_in_last1=("in_last1", "sum"),
            up_in_last3=("in_last3", "sum"),
            up_in_last5=("in_last5", "sum"),
        )
        .reset_index()
    )

    # 2. User-level features
    n_prior = target_orders.set_index("user_id")["target_order_number"] - 1
    order_sizes = prior.groupby("order_id").size()
    orders_prior = orders_prior.assign(basket=orders_prior["order_id"].map(order_sizes))
    gaps = orders_prior.loc[orders_prior["order_number"] > 1].groupby("user_id")["days_since_prior_order"].agg(
        ["mean", "std"]
    )
    user_f = pd.DataFrame(
        {
            "user_n_prior": n_prior,
            "user_gap_mean": gaps["mean"],
            "user_gap_std": gaps["std"],
            "user_basket_mean": orders_prior.groupby("user_id")["basket"].mean(),
            "user_reorder_ratio": prior.groupby("user_id")["reordered"].mean(),
            "user_n_products": up.groupby("user_id").size(),
            "user_total_items": prior.groupby("user_id").size(),
        }
    )
    user_f["user_reorders_per_order"] = prior.groupby("user_id")["reordered"].sum() / user_f["user_n_prior"]
    user_f = user_f.reset_index().rename(columns={"index": "user_id"})

    tot = user_f.set_index("user_id")["user_total_items"]
    ud = prior.groupby(["user_id", "department_id"]).size().rename("n").reset_index()
    ud["user_dept_share"] = (ud["n"] / ud["user_id"].map(tot)).astype("float32")
    ua = prior.groupby(["user_id", "aisle_id"]).size().rename("n").reset_index()
    ua["user_aisle_share"] = (ua["n"] / ua["user_id"].map(tot)).astype("float32")

    # 3. Assemble candidate matrix
    cand = (
        up.merge(user_f.drop(columns="user_total_items"), on="user_id", how="left")
        .merge(catalog[["product_id", "product_name", "aisle_id", "aisle", "department_id", "department"]], on="product_id", how="left")
        .merge(ud[["user_id", "department_id", "user_dept_share"]], on=["user_id", "department_id"], how="left")
        .merge(ua[["user_id", "aisle_id", "user_aisle_share"]], on=["user_id", "aisle_id"], how="left")
        .merge(
            target_orders[["user_id", "target_order_id", "target_order_number", "tgt_dow", "tgt_hour", "tgt_gap", "tgt_cum_days"]],
            on="user_id",
            how="left",
        )
    )
    cand["up_order_share"] = (cand["up_orders"] / cand["user_n_prior"]).astype("float32")
    cand["up_orders_since_last"] = (cand["target_order_number"] - 1 - cand["up_last_order"]).astype("int16")
    cand["up_days_since_last"] = (cand["tgt_cum_days"] - cand["up_last_day"]).astype("float32")
    cand["up_first_order_rel"] = (cand["up_first_order"] / cand["user_n_prior"]).astype("float32")
    cand["up_due_ratio"] = np.where(
        cand["up_interval_mean"] > 0,
        cand["up_days_since_last"] / cand["up_interval_mean"],
        np.nan,
    ).astype("float32")

    # 4. Attach dev-sterile product & PHI features from feature_store_products.parquet
    prod_fs = pd.read_parquet(ART_DIR / "feature_store_products.parquet")
    cand = cand.merge(prod_fs, on="product_id", how="left")

    # Fill rare products unseen in dev using global medians/defaults
    defaults = {
        "prod_n_items": 0,
        "prod_n_buyers": 0,
        "prod_avg_cart_pos": float(prod_fs["prod_avg_cart_pos"].mean()),
        "prod_reorder_rate": float(prod_fs["prod_reorder_rate"].mean()),
        "prod_habitual_ratio": float(prod_fs["prod_habitual_ratio"].mean()),
        "prod_biweekly_regularity": float(prod_fs["prod_biweekly_regularity"].mean()),
        "prod_phi": float(prod_fs["prod_phi"].mean()),
        "prod_has_reorder": 0,
        "prod_quadrant": 1,
    }
    for col, val in defaults.items():
        if cand[col].isna().any():
            cand[col] = cand[col].fillna(val)

    # 5. Attach ground-truth label from order_products__train.csv
    op_train = pd.read_csv(
        RAW_DIR / "order_products__train.csv",
        dtype={"order_id": "int32", "product_id": "int32", "add_to_cart_order": "int16", "reordered": "int8"},
    )
    tp = (
        op_train.merge(target_orders[["target_order_id", "user_id"]], left_on="order_id", right_on="target_order_id", how="inner")
        [["user_id", "product_id"]]
        .assign(label=np.int8(1))
    )
    cand = cand.merge(tp, on=["user_id", "product_id"], how="left")
    cand["label"] = cand["label"].fillna(0).astype("int8")

    # Downcast cleanly
    for col in cand.select_dtypes("float64").columns:
        cand[col] = cand[col].astype("float32")
    for col in ["prod_n_items", "prod_n_buyers"]:
        cand[col] = cand[col].astype("int32")
    for col in ["prod_has_reorder", "prod_quadrant", "up_in_last1", "up_in_last3", "up_in_last5"]:
        cand[col] = cand[col].astype("int8")
    for col in ["user_n_prior", "user_n_products", "up_orders"]:
        cand[col] = cand[col].astype("int16")

    # Keep canonical columns: metadata + 37 exact model features + label
    model_cfg = json.loads((ART_DIR / "model_config_v2.json").read_text(encoding="utf-8"))
    features: list[str] = model_cfg["features"]
    keep_cols = ["user_id", "product_id", "product_name", "department", "aisle", "label"] + features
    # Preserve unique columns in exact order
    seen = set()
    ordered_cols = []
    for col in keep_cols:
        if col not in seen:
            ordered_cols.append(col)
            seen.add(col)

    cand = cand[ordered_cols].copy()

    # Verify exact live XGBoost match on User #1 Soda & User #114641 Soda!
    booster = xgb.Booster()
    booster.load_model(str(ART_DIR / "xgb_reorder_v2.json"))
    X = cand[features].copy()
    X["aisle_id"] = pd.Categorical(X["aisle_id"].astype("int16"), categories=np.arange(1, 135, dtype="int16"))
    X["department_id"] = pd.Categorical(X["department_id"].astype("int8"), categories=np.arange(1, 22, dtype="int8"))
    X["prod_quadrant"] = pd.Categorical(X["prod_quadrant"].astype("int64"), categories=[0, 1, 2, 3])
    cand["p_xgboost"] = booster.predict(xgb.DMatrix(X, enable_categorical=True)).astype("float32")
    cand["p_heuristik"] = np.clip(cand["up_recency_w"].values * (1.0 - DECAY), 0.0, 1.0).astype("float32")

    u1_soda = cand[(cand["user_id"] == 1) & (cand["product_id"] == 196)]["p_xgboost"]
    u114_soda = cand[(cand["user_id"] == 114641) & (cand["product_id"] == 196)]["p_xgboost"]
    if not u1_soda.empty:
        print(f"[VERIFY] User #1 Soda p_xgb = {float(u1_soda.iloc[0]):.4f} (Pipeline.ipynb = 0.8961)")
    if not u114_soda.empty:
        print(f"[VERIFY] User #114641 Soda p_xgb = {float(u114_soda.iloc[0]):.4f} (Pipeline.ipynb = 0.9483)")

    # Preserve User #1 & #114641 ordering cleanly
    uid_rank = {uid: i for i, uid in enumerate(sample_uids)}
    cand["_uid_order"] = cand["user_id"].map(uid_rank)
    cand = cand.sort_values(["_uid_order", "p_xgboost"], ascending=[True, False]).drop(columns="_uid_order").reset_index(drop=True)

    out_path = ART_DIR / "holdout_sample_users.parquet"
    cand.to_parquet(out_path, index=False)
    print(
        f"[OK] holdout_sample_users.parquet: {cand['user_id'].nunique()} users | "
        f"{len(cand):,} candidate rows ({out_path.stat().st_size / (1024 * 1024):.2f} MB) | "
        f"elapsed {time.time() - t0:.1f}s"
    )
    return cand


if __name__ == "__main__":
    cat = build_product_catalog()
    build_holdout_sample_mart(cat)
