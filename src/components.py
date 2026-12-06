from html import escape
from typing import Iterable

import plotly.graph_objects as go
import streamlit as st

from src.config import COLORS, NAV_PAGES

PLOTLY_FONT = "Poppins, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"


def clean_html(raw_html: str) -> str:
    """Strip indentation and empty lines for compact HTML output."""
    return "".join(line.strip() for line in raw_html.splitlines() if line.strip())


def render_html(raw_html: str) -> None:
    """Render pure HTML via st.html() — bypasses Markdown parser completely."""
    st.html(clean_html(raw_html))


def render_sidebar_nav(active_page: str) -> str:
    """Render compact brand title and 3-frame navigation inside Streamlit sidebar."""
    render_html(
        """
        <div class="sidebar-brand-wrap">
            <p class="sidebar-brand-title">Instacart BI</p>
            <p class="sidebar-brand-sub">Decision Support Layer</p>
        </div>
        """
    )

    selected = active_page
    for key, label in NAV_PAGES:
        btn_type = "primary" if key == active_page else "secondary"
        if st.button(label, key=f"nav_{key}", type=btn_type, width="stretch"):
            selected = key

    render_html('<div class="sidebar-divider"></div>')
    return selected


def render_sidebar_footer(source_text: str) -> None:
    render_html(f'<div class="sidebar-footer">{escape(source_text)}</div>')


def render_sidebar_slider_header(label: str, value_text: str) -> None:
    render_html(
        f"""
        <div class="sidebar-slider-stack">
            <span class="lbl">{escape(label)}</span>
            <span class="val">{escape(value_text)}</span>
        </div>
        """
    )


def render_page_header(
    title: str,
    subtitle: str,
    pill_text: str,
    pill_bg: str = COLORS["subtle"],
    pill_fg: str = COLORS["text_muted"],
) -> None:
    render_html(
        f"""
        <div class="page-header">
            <div>
                <h1 class="page-title">{escape(title)}</h1>
                <p class="page-subtitle">{escape(subtitle)}</p>
            </div>
            <div class="header-pill" style="background:{pill_bg}; color:{pill_fg};">
                {escape(pill_text)}
            </div>
        </div>
        """
    )


def render_kpi_row(cards: Iterable[dict[str, str]]) -> None:
    card_list = list(cards)
    cols = st.columns(len(card_list), gap="medium")
    for col, card in zip(cols, card_list):
        with col:
            render_html(
                f"""
                <div class="kpi-card">
                    <p class="kpi-label">{escape(card["label"])}</p>
                    <p class="kpi-value">{escape(card["value"])}</p>
                    <p class="kpi-sub" title="{escape(card["sub"])}">{escape(card["sub"])}</p>
                </div>
                """
            )


def pill_badge_html(text: str, bg: str, fg: str) -> str:
    return (
        f'<span class="pill-badge" style="background:{bg}; color:{fg};">'
        f"{escape(text)}</span>"
    )


def style_plotly_fig(fig: go.Figure, height: int = 350, margin: dict | None = None) -> go.Figure:
    """Apply consistent Figma-matched Plotly styling with Poppins typography."""
    fig.update_layout(
        font=dict(
            family=PLOTLY_FONT,
            size=12,
            color=COLORS["text_primary"],
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=margin or dict(l=8, r=16, t=20, b=20),
        hoverlabel=dict(
            bgcolor="#ffffff",
            bordercolor=COLORS["border"],
            font=dict(family=PLOTLY_FONT, size=12, color=COLORS["text_primary"]),
        ),
    )
    return fig
