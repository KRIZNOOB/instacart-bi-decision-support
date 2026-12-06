import streamlit as st


GLOBAL_CSS = """<style>
:root {
    --color-canvas: #f8fafc;
    --color-surface: #ffffff;
    --color-subtle: #f1f5f9;
    --color-border: #e2e8f0;
    --color-border-input: #cbd5e1;
    --color-text-primary: #0f172a;
    --color-text-secondary: #475569;
    --color-text-muted: #64748b;
    --color-brand-primary: #0f766e;
    --color-brand-chart: #2a9d8f;
    --color-brand-soft: #ccfbf1;
    --color-brand-subtle: #f0fdfa;
    --color-steel: #457b9d;
    --color-steel-soft: #eaf3f8;
    --color-info-bg: #f0f9ff;
    --color-info-fg: #0369a1;
    --color-warning-bar: #d97706;
    --color-warning-bg: #fffbeb;
    --color-warning-fg: #b45309;
    --color-warning-strong: #92400e;
}

.stApp {
    background-color: var(--color-canvas) !important;
    color: var(--color-text-primary);
}

/* Keep Streamlit header always transparent & non-blocking so it never covers the page title when sidebar collapses */
header[data-testid="stHeader"],
.stAppHeader {
    background: transparent !important;
    background-color: transparent !important;
    box-shadow: none !important;
    pointer-events: none !important;
    height: 2.75rem !important;
    min-height: 0 !important;
}

/* Hide only right-side deploy/menu actions; keep stToolbar alive so stExpandSidebarButton stays clickable */
[data-testid="stToolbarActions"],
[data-testid="stMainMenu"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
#MainMenu, footer {
    display: none !important;
}

/* Re-open sidebar button (visible when sidebar is collapsed) */
[data-testid="stExpandSidebarButton"] {
    pointer-events: auto !important;
    position: fixed !important;
    top: 14px !important;
    left: 14px !important;
    z-index: 60 !important;
    background-color: #ffffff !important;
    border: 1px solid var(--color-border) !important;
    border-radius: 8px !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08) !important;
}

/* Main content area: fluid full-width fill whether sidebar is open or collapsed */
section[data-testid="stMain"],
[data-testid="stMain"] {
    flex: 1 1 auto !important;
    width: 100% !important;
    min-width: 0 !important;
}

[data-testid="stMainBlockContainer"] {
    padding-top: 1.25rem !important;
    padding-bottom: 2rem !important;
    padding-left: 1.85rem !important;
    padding-right: 1.85rem !important;
    max-width: 100% !important;
    width: 100% !important;
    transition: padding-left 0.2s ease !important;
}

/* Sidebar: clean, standard, strictly left-aligned 268px rail when open; 0px when collapsed */
section[data-testid="stSidebar"] {
    background-color: var(--color-surface) !important;
    border-right: 1px solid var(--color-border) !important;
}

section[data-testid="stSidebar"][aria-expanded="true"] {
    width: 268px !important;
    min-width: 268px !important;
    max-width: 268px !important;
}

section[data-testid="stSidebar"][aria-expanded="false"] {
    width: 0 !important;
    min-width: 0 !important;
    max-width: 0 !important;
    border-right: none !important;
    overflow: hidden !important;
}

/* Give top-left breathing room for the floating expand button when sidebar is collapsed */
section[data-testid="stSidebar"][aria-expanded="false"] ~ section[data-testid="stMain"] [data-testid="stMainBlockContainer"],
section[data-testid="stSidebar"][aria-expanded="false"] ~ div [data-testid="stMainBlockContainer"] {
    padding-left: 3.75rem !important;
    padding-right: 2.25rem !important;
}

[data-testid="stSidebarContent"] {
    position: relative !important;
    overflow-y: hidden !important;
}

/* Keep collapse button neatly in top-right corner without eating 60px at top */
[data-testid="stSidebarHeader"] {
    position: absolute !important;
    top: 8px !important;
    right: 8px !important;
    height: auto !important;
    min-height: 0 !important;
    padding: 0 !important;
    margin: 0 !important;
    z-index: 20 !important;
    background: transparent !important;
}

[data-testid="stSidebarUserContent"] {
    padding: 1.1rem 1.25rem 1rem 1.25rem !important;
}

section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.45rem !important;
    align-items: stretch !important;
}

section[data-testid="stSidebar"] [data-testid="stElementContainer"] {
    width: 100% !important;
    text-align: left !important;
}

/* Sidebar typography — all strictly left-aligned */
.sidebar-brand-wrap {
    margin: 0 24px 6px 0;
    text-align: left;
}

.sidebar-brand-title {
    font-size: 20px;
    font-weight: 700;
    line-height: 26px;
    color: var(--color-text-primary);
    margin: 0;
    letter-spacing: -0.02em;
}

.sidebar-brand-sub {
    font-size: 11.5px;
    font-weight: 400;
    line-height: 15px;
    color: var(--color-text-muted);
    margin: 2px 0 0 0;
}

.sidebar-divider {
    height: 1px;
    background-color: var(--color-border);
    margin: 6px 0;
}

.sidebar-section-label {
    font-size: 11px;
    font-weight: 600;
    line-height: 15px;
    color: var(--color-text-muted);
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin: 0 0 2px 0;
    text-align: left;
}

.sidebar-slider-stack {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 1px;
    margin: 2px 0 -4px 0;
    text-align: left;
}

.sidebar-slider-stack .lbl {
    font-size: 12.5px;
    font-weight: 500;
    line-height: 17px;
    color: var(--color-text-primary);
}

.sidebar-slider-stack .val {
    font-size: 12.5px;
    font-weight: 600;
    line-height: 17px;
    color: var(--color-brand-primary);
}

.sidebar-caption {
    font-size: 11px;
    font-weight: 400;
    line-height: 15px;
    color: var(--color-text-muted);
    margin: -2px 0 0 0;
    text-align: left;
}

.sidebar-footer {
    border-top: 1px solid var(--color-border);
    padding-top: 10px;
    margin-top: 14px;
    font-size: 11px;
    line-height: 15px;
    color: var(--color-text-muted);
    text-align: left;
    word-break: break-word;
}

/* Native Streamlit widget labels inside sidebar */
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
    margin-bottom: 4px !important;
    min-height: 0 !important;
    text-align: left !important;
}

section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    font-size: 12.5px !important;
    font-weight: 500 !important;
    line-height: 17px !important;
    color: var(--color-text-primary) !important;
    margin: 0 !important;
    text-align: left !important;
}

/* Sidebar navigation buttons — exact Streamlit 1.68 descendant & stBaseButton-* selectors */
section[data-testid="stSidebar"] [data-testid="stButton"] button {
    width: 100% !important;
    height: 38px !important;
    min-height: 38px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    text-align: left !important;
    padding: 0 12px !important;
    border-radius: 10px !important;
    border: none !important;
    box-shadow: none !important;
    transition: background-color 0.15s ease, color 0.15s ease !important;
}

section[data-testid="stSidebar"] [data-testid="stButton"] button [data-testid="stMarkdownContainer"] {
    width: 100% !important;
    text-align: left !important;
}

section[data-testid="stSidebar"] [data-testid="stButton"] button p {
    font-size: 12.5px !important;
    font-weight: 500 !important;
    line-height: 17px !important;
    margin: 0 !important;
    text-align: left !important;
    white-space: nowrap !important;
}

section[data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"] {
    background-color: transparent !important;
    color: var(--color-text-secondary) !important;
    border: none !important;
}

section[data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"]:hover {
    background-color: var(--color-subtle) !important;
    color: var(--color-text-primary) !important;
}

section[data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-primary"] {
    background-color: var(--color-brand-soft) !important;
    color: var(--color-brand-primary) !important;
    border: none !important;
    border-radius: 10px !important;
}

section[data-testid="stSidebar"] [data-testid="stButton"] button[data-testid="stBaseButton-primary"] p {
    font-weight: 600 !important;
    color: var(--color-brand-primary) !important;
}

/* Reset & Primary CTA buttons inside sidebar (centered text, bordered/solid) */
section[data-testid="stSidebar"] .st-key-bi_reset_btn button,
section[data-testid="stSidebar"] .st-key-ds_reset_btn button {
    justify-content: center !important;
    text-align: center !important;
    height: 38px !important;
    min-height: 38px !important;
    border-radius: 6px !important;
    border: 1px solid var(--color-border-input) !important;
    background-color: #ffffff !important;
    color: var(--color-text-primary) !important;
    margin-top: 4px !important;
}

section[data-testid="stSidebar"] .st-key-bi_reset_btn button [data-testid="stMarkdownContainer"],
section[data-testid="stSidebar"] .st-key-ds_reset_btn button [data-testid="stMarkdownContainer"],
section[data-testid="stSidebar"] .st-key-bi_reset_btn button p,
section[data-testid="stSidebar"] .st-key-ds_reset_btn button p {
    text-align: center !important;
    color: var(--color-text-primary) !important;
}

section[data-testid="stSidebar"] .st-key-bi_reset_btn button:hover,
section[data-testid="stSidebar"] .st-key-ds_reset_btn button:hover {
    background-color: var(--color-canvas) !important;
    border-color: var(--color-text-muted) !important;
}

section[data-testid="stSidebar"] .st-key-sim_run_btn button {
    justify-content: center !important;
    text-align: center !important;
    height: 38px !important;
    min-height: 38px !important;
    border-radius: 6px !important;
    border: none !important;
    background-color: var(--color-brand-primary) !important;
    color: #ffffff !important;
    margin-top: 4px !important;
}

section[data-testid="stSidebar"] .st-key-sim_run_btn button [data-testid="stMarkdownContainer"],
section[data-testid="stSidebar"] .st-key-sim_run_btn button p {
    text-align: center !important;
    color: #ffffff !important;
    font-weight: 500 !important;
}

section[data-testid="stSidebar"] .st-key-sim_run_btn button:hover {
    background-color: #0d645d !important;
}

/* Compact sidebar selectboxes */
section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    min-height: 36px !important;
    font-size: 12.5px !important;
    border: 1px solid var(--color-border) !important;
    border-radius: 6px !important;
    background-color: #ffffff !important;
}

/* Sidebar sliders: hide duplicate floating thumb value */
section[data-testid="stSidebar"] [data-testid="stSlider"] {
    padding-top: 2px !important;
    padding-bottom: 0 !important;
}

section[data-testid="stSidebar"] [data-testid="stSliderThumbValue"] {
    display: none !important;
}

section[data-testid="stSidebar"] [data-testid="stSliderTickBar"] {
    font-size: 11px !important;
    color: var(--color-text-muted) !important;
}

/* Standard left-aligned toggle switch (no awkward row-reverse) */
section[data-testid="stSidebar"] [data-testid="stCheckbox"] label {
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    gap: 8px !important;
    padding: 3px 0 !important;
}

section[data-testid="stSidebar"] [data-testid="stCheckbox"] label p {
    font-size: 12.5px !important;
    font-weight: 500 !important;
    color: var(--color-text-primary) !important;
    margin: 0 !important;
}

/* General form inputs */
div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div {
    background-color: #ffffff !important;
    border-color: var(--color-border) !important;
    border-radius: 6px !important;
    font-size: 12.5px !important;
}

/* Segmented control (Streamlit 1.68 stButtonGroup): full-width 50/50 Figma pill */
[data-testid="stButtonGroup"] [role="radiogroup"],
[data-testid="stButtonGroup"] > div > div {
    background-color: var(--color-subtle) !important;
    padding: 3px !important;
    border-radius: 6px !important;
    width: 100% !important;
}

[data-testid="stButtonGroup"] button {
    border-radius: 4px !important;
    font-size: 12px !important;
    font-weight: 500 !important;
    color: var(--color-text-muted) !important;
    border: none !important;
    background: transparent !important;
    height: 30px !important;
    min-height: 30px !important;
}

[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"],
[data-testid="stButtonGroup"] button[aria-checked="true"] {
    background-color: var(--color-brand-soft) !important;
    color: var(--color-brand-primary) !important;
    font-weight: 600 !important;
}

/* Streamlit 1.68 white Figma cards via explicit st.container(border=True, key="card_*") */
[class*="st-key-card_"] {
    background-color: var(--color-surface) !important;
    border: 1px solid var(--color-border) !important;
    border-radius: 12px !important;
    box-shadow: 0 2px 4px rgba(15, 23, 42, 0.04) !important;
    padding: 20px 22px !important;
}

/* Page header */
.page-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    margin: 0 0 6px 0;
    flex-wrap: wrap;
}

.page-title {
    font-size: 22px;
    font-weight: 700;
    line-height: 30px;
    color: var(--color-text-primary);
    margin: 0;
    letter-spacing: -0.02em;
}

.page-subtitle {
    font-size: 13px;
    font-weight: 400;
    line-height: 19px;
    color: var(--color-text-muted);
    margin: 2px 0 0 0;
}

.header-pill {
    display: inline-flex;
    align-items: center;
    height: 28px;
    padding: 0 12px;
    border-radius: 14px;
    font-size: 11.5px;
    font-weight: 500;
    line-height: 16px;
    white-space: nowrap;
}

/* KPI Cards */
.kpi-card {
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: 12px;
    box-shadow: 0 2px 4px rgba(15, 23, 42, 0.04);
    padding: 18px 20px;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

.kpi-label {
    font-size: 12.5px;
    font-weight: 500;
    line-height: 17px;
    color: var(--color-text-muted);
    margin: 0;
}

.kpi-value {
    font-size: 28px;
    font-weight: 700;
    line-height: 36px;
    color: var(--color-text-primary);
    margin: 4px 0;
    letter-spacing: -0.02em;
}

.kpi-sub {
    font-size: 11.5px;
    font-weight: 400;
    line-height: 16px;
    color: var(--color-text-muted);
    margin: 0;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* Card headings */
.card-title {
    font-size: 15px;
    font-weight: 600;
    line-height: 21px;
    color: var(--color-text-primary);
    margin: 0 0 2px 0;
}

.card-subtitle {
    font-size: 12.5px;
    font-weight: 400;
    line-height: 17px;
    color: var(--color-text-muted);
    margin: 0 0 8px 0;
}

/* Custom Figma-style clean HTML tables */
.bi-table-wrap {
    width: 100%;
    overflow-x: auto;
    margin-top: 4px;
}

.bi-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12.5px;
    line-height: 17px;
}

.bi-table thead tr {
    background-color: var(--color-subtle);
}

.bi-table thead th {
    padding: 9px 10px;
    font-size: 11.5px;
    font-weight: 600;
    line-height: 15px;
    color: var(--color-text-muted);
    text-align: left;
    white-space: nowrap;
}

.bi-table thead th:first-child {
    border-top-left-radius: 6px;
    border-bottom-left-radius: 6px;
}

.bi-table thead th:last-child {
    border-top-right-radius: 6px;
    border-bottom-right-radius: 6px;
}

.bi-table tbody td {
    padding: 12px 10px;
    border-bottom: 1px solid var(--color-border);
    color: var(--color-text-primary);
    vertical-align: middle;
}

.bi-table tbody tr:hover {
    background-color: #f8fafc;
}

.bi-table .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}

.bi-table .muted {
    color: var(--color-text-muted);
}

.bi-table .strong {
    font-weight: 500;
    color: var(--color-text-primary);
}

.bi-table .brand-num {
    color: var(--color-brand-primary);
    font-weight: 500;
}

.pill-badge {
    display: inline-flex;
    align-items: center;
    height: 22px;
    padding: 0 9px;
    border-radius: 11px;
    font-size: 11.5px;
    font-weight: 500;
    line-height: 15px;
    white-space: nowrap;
}

/* Probability bar cell */
.prob-cell {
    display: flex;
    align-items: center;
    gap: 8px;
    white-space: nowrap;
}

.prob-track {
    width: 56px;
    height: 6px;
    background-color: var(--color-subtle);
    border-radius: 3px;
    overflow: hidden;
    flex-shrink: 0;
}

.prob-fill {
    height: 100%;
    border-radius: 3px;
}

.threshold-divider-row td {
    padding: 6px 10px !important;
    border-bottom: none !important;
    background: transparent !important;
}

.threshold-divider {
    display: flex;
    align-items: center;
    gap: 10px;
    color: var(--color-text-muted);
    font-size: 11.5px;
    font-weight: 500;
}

.threshold-divider::before,
.threshold-divider::after {
    content: "";
    flex: 1;
    border-top: 1.5px dashed #f87171;
}

.ignored-row td {
    background-color: var(--color-canvas) !important;
    color: var(--color-text-muted) !important;
    border-bottom: none !important;
}

.ignored-row td:first-child {
    border-top-left-radius: 6px;
    border-bottom-left-radius: 6px;
}

.ignored-row td:last-child {
    border-top-right-radius: 6px;
    border-bottom-right-radius: 6px;
}

/* Sensitivity stacked bar */
.sens-block {
    margin-bottom: 14px;
}

.sens-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    margin-bottom: 2px;
}

.sens-title {
    font-size: 12.5px;
    font-weight: 600;
    color: var(--color-text-primary);
}

.sens-tag {
    font-size: 11px;
    color: var(--color-text-muted);
}

.sens-formula {
    font-size: 11.5px;
    color: var(--color-text-muted);
    margin-bottom: 6px;
}

.sens-bar {
    display: flex;
    width: 100%;
    height: 28px;
    border-radius: 5px;
    overflow: hidden;
}

.sens-seg {
    display: flex;
    align-items: center;
    justify-content: center;
    color: #ffffff;
    font-size: 11px;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
}

.sens-legend {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px 14px;
    margin-top: 12px;
    margin-bottom: 8px;
}

.sens-legend-item {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 11.5px;
    color: var(--color-text-muted);
}

.sens-swatch {
    width: 8px;
    height: 8px;
    border-radius: 2px;
    flex-shrink: 0;
}

/* Closed pattern list & action cards */
.closed-list-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px solid var(--color-border);
    font-size: 12.5px;
}

.closed-list-row:last-child {
    border-bottom: none;
}

.action-item {
    border-left: 4px solid var(--color-brand-primary);
    padding: 2px 0 2px 12px;
    margin-bottom: 12px;
}

.action-item:last-child {
    margin-bottom: 0;
}

.action-title {
    font-size: 12.5px;
    font-weight: 600;
    color: var(--color-text-primary);
    margin: 0 0 2px 0;
}

.action-desc {
    font-size: 12px;
    color: var(--color-text-muted);
    margin: 0;
}

/* SHAP explanation callout */
.shap-note {
    background-color: var(--color-brand-subtle);
    border-radius: 6px;
    padding: 12px 14px;
    font-size: 12.5px;
    line-height: 18px;
    color: var(--color-brand-primary);
    margin-top: 6px;
}

/* Cross-aisle complement rows */
.complement-rule {
    font-size: 12.5px;
    font-weight: 500;
    color: var(--color-text-primary);
    margin: 0 0 2px 0;
}

.complement-lift {
    font-size: 11.5px;
    font-weight: 600;
    color: var(--color-steel);
    margin: 0;
}

/* Download & compact action buttons in cards */
div[data-testid="stDownloadButton"] > button {
    height: 38px !important;
    border-radius: 6px !important;
    border: 1px solid var(--color-border) !important;
    background-color: #ffffff !important;
    color: var(--color-text-primary) !important;
    font-size: 12.5px !important;
    font-weight: 500 !important;
    padding: 0 10px !important;
}

div[data-testid="stDownloadButton"] > button:hover {
    background-color: var(--color-canvas) !important;
    border-color: var(--color-border-input) !important;
}

/* Main area secondary buttons (+ Keranjang) */
section.main [data-testid="stButton"] button[data-testid="stBaseButton-secondary"] {
    height: 34px !important;
    border-radius: 6px !important;
    border: 1px solid var(--color-border) !important;
    background-color: #ffffff !important;
    color: var(--color-text-primary) !important;
    font-size: 12px !important;
    font-weight: 500 !important;
    padding: 0 10px !important;
}

section.main [data-testid="stButton"] button[data-testid="stBaseButton-secondary"]:hover {
    background-color: var(--color-brand-subtle) !important;
    border-color: var(--color-brand-primary) !important;
    color: var(--color-brand-primary) !important;
}
</style>"""


def inject_global_styles() -> None:
    # st.html sends style-only tags to the event container (zero layout height!)
    st.html(GLOBAL_CSS)
