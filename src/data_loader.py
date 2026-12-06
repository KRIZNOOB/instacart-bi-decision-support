from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st
import xgboost as xgb

from src.config import ARTIFACTS_DIR, QUADRANT_MAP, QUADRANT_SHORT, ROOT_DIR

# Fallback curated lookup used only if product_catalog.parquet and raw CSVs are both absent
KNOWN_PRODUCT_CATALOG: dict[int, tuple[str, str, int, str, int]] = {
    24852: ("Banana", "produce", 4, "fresh fruits", 24),
    13176: ("Bag of Organic Bananas", "produce", 4, "fresh fruits", 24),
    21137: ("Organic Strawberries", "produce", 4, "fresh fruits", 24),
    21903: ("Organic Baby Spinach", "produce", 4, "packaged vegetables fruits", 123),
    47626: ("Large Lemon", "produce", 4, "fresh fruits", 24),
    26209: ("Limes", "produce", 4, "fresh fruits", 24),
    47209: ("Organic Hass Avocado", "produce", 4, "fresh fruits", 24),
    16797: ("Strawberries", "produce", 4, "fresh fruits", 24),
    47766: ("Organic Avocado", "produce", 4, "fresh fruits", 24),
    39275: ("Organic Blueberries", "produce", 4, "packaged vegetables fruits", 123),
    5514: ("Organic Homogenized Whole Milk", "dairy eggs", 16, "milk", 84),
    196: ("Soda", "beverages", 7, "soft drinks", 77),
    10258: ("Pistachios", "snacks", 19, "nuts seeds dried fruit", 117),
    12427: ("Original Beef Jerky", "snacks", 19, "popcorn jerky", 23),
    13032: ("Cinnamon Toast Crunch", "breakfast", 14, "cereal", 121),
    25133: ("Organic String Cheese", "dairy eggs", 16, "packaged cheese", 21),
    39657: ("Milk Chocolate Almonds", "snacks", 19, "candy chocolate", 45),
    46149: ("Zero Calorie Cola", "beverages", 7, "soft drinks", 77),
}


def _load_full_product_catalog() -> pd.DataFrame | None:
    """Load official 49,688-SKU Instacart catalog from product_catalog.parquet (preferred) or raw CSVs."""
    pq_file = ARTIFACTS_DIR / "product_catalog.parquet"
    if pq_file.exists():
        cat = pd.read_parquet(pq_file)
        cat["product_name"] = cat["product_name"].astype(str)
        cat["department"] = cat["department"].astype(str)
        cat["aisle"] = cat["aisle"].astype(str)
        return cat[["product_id", "product_name", "department", "department_id", "aisle", "aisle_id"]]

    for candidate_dir in [ROOT_DIR / "data" / "instacart-market-basket", ROOT_DIR / "data" / "raw"]:
        p_file = candidate_dir / "products.csv"
        d_file = candidate_dir / "departments.csv"
        a_file = candidate_dir / "aisles.csv"
        if p_file.exists() and d_file.exists() and a_file.exists():
            prods = pd.read_csv(p_file)
            depts = pd.read_csv(d_file)
            aisles = pd.read_csv(a_file)
            merged = (
                prods.merge(depts, on="department_id", how="left")
                .merge(aisles, on="aisle_id", how="left")
            )
            return merged[["product_id", "product_name", "department", "department_id", "aisle", "aisle_id"]]
    return None


@st.cache_data(show_spinner=False)
def load_department_metrics() -> pd.DataFrame:
    df = pd.read_parquet(ARTIFACTS_DIR / "bi_department_metrics.parquet")
    df["department"] = df["department"].astype(str)
    return df


@st.cache_data(show_spinner=False)
def load_product_feature_store() -> pd.DataFrame:
    df = pd.read_parquet(ARTIFACTS_DIR / "feature_store_products.parquet")
    df["quadrant_label"] = df["prod_quadrant"].map(QUADRANT_MAP).fillna("Niche/Occasional")
    df["quadrant_short"] = df["quadrant_label"].map(QUADRANT_SHORT).fillna("Niche")

    full_cat = _load_full_product_catalog()
    if full_cat is not None:
        df = df.merge(full_cat, on="product_id", how="left")
        df["product_name"] = df["product_name"].fillna("SKU #" + df["product_id"].astype(str))
        df["department"] = df["department"].fillna("other")
        df["aisle"] = df["aisle"].fillna("other")
        df["department_id"] = df["department_id"].fillna(0).astype("int16")
        df["aisle_id"] = df["aisle_id"].fillna(0).astype("int16")
        df["is_named_sku"] = True
    else:
        known_df = pd.DataFrame(
            [
                {
                    "product_id": pid,
                    "product_name": meta[0],
                    "department": meta[1],
                    "department_id": meta[2],
                    "aisle": meta[3],
                    "aisle_id": meta[4],
                    "is_named_sku": True,
                }
                for pid, meta in KNOWN_PRODUCT_CATALOG.items()
            ]
        )
        df = df.merge(known_df, on="product_id", how="left")
        df["is_named_sku"] = df["is_named_sku"].fillna(False).astype(bool)
        df["product_name"] = df["product_name"].fillna("SKU #" + df["product_id"].astype(str))
        df["department"] = df["department"].fillna("katalog umum")
        df["aisle"] = df["aisle"].fillna("umum")
        df["department_id"] = df["department_id"].fillna(0).astype("int16")
        df["aisle_id"] = df["aisle_id"].fillna(0).astype("int16")

    return df


@st.cache_data(show_spinner=False)
def load_holdout_sample_users() -> pd.DataFrame | None:
    """Load pre-built 300 real Hold-Out users mart (exact 37 Pipeline.ipynb features)."""
    pq_file = ARTIFACTS_DIR / "holdout_sample_users.parquet"
    if not pq_file.exists():
        return None
    df = pd.read_parquet(pq_file)
    df["product_name"] = df["product_name"].astype(str)
    df["department"] = df["department"].astype(str)
    df["aisle"] = df["aisle"].astype(str)
    return df


@st.cache_data(show_spinner=False)
def load_sequential_rules() -> pd.DataFrame:
    df = pd.read_parquet(ARTIFACTS_DIR / "ds_aisle_sequential_rules.parquet")
    df["aisle_t"] = df["aisle_t"].astype(str)
    df["aisle_t_plus_1"] = df["aisle_t_plus_1"].astype(str)
    df["rule_label"] = df["aisle_t"] + " \u2192 " + df["aisle_t_plus_1"]
    df["rule_type"] = np.where(df["cross_aisle"], "Cross-Aisle", "Same-Aisle")
    return df


@st.cache_data(show_spinner=False)
def load_model_config() -> dict[str, Any]:
    return json.loads((ARTIFACTS_DIR / "model_config_v2.json").read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_eval_summaries() -> tuple[pd.DataFrame, pd.DataFrame]:
    holdout = pd.read_csv(ARTIFACTS_DIR / "eval_holdout_summary.csv", index_col=0)
    cv = pd.read_csv(ARTIFACTS_DIR / "eval_cv_summary.csv", index_col=0)
    return holdout, cv


@st.cache_resource(show_spinner=False)
def load_xgb_booster() -> xgb.Booster:
    booster = xgb.Booster()
    booster.load_model(str(ARTIFACTS_DIR / "xgb_reorder_v2.json"))
    return booster


def compute_phi_quadrant_proportions(
    df: pd.DataFrame, hr_cut: float, br_cut: float
) -> dict[str, float]:
    """Compute live percentage breakdown across the 4 PHI quadrants for any threshold pair."""
    if df.empty:
        return {
            "Habitual Staple": 0.0,
            "Slow-Moving Necessity": 0.0,
            "Novelty/Fad": 0.0,
            "Niche/Occasional": 0.0,
        }
    hr = df["prod_habitual_ratio"].values
    br = df["prod_biweekly_regularity"].values
    total = float(len(df))
    return {
        "Habitual Staple": float(((hr >= hr_cut) & (br >= br_cut)).sum()) / total * 100.0,
        "Slow-Moving Necessity": float(((hr >= hr_cut) & (br < br_cut)).sum()) / total * 100.0,
        "Novelty/Fad": float(((hr < hr_cut) & (br >= br_cut)).sum()) / total * 100.0,
        "Niche/Occasional": float(((hr < hr_cut) & (br < br_cut)).sum()) / total * 100.0,
    }
