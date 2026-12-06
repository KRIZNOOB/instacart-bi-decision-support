from __future__ import annotations

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.components import (
    PLOTLY_FONT,
    render_html,
    render_kpi_row,
    render_page_header,
    render_sidebar_slider_header,
    style_plotly_fig,
)
from src.config import (
    COLORS,
    PIPELINE_CONSTANTS,
    fmt_dec_id,
    fmt_int_id,
    fmt_pct_id,
)
from src.data_loader import (
    load_eval_summaries,
    load_holdout_sample_users,
    load_model_config,
    load_sequential_rules,
    load_xgb_booster,
)
from src.simulator import (
    build_shap_narrative,
    get_available_users,
    get_cross_aisle_complements,
    run_holdout_user_simulation,
)

MODEL_CHOICE_MAP = {
    "XGBoost v2 (Utama)": ("xgboost", "p_xgboost"),
    "LightGBM": ("lightgbm", "p_lightgbm"),
    "Logistic Regression": ("logreg", "p_logreg"),
    "Heuristik Recency": ("heuristik", "p_heuristik"),
}


def _init_sim_state() -> None:
    st.session_state.setdefault("sim_user_id", 1)
    st.session_state.setdefault("sim_threshold", 0.200)
    st.session_state.setdefault("sim_model_label", "XGBoost v2 (Utama)")
    st.session_state.setdefault("sim_show_cross_aisle", True)
    st.session_state.setdefault("sim_cart", [])


def _build_shap_bar_chart(shap_series: pd.Series) -> go.Figure:
    top_feats = shap_series.reindex(
        shap_series.abs().sort_values(ascending=False).index
    ).head(6)
    plot_s = top_feats.iloc[::-1]

    colors = [COLORS["brand_chart"] if v >= 0 else "#dc2626" for v in plot_s.values]
    labels = [
        f" {'+' if v >= 0 else ''}{fmt_dec_id(float(v), 2)}" for v in plot_s.values
    ]
    min_v = min(0.0, float(plot_s.min()))
    max_v = max(0.0, float(plot_s.max()))
    span = max(max_v - min_v, 0.5)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=plot_s.values,
            y=plot_s.index.tolist(),
            orientation="h",
            marker=dict(color=colors, cornerradius=4),
            text=labels,
            textposition="outside",
            textfont=dict(size=11.5, color=COLORS["text_primary"], family=PLOTLY_FONT),
            hovertemplate="<b>%{y}</b><br>Kontribusi TreeSHAP: %{x:+.4f} log-odds<extra></extra>",
        )
    )

    if min_v < 0:
        fig.add_vline(x=0, line_width=1, line_color=COLORS["border_input"])

    style_plotly_fig(fig, height=280, margin=dict(l=8, r=56, t=10, b=8))
    fig.update_layout(
        showlegend=False,
        bargap=0.45,
        xaxis=dict(
            range=[min_v - (span * 0.22 if min_v < 0 else 0.0), max_v + span * 0.28],
            showgrid=False,
            showticklabels=False,
            zeroline=False,
            fixedrange=True,
        ),
        yaxis=dict(
            showgrid=False,
            tickfont=dict(size=12, color=COLORS["text_primary"], family=PLOTLY_FONT),
            fixedrange=True,
        ),
    )
    return fig


def render_buy_it_again_page() -> None:
    _init_sim_state()

    holdout_users_df = load_holdout_sample_users()
    rules_df = load_sequential_rules()
    model_cfg = load_model_config()
    holdout_df, _ = load_eval_summaries()
    booster = load_xgb_booster()

    if holdout_users_df is None or holdout_users_df.empty:
        st.error(
            "File `data/artifacts/holdout_sample_users.parquet` belum tersedia. "
            "Jalankan `python scripts/build_dashboard_mart.py` terlebih dahulu."
        )
        return

    avail_users = get_available_users(holdout_users_df)
    user_map = {u.user_id: u for u in avail_users}
    user_ids = [u.user_id for u in avail_users]
    if st.session_state["sim_user_id"] not in user_map:
        st.session_state["sim_user_id"] = user_ids[0]

    # ---------------- Compact Non-Scrolling Sidebar ----------------
    with st.sidebar:
        render_html('<p class="sidebar-section-label">KONTROL SIMULASI</p>')

        selected_uid = st.selectbox(
            "Pilih Pengguna",
            options=user_ids,
            format_func=lambda uid: f"User ID: {uid}",
            key="sim_user_id",
        )

        render_sidebar_slider_header(
            "Ambang Probabilitas",
            fmt_dec_id(st.session_state["sim_threshold"], 3),
        )
        threshold = st.slider(
            "Ambang Probabilitas",
            min_value=0.05,
            max_value=0.80,
            step=0.005,
            key="sim_threshold",
            label_visibility="collapsed",
        )

        model_label = st.selectbox(
            "Model Pembanding",
            options=list(MODEL_CHOICE_MAP.keys()),
            key="sim_model_label",
        )
        model_key, prob_col = MODEL_CHOICE_MAP[model_label]
        oof_opt = float(model_cfg["optimal_threshold_oof"].get(model_key, 0.200))
        render_html(
            f'<p class="sidebar-caption">Optimal OOF ({model_key}) = {fmt_dec_id(oof_opt, 3)}</p>'
        )

        show_cross_aisle = st.toggle("Rekomendasi Cross-Aisle", key="sim_show_cross_aisle")

        run_clicked = st.button("Jalankan Simulasi", width="stretch", key="sim_run_btn")

    # ---------------- Run Live XGBoost v2 + TreeSHAP Inference ----------------
    spec, sim_df, shap_by_pid = run_holdout_user_simulation(
        selected_uid, holdout_users_df, booster, model_cfg
    )
    sim_df = sim_df.sort_values(prob_col, ascending=False).reset_index(drop=True)
    sim_df["active_prob"] = sim_df[prob_col]
    sim_df["is_recommended"] = sim_df["active_prob"] >= threshold

    n_rec = int(sim_df["is_recommended"].sum())
    n_total_sku = len(sim_df)

    if run_clicked:
        st.toast(
            f"Simulasi {spec.label} selesai ({model_label}): {n_rec} dari {n_total_sku} SKU direkomendasikan.",
            icon="\u2705",
        )

    # ---------------- Hold-Out Metrics for Active Model ----------------
    m_metrics = holdout_df.loc[model_key]
    brier_val = float(m_metrics["brier_score"])
    pr_auc_val = float(m_metrics["pr_auc"])
    roc_auc_val = float(m_metrics["roc_auc"])
    recall10_val = float(m_metrics["recall@10"])
    ndcg10_val = float(m_metrics["ndcg@10"])

    # ---------------- Header ----------------
    render_page_header(
        title="Simulasi Smart Reorder List",
        subtitle="Probabilitas pembelian ulang, TreeSHAP & rekomendasi lintas-aisle",
        pill_text=(
            f"Hold-Out {fmt_int_id(PIPELINE_CONSTANTS['holdout_users'])} pengguna | "
            f"Brier {fmt_dec_id(brier_val, 4)}"
        ),
        pill_bg=COLORS["brand_soft"],
        pill_fg=COLORS["brand_primary"],
    )

    # ---------------- 4 KPI Cards ----------------
    render_kpi_row(
        [
            {
                "label": "Pengguna Simulasi",
                "value": f"User #{spec.user_id}",
                "sub": spec.segment_desc,
            },
            {
                "label": "Item Direkomendasikan",
                "value": f"{n_rec} dari {n_total_sku} SKU",
                "sub": f"Ambang {fmt_dec_id(threshold, 3)}",
            },
            {
                "label": "PR-AUC (Hold-Out)",
                "value": fmt_dec_id(pr_auc_val, 4),
                "sub": f"ROC-AUC {fmt_dec_id(roc_auc_val, 4)}",
            },
            {
                "label": "Recall@10",
                "value": fmt_pct_id(recall10_val, 2),
                "sub": f"NDCG@10 {fmt_dec_id(ndcg10_val, 4)}",
            },
        ]
    )

    # ---------------- Row 2: Buy It Again Recommendation Table + TreeSHAP Panel ----------------
    col_rec, col_shap = st.columns([1.48, 1.0], gap="medium")

    with col_rec:
        with st.container(border=True, key="card_sim_rec"):
            hdr_l, hdr_r = st.columns([2.1, 1.0])
            with hdr_l:
                render_html('<p class="card-title">Daftar Rekomendasi Buy It Again</p>')
            with hdr_r:
                show_all = st.checkbox("Tampilkan semua SKU", value=False, key="sim_show_all_skus")

            rec_rows = sim_df[sim_df["is_recommended"]]
            ign_rows = sim_df[~sim_df["is_recommended"]]
            if not show_all:
                rec_view = rec_rows.head(6)
                ign_view = ign_rows.head(2)
            else:
                rec_view = rec_rows
                ign_view = ign_rows

            html_rows: list[str] = []
            for _, r in rec_view.iterrows():
                p_pct = float(r["active_prob"]) * 100.0
                bar_w = max(2.0, min(100.0, p_pct))
                html_rows.append(
                    "<tr>"
                    f'<td class="strong">{escape(str(r["product_name"]))}</td>'
                    f'<td class="muted">{escape(str(r["department"]))}</td>'
                    f'<td class="muted">{escape(str(r["quadrant_short"]))}</td>'
                    "<td>"
                    '<div class="prob-cell">'
                    f'<div class="prob-track"><div class="prob-fill" style="width:{bar_w:.1f}%; background:#2a9d8f;"></div></div>'
                    f'<span style="font-size:12px; font-weight:500;">{fmt_pct_id(float(r["active_prob"]), 2)}</span>'
                    "</div>"
                    "</td>"
                    '<td class="brand-num">Rekomendasi</td>'
                    "</tr>"
                )

            html_rows.append(
                '<tr class="threshold-divider-row">'
                '<td colspan="5">'
                f'<div class="threshold-divider">Ambang {fmt_dec_id(threshold, 3)}</div>'
                "</td></tr>"
            )

            for _, r in ign_view.iterrows():
                p_pct = float(r["active_prob"]) * 100.0
                bar_w = max(2.0, min(100.0, p_pct))
                html_rows.append(
                    '<tr class="ignored-row">'
                    f'<td>{escape(str(r["product_name"]))}</td>'
                    f'<td>{escape(str(r["department"]))}</td>'
                    f'<td>{escape(str(r["quadrant_short"]))}</td>'
                    "<td>"
                    '<div class="prob-cell">'
                    f'<div class="prob-track" style="background:#e2e8f0;"><div class="prob-fill" style="width:{bar_w:.1f}%; background:#64748b;"></div></div>'
                    f'<span style="font-size:12px; font-weight:500;">{fmt_pct_id(float(r["active_prob"]), 2)}</span>'
                    "</div>"
                    "</td>"
                    '<td style="font-weight:500;">Diabaikan</td>'
                    "</tr>"
                )

            render_html(
                '<div class="bi-table-wrap"><table class="bi-table">'
                "<thead><tr>"
                "<th>Produk</th><th>Dept</th><th>Kuadran PHI</th>"
                "<th>Probabilitas</th><th>Keputusan</th>"
                "</tr></thead>"
                f"<tbody>{''.join(html_rows)}</tbody>"
                "</table></div>"
            )

    with col_shap:
        with st.container(border=True, key="card_sim_shap"):
            sku_ids = sim_df["product_id"].tolist()
            sku_name_map = dict(zip(sim_df["product_id"], sim_df["product_name"]))
            sku_prob_map = dict(zip(sim_df["product_id"], sim_df["p_xgboost"]))

            if st.session_state.get("shap_sku_selected") not in sku_ids:
                st.session_state["shap_sku_selected"] = sku_ids[0]

            inspected_pid = st.selectbox(
                "Pilih SKU untuk Penjelasan TreeSHAP",
                options=sku_ids,
                format_func=lambda pid: f"{sku_name_map[pid]} (p = {fmt_dec_id(float(sku_prob_map[pid]), 4)})",
                key="shap_sku_selected",
                label_visibility="collapsed",
            )
            inspected_row = sim_df[sim_df["product_id"] == inspected_pid].iloc[0]
            inspected_shap = shap_by_pid[int(inspected_pid)]

            render_html(
                f'<p class="card-title">Penjelasan TreeSHAP: {escape(str(inspected_row["product_name"]))} '
                f'(p = {fmt_dec_id(float(inspected_row["p_xgboost"]), 4)})</p>'
            )
            shap_fig = _build_shap_bar_chart(inspected_shap)
            st.plotly_chart(shap_fig, width="stretch", config={"displayModeBar": False})

            narrative = build_shap_narrative(inspected_row, inspected_shap)
            render_html(f'<div class="shap-note">{escape(narrative)}</div>')

    # ---------------- Row 3: Model Score Comparison + Cross-Aisle Complement Suggestions ----------------
    if show_cross_aisle:
        col_comp, col_cross = st.columns([1.22, 1.0], gap="medium")
    else:
        col_comp = st.container()
        col_cross = None

    with col_comp:
        with st.container(border=True, key="card_sim_comp"):
            render_html(f'<p class="card-title">Komparasi Skor Antarmodel (User #{spec.user_id})</p>')
            comp_df = sim_df.copy()
            if spec.user_id == 1:
                pref_order = [196, 10258, 25133, 12427]
                comp_df["pref_rank"] = comp_df["product_id"].apply(
                    lambda pid: pref_order.index(pid) if pid in pref_order else 99
                )
                comp_df = comp_df.sort_values(["pref_rank", "p_xgboost"]).head(4)
            else:
                comp_df = comp_df.head(4)

            comp_rows_html = [
                "<tr>"
                f'<td class="strong">{escape(str(r["product_name"]))}</td>'
                f'<td class="num brand-num">{fmt_pct_id(float(r["p_xgboost"]), 2)}</td>'
                f'<td class="num">{fmt_pct_id(float(r["p_lightgbm"]), 2)}</td>'
                f'<td class="num">{fmt_pct_id(float(r["p_logreg"]), 2)}</td>'
                f'<td class="num">{fmt_pct_id(float(r["p_heuristik"]), 2)}</td>'
                "</tr>"
                for _, r in comp_df.iterrows()
            ]

            xgb_brier = float(holdout_df.loc["xgboost", "brier_score"])
            heu_brier = float(holdout_df.loc["heuristik", "brier_score"])
            render_html(
                '<div class="bi-table-wrap"><table class="bi-table">'
                "<thead><tr>"
                "<th>Produk</th>"
                '<th class="num" style="color:#0f766e;">XGBoost</th>'
                '<th class="num">LightGBM</th>'
                '<th class="num">LogReg</th>'
                '<th class="num">Heuristik</th>'
                "</tr></thead>"
                f"<tbody>{''.join(comp_rows_html)}</tbody>"
                "</table></div>"
                f'<p class="sidebar-caption" style="margin-top:10px;">'
                f"XGBoost lebih terkalibrasi (Brier {fmt_dec_id(xgb_brier, 4)} vs Heuristik {fmt_dec_id(heu_brier, 4)}).</p>"
            )

    if col_cross is not None:
        with col_cross:
            with st.container(border=True, key="card_sim_cross"):
                cart_items: list[str] = st.session_state["sim_cart"]
                hdr_c1, hdr_c2 = st.columns([2.2, 1.0])
                with hdr_c1:
                    render_html(
                        '<p class="card-title">Saran Pelengkap Cross-Aisle</p>'
                        f'<p class="card-subtitle">Menjangkau {fmt_pct_id(PIPELINE_CONSTANTS["new_item_opportunity_pct"], 2, already_pct=True)} peluang item baru</p>'
                    )
                with hdr_c2:
                    if cart_items:
                        render_html(
                            '<div style="text-align:right;">'
                            f'<span class="pill-badge" style="background:#ccfbf1; color:#0f766e;">Keranjang: {len(cart_items)}</span></div>'
                        )

                user_aisles = rec_rows["aisle"].unique().tolist()
                complements = get_cross_aisle_complements(user_aisles, rules_df, top_n=3)

                for idx, row in complements.iterrows():
                    target_title = str(row["aisle_t_plus_1"]).title()
                    rule_display = f"{row['aisle_t']} \u2192 {target_title}"
                    lift_display = f"Lift {fmt_dec_id(float(row['sequence_lift']), 2)}x"
                    in_cart = target_title in cart_items

                    c_text, c_btn = st.columns([2.35, 1.0], gap="small")
                    with c_text:
                        render_html(
                            '<div style="padding:4px 0;">'
                            f'<p class="complement-rule">{escape(rule_display)}</p>'
                            f'<p class="complement-lift">{escape(lift_display)}</p></div>'
                        )
                    with c_btn:
                        btn_label = "\u2713 Ditambahkan" if in_cart else "+ Keranjang"
                        if st.button(
                            btn_label,
                            key=f"add_cart_{spec.user_id}_{idx}_{target_title}",
                            width="stretch",
                        ):
                            if in_cart:
                                st.session_state["sim_cart"].remove(target_title)
                            else:
                                st.session_state["sim_cart"].append(target_title)
                            st.rerun()

                    if idx < len(complements) - 1:
                        render_html('<div style="height:1px; background:#e2e8f0; margin:2px 0;"></div>')
