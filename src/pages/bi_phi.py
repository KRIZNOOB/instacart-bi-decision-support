from __future__ import annotations

from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.components import (
    PLOTLY_FONT,
    pill_badge_html,
    render_html,
    render_kpi_row,
    render_page_header,
    render_sidebar_slider_header,
    style_plotly_fig,
)
from src.config import (
    ANOMALY_DEPARTMENTS,
    COLORS,
    PIPELINE_CONSTANTS,
    QUADRANT_BADGE_STYLES,
    fmt_dec_id,
    fmt_int_id,
    fmt_pct_id,
)
from src.data_loader import (
    compute_phi_quadrant_proportions,
    load_department_metrics,
    load_product_feature_store,
)


def _init_filter_state() -> None:
    st.session_state.setdefault("bi_hide_anomaly", True)
    st.session_state.setdefault("bi_dept", "ALL")
    st.session_state.setdefault("bi_quad", "ALL")
    st.session_state.setdefault("bi_min_buyers", 20)
    st.session_state.setdefault("bi_search", "")


def _reset_filters() -> None:
    st.session_state["bi_hide_anomaly"] = True
    st.session_state["bi_dept"] = "ALL"
    st.session_state["bi_quad"] = "ALL"
    st.session_state["bi_min_buyers"] = 20
    st.session_state["bi_search"] = ""


def _build_rpr_bar_chart(dept_df: pd.DataFrame, global_rpr: float, selected_dept: str) -> go.Figure:
    plot_df = dept_df.sort_values("repeat_purchase_rate", ascending=True).copy()
    plot_df["rpr_pct"] = plot_df["repeat_purchase_rate"] * 100.0

    colors = [
        COLORS["brand_primary"]
        if (selected_dept != "ALL" and d == selected_dept)
        else COLORS["brand_chart"]
        for d in plot_df["department"]
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=plot_df["rpr_pct"],
            y=plot_df["department"],
            orientation="h",
            marker=dict(color=colors, cornerradius=4),
            text=[f" {fmt_pct_id(v, 2, already_pct=True)}" for v in plot_df["rpr_pct"]],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text_muted"], family=PLOTLY_FONT),
            customdata=np.stack(
                [plot_df["total_item_terjual"], plot_df["median_product_interval_days"]], axis=-1
            ),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "RPR: %{x:.2f}%<br>"
                "Total Item: %{customdata[0]:,.0f}<br>"
                "Median Jeda: %{customdata[1]:.0f} hari"
                "<extra></extra>"
            ),
        )
    )

    max_x = max(float(plot_df["rpr_pct"].max()) + 14.0, global_rpr + 14.0) if not plot_df.empty else 80.0
    fig.add_vline(
        x=global_rpr,
        line_width=1.6,
        line_dash="dash",
        line_color=COLORS["benchmark_red"],
    )
    fig.add_annotation(
        x=global_rpr,
        y=1.05,
        xref="x",
        yref="paper",
        text=f"<b>Rata-rata {fmt_pct_id(global_rpr, 2, already_pct=True)}</b>",
        showarrow=False,
        font=dict(size=11, color=COLORS["text_primary"], family=PLOTLY_FONT),
        xanchor="center",
    )

    chart_height = max(350, min(430, 24 * len(plot_df) + 52))
    style_plotly_fig(fig, height=chart_height, margin=dict(l=8, r=58, t=30, b=8))
    fig.update_layout(
        showlegend=False,
        bargap=0.34,
        xaxis=dict(
            range=[0, max_x],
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


def _build_phi_scatter_chart(prod_df: pd.DataFrame) -> go.Figure:
    hr_cut = PIPELINE_CONSTANTS["hab_cut"]
    br_cut = PIPELINE_CONSTANTS["biweek_cut"]
    props = compute_phi_quadrant_proportions(prod_df, hr_cut, br_cut)

    named = prod_df[prod_df["is_named_sku"]].copy()
    unnamed = prod_df[~prod_df["is_named_sku"]]
    if len(unnamed) > 480:
        unnamed = unnamed.sample(n=480, random_state=42)
    sample_df = pd.concat([named, unnamed], ignore_index=True)

    fig = go.Figure()
    quad_order = [
        ("Niche/Occasional", COLORS["text_muted"], 0.55),
        ("Novelty/Fad", COLORS["warning_bar"], 0.72),
        ("Slow-Moving Necessity", COLORS["steel_blue"], 0.75),
        ("Habitual Staple", COLORS["brand_primary"], 0.88),
    ]
    for q_name, color, opacity in quad_order:
        sub = sample_df[sample_df["quadrant_label"] == q_name]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scattergl(
                x=sub["prod_habitual_ratio"],
                y=sub["prod_biweekly_regularity"],
                mode="markers",
                name=q_name,
                marker=dict(size=6.5, color=color, opacity=opacity, line=dict(width=0)),
                customdata=np.stack(
                    [
                        sub["product_name"],
                        sub["department"],
                        sub["prod_n_buyers"],
                        sub["prod_phi"],
                    ],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                    "Habitual Ratio: %{x:.3f}<br>"
                    "Biweekly Regularity: %{y:.3f}<br>"
                    "Skor PHI: %{customdata[3]:.3f} | Pembeli: %{customdata[2]:,}"
                    "<extra></extra>"
                ),
            )
        )

    fig.add_vline(x=hr_cut, line_width=1.2, line_dash="dash", line_color="#94a3b8")
    fig.add_hline(y=br_cut, line_width=1.2, line_dash="dash", line_color="#94a3b8")

    banana = prod_df[prod_df["product_id"] == 24852]
    if not banana.empty:
        b = banana.iloc[0]
        fig.add_trace(
            go.Scatter(
                x=[b["prod_habitual_ratio"]],
                y=[b["prod_biweekly_regularity"]],
                mode="markers+text",
                marker=dict(size=9, color=COLORS["brand_primary"], line=dict(width=2, color="#ffffff")),
                text=[f"Banana {fmt_dec_id(float(b['prod_phi']), 3)}"],
                textposition="top left",
                textfont=dict(size=11, color=COLORS["brand_primary"], family=PLOTLY_FONT),
                hoverinfo="skip",
                showlegend=False,
            )
        )

    fig.add_annotation(
        x=0.015, y=0.87, xref="x", yref="y", xanchor="left", showarrow=False,
        text=f"<b>Slow-Moving {fmt_pct_id(props['Slow-Moving Necessity'], 2, already_pct=True)}</b>",
        font=dict(size=11, color=COLORS["steel_blue"], family=PLOTLY_FONT),
    )
    fig.add_annotation(
        x=0.68, y=0.87, xref="x", yref="y", xanchor="right", showarrow=False,
        text=f"<b>Habitual Staple {fmt_pct_id(props['Habitual Staple'], 2, already_pct=True)}</b>",
        font=dict(size=11, color=COLORS["brand_primary"], family=PLOTLY_FONT),
    )
    fig.add_annotation(
        x=0.015, y=0.05, xref="x", yref="y", xanchor="left", showarrow=False,
        text=f"<b>Niche {fmt_pct_id(props['Niche/Occasional'], 2, already_pct=True)}</b>",
        font=dict(size=11, color=COLORS["text_muted"], family=PLOTLY_FONT),
    )
    fig.add_annotation(
        x=0.68, y=0.05, xref="x", yref="y", xanchor="right", showarrow=False,
        text=f"<b>Novelty {fmt_pct_id(props['Novelty/Fad'], 2, already_pct=True)}</b>",
        font=dict(size=11, color=COLORS["warning_fg"], family=PLOTLY_FONT),
    )

    style_plotly_fig(fig, height=345, margin=dict(l=40, r=14, t=14, b=42))
    fig.update_layout(
        showlegend=False,
        xaxis=dict(
            title=dict(text="Habitual Ratio", font=dict(size=11.5, color=COLORS["text_muted"], family=PLOTLY_FONT)),
            range=[0, 0.70],
            tickvals=[0, 0.25, 0.45, 0.65],
            ticktext=["0", "0,25", "0,45", "0,65"],
            showgrid=False,
            zeroline=False,
            tickfont=dict(size=11, color=COLORS["text_muted"], family=PLOTLY_FONT),
        ),
        yaxis=dict(
            title=dict(text="Biweekly Regularity", font=dict(size=11.5, color=COLORS["text_muted"], family=PLOTLY_FONT)),
            range=[0, 0.94],
            tickvals=[0, 0.25, 0.50, 0.70, 0.90],
            ticktext=["0", "0,25", "0,50", "0,70", "0,90"],
            gridcolor=COLORS["subtle"],
            zeroline=False,
            tickfont=dict(size=11, color=COLORS["text_muted"], family=PLOTLY_FONT),
        ),
    )
    return fig


def _render_sensitivity_bars(prod_df: pd.DataFrame) -> None:
    scenarios = [
        ("Ambang operasional", "HR \u2265 0,25 \u00b7 BR \u2265 0,50", "", 0.25, 0.50),
        ("Ambang lebih longgar", "HR \u2265 0,20 \u00b7 BR \u2265 0,45", "Aktual dari mart", 0.20, 0.45),
        ("Ambang lebih ketat", "HR \u2265 0,30 \u00b7 BR \u2265 0,55", "Aktual dari mart", 0.30, 0.55),
    ]
    seg_order = [
        ("Habitual Staple", COLORS["brand_primary"]),
        ("Slow-Moving Necessity", COLORS["steel_blue"]),
        ("Novelty/Fad", COLORS["warning_bar"]),
        ("Niche/Occasional", COLORS["text_muted"]),
    ]

    blocks_html = []
    for title, formula, tag, hr_c, br_c in scenarios:
        props = compute_phi_quadrant_proportions(prod_df, hr_c, br_c)
        segs_html = []
        for q_key, bg in seg_order:
            pct = props[q_key]
            lbl = f"{fmt_dec_id(pct, 1)}%" if pct >= 8.5 else ""
            segs_html.append(
                f'<div class="sens-seg" style="width:{pct:.2f}%; background:{bg};" '
                f'title="{q_key}: {fmt_dec_id(pct, 2)}%">{lbl}</div>'
            )
        tag_html = f'<span class="sens-tag">{escape(tag)}</span>' if tag else ""
        blocks_html.append(
            f'<div class="sens-block">'
            f'<div class="sens-header"><span class="sens-title">{escape(title)}</span>{tag_html}</div>'
            f'<div class="sens-formula">{escape(formula)}</div>'
            f'<div class="sens-bar">{"".join(segs_html)}</div>'
            f"</div>"
        )

    legend_html = (
        '<div class="sens-legend">'
        '<div class="sens-legend-item"><span class="sens-swatch" style="background:#0f766e;"></span>Habitual Staple</div>'
        '<div class="sens-legend-item"><span class="sens-swatch" style="background:#457b9d;"></span>Slow-Moving</div>'
        '<div class="sens-legend-item"><span class="sens-swatch" style="background:#d97706;"></span>Novelty</div>'
        '<div class="sens-legend-item"><span class="sens-swatch" style="background:#64748b;"></span>Niche</div>'
        "</div>"
        '<p class="sidebar-caption">Persentase pada batang dihitung aktual &amp; dibulatkan 1 desimal.</p>'
    )
    render_html("".join(blocks_html) + legend_html)


def render_bi_phi_page() -> None:
    _init_filter_state()
    dept_df_all = load_department_metrics()
    prod_df_all = load_product_feature_store()

    # ---------------- Compact Non-Scrolling Sidebar ----------------
    with st.sidebar:
        render_html('<p class="sidebar-section-label">FILTER INTERAKTIF (OLAP)</p>')

        hide_anomaly = st.session_state["bi_hide_anomaly"]
        avail_depts_df = (
            dept_df_all[~dept_df_all["department"].isin(ANOMALY_DEPARTMENTS)]
            if hide_anomaly
            else dept_df_all
        )
        dept_names = sorted(avail_depts_df["department"].tolist())
        all_dept_label = f"Semua ({len(dept_names)} Valid)" if hide_anomaly else f"Semua ({len(dept_names)} Dept)"
        dept_options = ["ALL"] + dept_names

        if st.session_state["bi_dept"] not in dept_options:
            st.session_state["bi_dept"] = "ALL"

        selected_dept = st.selectbox(
            "Departemen",
            options=dept_options,
            format_func=lambda v: all_dept_label if v == "ALL" else v,
            key="bi_dept",
        )

        quad_options = [
            "ALL",
            "Habitual Staple",
            "Slow-Moving Necessity",
            "Novelty/Fad",
            "Niche/Occasional",
        ]
        selected_quad = st.selectbox(
            "Kuadran PHI",
            options=quad_options,
            format_func=lambda v: "Semua Kuadran (4)" if v == "ALL" else v,
            key="bi_quad",
        )

        hide_anomaly = st.toggle("Sembunyikan Anomali", key="bi_hide_anomaly")

        render_sidebar_slider_header(
            "Minimum Pembeli Unik",
            f"{fmt_int_id(st.session_state['bi_min_buyers'])} pembeli",
        )
        min_buyers = st.slider(
            "Minimum Pembeli Unik",
            min_value=0,
            max_value=500,
            step=5,
            key="bi_min_buyers",
            label_visibility="collapsed",
        )

        st.button("Reset Filter", on_click=_reset_filters, width="stretch", key="bi_reset_btn")

    # ---------------- Apply OLAP Filters ----------------
    dept_filtered = (
        dept_df_all[~dept_df_all["department"].isin(ANOMALY_DEPARTMENTS)].copy()
        if hide_anomaly
        else dept_df_all.copy()
    )
    dept_kpi_df = (
        dept_filtered[dept_filtered["department"] == selected_dept]
        if selected_dept != "ALL"
        else dept_filtered
    )

    prod_base = prod_df_all[prod_df_all["prod_n_buyers"] >= min_buyers].copy()
    if hide_anomaly:
        prod_base = prod_base[~prod_base["department"].isin(ANOMALY_DEPARTMENTS)]
    if selected_dept != "ALL":
        prod_base = prod_base[prod_base["department"] == selected_dept]

    prod_filtered = (
        prod_base[prod_base["quadrant_label"] == selected_quad].copy()
        if selected_quad != "ALL"
        else prod_base.copy()
    )

    # ---------------- Header ----------------
    total_items = int(dept_df_all["total_item_terjual"].sum())
    n_depts_total = len(dept_df_all)
    scope_text = f"{fmt_int_id(total_items)} baris item | {n_depts_total} departemen"
    if selected_dept != "ALL":
        scope_text += f" | Fokus: {selected_dept}"
    render_page_header(
        title="Dashboard Pemantauan Retensi & Kuadran PHI",
        subtitle=scope_text,
        pill_text=f"Sensor Jeda 30 Hari = {fmt_pct_id(PIPELINE_CONSTANTS['sensor_30d_pct'], 2, already_pct=True)}",
        pill_bg=COLORS["subtle"],
        pill_fg=COLORS["text_muted"],
    )

    # ---------------- 4 KPI Cards ----------------
    weighted_rpr = (
        float(
            (dept_kpi_df["repeat_purchase_rate"] * dept_kpi_df["total_item_terjual"]).sum()
            / max(dept_kpi_df["total_item_terjual"].sum(), 1)
        )
        * 100.0
    )
    top_dept_row = dept_kpi_df.sort_values("repeat_purchase_rate", ascending=False).iloc[0]
    med_gap = float(dept_kpi_df["median_product_interval_days"].median())
    min_gap = int(dept_kpi_df["median_product_interval_days"].min())
    max_gap = int(dept_kpi_df["median_product_interval_days"].max())

    n_prod_base = len(prod_base)
    n_habitual = int((prod_base["quadrant_label"] == "Habitual Staple").sum())
    hab_pct = (n_habitual / n_prod_base * 100.0) if n_prod_base > 0 else 0.0

    render_kpi_row(
        [
            {
                "label": "Repeat Purchase Rate",
                "value": fmt_pct_id(weighted_rpr, 2, already_pct=True),
                "sub": f"Tertinggi: {top_dept_row['department'].title()} {fmt_pct_id(float(top_dept_row['repeat_purchase_rate']), 2)}",
            },
            {
                "label": "Median Jeda Beli",
                "value": f"{int(round(med_gap))} Hari",
                "sub": f"Rentang valid {min_gap}-{max_gap} hari",
            },
            {
                "label": "Rata-Rata Keranjang",
                "value": f"{fmt_dec_id(PIPELINE_CONSTANTS['avg_basket_items'], 2)} Item",
                "sub": f"All-new basket {fmt_pct_id(PIPELINE_CONSTANTS['all_new_basket_pct'], 2, already_pct=True)}",
            },
            {
                "label": "Habitual Staple",
                "value": fmt_pct_id(hab_pct, 2, already_pct=True),
                "sub": f"{fmt_int_id(n_habitual)} dari {fmt_int_id(n_prod_base)} produk",
            },
        ]
    )

    # ---------------- Row 2: RPR Bar + PHI Quadrant Scatter ----------------
    col_rpr, col_phi = st.columns([1.22, 1.0], gap="medium")

    with col_rpr:
        with st.container(border=True, key="card_bi_rpr"):
            render_html('<p class="card-title">RPR per Departemen vs Benchmark</p>')
            global_rpr_all = (
                float(
                    (dept_df_all["repeat_purchase_rate"] * dept_df_all["total_item_terjual"]).sum()
                    / max(dept_df_all["total_item_terjual"].sum(), 1)
                )
                * 100.0
            )
            rpr_fig = _build_rpr_bar_chart(dept_filtered, global_rpr_all, selected_dept)
            st.plotly_chart(rpr_fig, width="stretch", config={"displayModeBar": False})

    with col_phi:
        with st.container(border=True, key="card_bi_phi"):
            render_html(
                '<p class="card-title">Peta Kuadran PHI</p>'
                '<p class="card-subtitle">Ambang HR &gt;= 0,25 &amp; BR &gt;= 0,50</p>'
            )
            if prod_filtered.empty:
                st.info("Tidak ada produk pada kombinasi filter saat ini.")
            else:
                phi_fig = _build_phi_scatter_chart(prod_filtered)
                st.plotly_chart(phi_fig, width="stretch", config={"displayModeBar": False})
                render_html(
                    f'<p class="sidebar-caption">Menampilkan sebaran dari {fmt_int_id(len(prod_filtered))} produk lolos filter.</p>'
                )

    # ---------------- Row 3: Priority SKU Table + PHI Sensitivity ----------------
    col_tbl, col_sens = st.columns([1.82, 1.0], gap="medium")

    with col_tbl:
        with st.container(border=True, key="card_bi_table"):
            render_html('<p class="card-title">Rincian SKU Prioritas</p>')

            ctl_search, ctl_limit, ctl_export = st.columns([3.0, 1.1, 1.1], gap="small")
            with ctl_search:
                search_q = st.text_input(
                    "Cari produk",
                    placeholder="Cari produk atau departemen...",
                    key="bi_search",
                    label_visibility="collapsed",
                )
            with ctl_limit:
                page_size = st.selectbox(
                    "Baris",
                    options=[5, 10, 20, 50],
                    index=0,
                    format_func=lambda x: f"{x} baris",
                    label_visibility="collapsed",
                )

            tbl_df = prod_filtered.copy()
            if search_q.strip():
                q_low = search_q.strip().lower()
                tbl_df = tbl_df[
                    tbl_df["product_name"].str.lower().str.contains(q_low, na=False)
                    | tbl_df["department"].str.lower().str.contains(q_low, na=False)
                    | tbl_df["product_id"].astype(str).str.contains(q_low, na=False)
                ]

            tbl_df["_priority_score"] = tbl_df["prod_reorder_rate"] * np.log1p(tbl_df["prod_n_buyers"])
            tbl_df = tbl_df.sort_values(
                by=["_priority_score", "prod_phi", "prod_n_buyers"],
                ascending=[False, False, False],
            )

            with ctl_export:
                export_cols = [
                    "product_id",
                    "product_name",
                    "department",
                    "prod_n_buyers",
                    "prod_reorder_rate",
                    "prod_habitual_ratio",
                    "prod_biweekly_regularity",
                    "prod_phi",
                    "quadrant_label",
                ]
                csv_bytes = tbl_df[export_cols].head(2000).to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Ekspor CSV",
                    data=csv_bytes,
                    file_name="rincian_sku_prioritas_phi.csv",
                    mime="text/csv",
                    width="stretch",
                )

            view_df = tbl_df.head(page_size)
            if view_df.empty:
                st.info("Tidak ada produk yang cocok dengan pencarian atau filter aktif.")
            else:
                rows_html = []
                for _, r in view_df.iterrows():
                    bg, fg = QUADRANT_BADGE_STYLES.get(
                        r["quadrant_label"], (COLORS["subtle"], COLORS["text_muted"])
                    )
                    badge = pill_badge_html(str(r["quadrant_short"]), bg, fg)
                    rows_html.append(
                        "<tr>"
                        f'<td class="strong">{escape(str(r["product_name"]))}</td>'
                        f'<td class="muted">{escape(str(r["department"]))}</td>'
                        f'<td class="num">{fmt_int_id(r["prod_n_buyers"])}</td>'
                        f'<td class="num">{fmt_pct_id(float(r["prod_reorder_rate"]), 2)}</td>'
                        f'<td class="num">{fmt_dec_id(float(r["prod_phi"]), 3)}</td>'
                        f"<td>{badge}</td>"
                        "</tr>"
                    )

                render_html(
                    '<div class="bi-table-wrap"><table class="bi-table">'
                    "<thead><tr>"
                    "<th>Produk</th><th>Departemen</th>"
                    '<th class="num">Pembeli</th><th class="num">RPR</th>'
                    '<th class="num">Skor PHI</th><th>Kuadran</th>'
                    "</tr></thead>"
                    f"<tbody>{''.join(rows_html)}</tbody>"
                    "</table></div>"
                    f'<p class="sidebar-caption" style="margin-top:8px;">Menampilkan {len(view_df)} dari {fmt_int_id(len(tbl_df))} SKU yang memenuhi kriteria.</p>'
                )

    with col_sens:
        with st.container(border=True, key="card_bi_sens"):
            render_html(
                '<p class="card-title">Uji Sensitivitas Ambang PHI</p>'
                '<p class="card-subtitle">Proporsi produk per kuadran PHI</p>'
            )
            _render_sensitivity_bars(prod_base)
