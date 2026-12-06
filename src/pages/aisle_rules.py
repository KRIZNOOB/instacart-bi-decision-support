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
    COLORS,
    PIPELINE_CONSTANTS,
    SPM_COMPARISON,
    TOP_CLOSED_PATTERNS,
    fmt_dec_id,
    fmt_int_id,
    fmt_pct_id,
)
from src.data_loader import load_sequential_rules


def _init_aisle_state() -> None:
    st.session_state.setdefault("ds_rule_type", "Cross-Aisle")
    st.session_state.setdefault("ds_aisle_src", "ALL")
    st.session_state.setdefault("ds_min_lift", 1.50)
    st.session_state.setdefault("ds_min_sup", 1.00)
    st.session_state.setdefault("ds_search", "")


def _reset_aisle_filters() -> None:
    st.session_state["ds_rule_type"] = "Cross-Aisle"
    st.session_state["ds_aisle_src"] = "ALL"
    st.session_state["ds_min_lift"] = 1.50
    st.session_state["ds_min_sup"] = 1.00
    st.session_state["ds_search"] = ""


def _build_top_rules_chart(rules_sub: pd.DataFrame, rule_type: str) -> go.Figure:
    top_df = rules_sub.sort_values("sequence_lift", ascending=False).head(5).iloc[::-1].copy()
    bar_color = COLORS["steel_blue"] if rule_type == "Cross-Aisle" else COLORS["brand_chart"]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=top_df["sequence_lift"],
            y=top_df["rule_label"],
            orientation="h",
            marker=dict(color=bar_color, cornerradius=4),
            text=[
                f" <b>{fmt_dec_id(float(l), 2)}x</b>  <span style='color:#64748b'>{fmt_pct_id(float(c), 2)}</span>"
                for l, c in zip(top_df["sequence_lift"], top_df["sequence_confidence"])
            ],
            textposition="outside",
            textfont=dict(size=11, color=COLORS["text_primary"], family=PLOTLY_FONT),
            customdata=np.stack(
                [top_df["sequence_support"] * 100.0, top_df["sequence_confidence"] * 100.0], axis=-1
            ),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Lift: %{x:.2f}x<br>"
                "Confidence: %{customdata[1]:.2f}%<br>"
                "Support: %{customdata[0]:.2f}%"
                "<extra></extra>"
            ),
        )
    )

    max_lift = float(top_df["sequence_lift"].max()) if not top_df.empty else 2.5
    fig.add_vline(
        x=1.0,
        line_width=1.5,
        line_dash="dash",
        line_color=COLORS["benchmark_red"],
    )
    fig.add_annotation(
        x=1.0,
        y=1.06,
        xref="x",
        yref="paper",
        text="<b>Independen (1,00)</b>",
        showarrow=False,
        font=dict(size=11, color=COLORS["text_primary"], family=PLOTLY_FONT),
        xanchor="center",
    )

    style_plotly_fig(fig, height=345, margin=dict(l=8, r=108, t=30, b=8))
    fig.update_layout(
        showlegend=False,
        bargap=0.45,
        xaxis=dict(
            range=[0, max_lift * 1.50],
            showgrid=False,
            showticklabels=False,
            zeroline=False,
            fixedrange=True,
        ),
        yaxis=dict(
            showgrid=False,
            tickfont=dict(size=11.5, color=COLORS["text_primary"], family=PLOTLY_FONT),
            fixedrange=True,
        ),
    )
    return fig


def _build_prefixspan_chart() -> go.Figure:
    df = pd.DataFrame(SPM_COMPARISON)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="PrefixSpan",
            x=df["support"],
            y=df["prefixspan"],
            marker=dict(color=COLORS["brand_chart"], cornerradius=3),
            text=df["prefixspan"],
            textposition="outside",
            textfont=dict(size=11.5, color=COLORS["text_primary"], family=PLOTLY_FONT),
            hovertemplate="PrefixSpan (minsup %{x}): <b>%{y} pola</b><extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="CloSpan",
            x=df["support"],
            y=df["clospan"],
            marker=dict(color=COLORS["steel_blue"], cornerradius=3),
            text=df["clospan"],
            textposition="outside",
            textfont=dict(size=11.5, color=COLORS["text_primary"], family=PLOTLY_FONT),
            hovertemplate="CloSpan (minsup %{x}): <b>%{y} pola tertutup</b><extra></extra>",
        )
    )

    style_plotly_fig(fig, height=310, margin=dict(l=34, r=12, t=34, b=40))
    fig.update_layout(
        barmode="group",
        bargap=0.34,
        bargroupgap=0.14,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.04,
            xanchor="left",
            x=0,
            font=dict(size=11.5, color=COLORS["text_muted"], family=PLOTLY_FONT),
        ),
        xaxis=dict(
            title=dict(text="Ambang support", font=dict(size=11.5, color=COLORS["text_muted"], family=PLOTLY_FONT)),
            showgrid=False,
            tickfont=dict(size=11.5, color=COLORS["text_muted"], family=PLOTLY_FONT),
        ),
        yaxis=dict(
            range=[0, 168],
            tickvals=[0, 50, 100, 150],
            gridcolor=COLORS["subtle"],
            zeroline=False,
            tickfont=dict(size=11.5, color=COLORS["text_muted"], family=PLOTLY_FONT),
        ),
    )
    return fig


def render_aisle_rules_page() -> None:
    _init_aisle_state()
    rules_all = load_sequential_rules()

    # ---------------- Compact Non-Scrolling Sidebar ----------------
    with st.sidebar:
        render_html('<p class="sidebar-section-label">FILTER ATURAN SEKUENSIAL</p>')

        rule_type = st.segmented_control(
            "Tipe Aturan",
            options=["Cross-Aisle", "Same-Aisle"],
            selection_mode="single",
            key="ds_rule_type",
            width="stretch",
        )
        if rule_type is None:
            rule_type = "Cross-Aisle"

        aisle_options = ["ALL"] + sorted(rules_all["aisle_t"].unique().tolist())
        selected_aisle = st.selectbox(
            "Aisle Asal",
            options=aisle_options,
            format_func=lambda v: f"Semua ({PIPELINE_CONSTANTS['total_aisles']})" if v == "ALL" else v,
            key="ds_aisle_src",
        )

        render_sidebar_slider_header(
            "Minimum Lift", f"{fmt_dec_id(st.session_state['ds_min_lift'], 2)}x"
        )
        min_lift = st.slider(
            "Minimum Lift",
            min_value=1.00,
            max_value=5.00,
            step=0.05,
            key="ds_min_lift",
            label_visibility="collapsed",
        )

        render_sidebar_slider_header(
            "Minimum Support",
            fmt_pct_id(st.session_state["ds_min_sup"], 2, already_pct=True),
        )
        min_sup_pct = st.slider(
            "Minimum Support",
            min_value=1.00,
            max_value=15.00,
            step=0.25,
            key="ds_min_sup",
            label_visibility="collapsed",
        )

        st.button("Reset Filter", on_click=_reset_aisle_filters, width="stretch", key="ds_reset_btn")

    # ---------------- Header ----------------
    render_page_header(
        title="Aturan Transisi Aisle & Pola Sekuensial",
        subtitle=(
            f"{fmt_int_id(PIPELINE_CONSTANTS['total_transitions_dev'])} transisi | "
            f"{PIPELINE_CONSTANTS['total_aisles']} aisle | Partisi Dev"
        ),
        pill_text=f"Melengkapi {fmt_pct_id(PIPELINE_CONSTANTS['new_item_opportunity_pct'], 2, already_pct=True)} item baru",
        pill_bg=COLORS["info_bg"],
        pill_fg=COLORS["info_fg"],
    )

    # ---------------- 4 KPI Cards ----------------
    cross_all = rules_all[rules_all["cross_aisle"]]
    same_all = rules_all[~rules_all["cross_aisle"]]
    top_cross = cross_all.sort_values("sequence_lift", ascending=False).iloc[0]
    top_same = same_all.sort_values("sequence_lift", ascending=False).iloc[0]

    render_kpi_row(
        [
            {
                "label": "Total Transisi",
                "value": fmt_int_id(PIPELINE_CONSTANTS["total_transitions_dev"]),
                "sub": f"{fmt_int_id(PIPELINE_CONSTANTS['dev_users'])} pengguna unik",
            },
            {
                "label": "Aturan Lolos Support 1%",
                "value": fmt_int_id(len(rules_all)),
                "sub": f"{fmt_int_id(len(cross_all))} cross-aisle, {fmt_int_id(len(same_all))} same-aisle",
            },
            {
                "label": "Lift Cross-Aisle Tertinggi",
                "value": f"{fmt_dec_id(float(top_cross['sequence_lift']), 2)}x",
                "sub": str(top_cross["rule_label"]),
            },
            {
                "label": "Lift Same-Aisle Tertinggi",
                "value": f"{fmt_dec_id(float(top_same['sequence_lift']), 2)}x",
                "sub": str(top_same["aisle_t"]),
            },
        ]
    )

    # ---------------- Apply Filters ----------------
    filtered_base = rules_all[
        (rules_all["sequence_lift"] >= min_lift)
        & (rules_all["sequence_support"] >= (min_sup_pct / 100.0))
    ].copy()
    if selected_aisle != "ALL":
        filtered_base = filtered_base[filtered_base["aisle_t"] == selected_aisle]

    chart_df = filtered_base[filtered_base["rule_type"] == rule_type]

    # ---------------- Row 2: Top Rules Lift Bar + PrefixSpan vs CloSpan ----------------
    col_lift, col_spm = st.columns([1.22, 1.0], gap="medium")

    with col_lift:
        with st.container(border=True, key="card_ds_lift"):
            hdr_left, hdr_right = st.columns([1.4, 1.0], gap="small")
            with hdr_left:
                card_heading = (
                    "Aturan Lintas-Aisle Terkuat"
                    if rule_type == "Cross-Aisle"
                    else "Aturan Same-Aisle Terkuat"
                )
                render_html(f'<p class="card-title">{card_heading}</p>')
            with hdr_right:
                render_html(
                    f'<p class="sidebar-caption" style="text-align:right; margin-top:3px;">'
                    f'Mode aktif: <strong style="color:#0f766e;">{rule_type}</strong> &middot; '
                    f'{fmt_int_id(len(chart_df))} aturan</p>'
                )

            if chart_df.empty:
                st.info("Tidak ada aturan yang memenuhi ambang Lift & Support saat ini. Coba turunkan slider.")
            else:
                render_html(
                    '<div style="display:flex; justify-content:space-between; font-size:11.5px; '
                    'color:#64748b; margin-top:4px; padding:0 4px;">'
                    "<span>Asal (t) \u2192 Tujuan (t+1)</span>"
                    "<span>Lift &amp; Confidence</span></div>"
                )
                lift_fig = _build_top_rules_chart(chart_df, rule_type)
                st.plotly_chart(lift_fig, width="stretch", config={"displayModeBar": False})

    with col_spm:
        with st.container(border=True, key="card_ds_spm"):
            render_html(
                '<p class="card-title">PrefixSpan vs CloSpan</p>'
                '<p class="card-subtitle">Jumlah pola pada 5.000 sekuens</p>'
            )
            spm_fig = _build_prefixspan_chart()
            st.plotly_chart(spm_fig, width="stretch", config={"displayModeBar": False})
            render_html('<p class="card-subtitle" style="margin:2px 0 0 0;">Reduksi redundansi 0,00%</p>')

    # ---------------- Row 3: Rule Exploration Table + Closed Patterns & Action Cards ----------------
    col_tbl, col_side = st.columns([1.62, 1.0], gap="medium")

    with col_tbl:
        with st.container(border=True, key="card_ds_table"):
            render_html('<p class="card-title">Tabel Eksplorasi Aturan</p>')

            s_col, scope_col, exp_col = st.columns([2.6, 1.25, 1.1], gap="small")
            with s_col:
                search_aisle = st.text_input(
                    "Cari aisle",
                    placeholder="Cari aisle...",
                    key="ds_search",
                    label_visibility="collapsed",
                )
            with scope_col:
                tbl_scope = st.selectbox(
                    "Tampilkan",
                    options=["Semua Tipe", "Cross-Aisle", "Same-Aisle"],
                    index=0,
                    label_visibility="collapsed",
                )

            tbl_df = filtered_base.copy()
            if tbl_scope != "Semua Tipe":
                tbl_df = tbl_df[tbl_df["rule_type"] == tbl_scope]
            if search_aisle.strip():
                q_low = search_aisle.strip().lower()
                tbl_df = tbl_df[
                    tbl_df["aisle_t"].str.lower().str.contains(q_low, na=False)
                    | tbl_df["aisle_t_plus_1"].str.lower().str.contains(q_low, na=False)
                ]

            tbl_df = tbl_df.sort_values("sequence_lift", ascending=False)

            with exp_col:
                csv_bytes = tbl_df[
                    [
                        "rule_type",
                        "aisle_t",
                        "aisle_t_plus_1",
                        "sequence_support",
                        "sequence_confidence",
                        "sequence_lift",
                    ]
                ].to_csv(index=False).encode("utf-8")
                st.download_button(
                    label="Ekspor CSV",
                    data=csv_bytes,
                    file_name="aturan_transisi_aisle.csv",
                    mime="text/csv",
                    width="stretch",
                )

            if tbl_df.empty:
                st.info("Tidak ada aturan yang sesuai dengan pencarian atau filter.")
            else:
                if tbl_scope == "Semua Tipe" and not search_aisle.strip() and selected_aisle == "ALL":
                    cross_part = tbl_df[tbl_df["cross_aisle"]].head(4)
                    same_part = tbl_df[~tbl_df["cross_aisle"]].head(3)
                    view_rules = pd.concat([cross_part, same_part], ignore_index=True)
                else:
                    view_rules = tbl_df.head(10)

                rows_html = []
                for _, r in view_rules.iterrows():
                    if bool(r["cross_aisle"]):
                        badge = pill_badge_html("Cross", COLORS["info_bg"], COLORS["info_fg"])
                    elif float(r["sequence_lift"]) >= 5.0:
                        badge = pill_badge_html("Same", COLORS["warning_bg"], COLORS["warning_strong"])
                    else:
                        badge = pill_badge_html("Same", COLORS["brand_soft"], COLORS["brand_primary"])

                    rows_html.append(
                        "<tr>"
                        f"<td>{badge}</td>"
                        f'<td class="strong">{escape(str(r["rule_label"]))}</td>'
                        f'<td class="num">{fmt_pct_id(float(r["sequence_support"]), 2)}</td>'
                        f'<td class="num">{fmt_pct_id(float(r["sequence_confidence"]), 2)}</td>'
                        f'<td class="num">{fmt_dec_id(float(r["sequence_lift"]), 2)}x</td>'
                        "</tr>"
                    )

                render_html(
                    '<div class="bi-table-wrap"><table class="bi-table">'
                    "<thead><tr>"
                    "<th>Tipe</th><th>Asal (t) \u2192 Tujuan (t+1)</th>"
                    '<th class="num">Support</th><th class="num">Confidence</th><th class="num">Lift</th>'
                    "</tr></thead>"
                    f"<tbody>{''.join(rows_html)}</tbody>"
                    "</table></div>"
                    f'<p class="sidebar-caption" style="margin-top:8px;">Menampilkan {len(view_rules)} dari {fmt_int_id(len(tbl_df))} aturan lolos filter.</p>'
                )

    with col_side:
        with st.container(border=True, key="card_ds_closed"):
            render_html('<p class="card-title" style="margin-bottom:6px;">Pola Tertutup Terkuat (Support 15%)</p>')
            closed_rows = [
                f'<div class="closed-list-row">'
                f'<span style="color:#0f172a;">{escape(item["pattern"])}</span>'
                f'<span style="color:#64748b; font-weight:600; font-variant-numeric:tabular-nums;">'
                f'{fmt_pct_id(item["support_pct"], 2, already_pct=True)}</span></div>'
                for item in TOP_CLOSED_PATTERNS
            ]
            render_html("".join(closed_rows))

        with st.container(border=True, key="card_ds_actions"):
            render_html(
                '<p class="card-title" style="margin-bottom:10px;">Peluang Aksi</p>'
                '<div class="action-item" style="border-left-color:#457b9d;">'
                '<p class="action-title">Cross-Selling</p>'
                '<p class="action-desc">Bundel dry pasta &amp; fresh herbs, lift 1,83-2,30x</p></div>'
                '<div class="action-item" style="border-left-color:#0f766e;">'
                '<p class="action-title">Retensi Harian</p>'
                '<p class="action-desc">Fresh fruits &amp; vegetables memicu kunjungan ulang</p></div>'
                '<div class="action-item" style="border-left-color:#d97706;">'
                '<p class="action-title">Langganan Khusus</p>'
                '<p class="action-desc">Auto-restock energy drinks &amp; baby formula</p></div>'
            )
