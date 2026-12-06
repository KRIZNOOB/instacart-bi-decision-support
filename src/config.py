from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ARTIFACTS_DIR = (
    ROOT_DIR / "data" / "artifacts"
    if (ROOT_DIR / "data" / "artifacts").exists()
    else ROOT_DIR / "artifacts"
)

# Design tokens directly from Figma (PEIB FIX)
COLORS = {
    "canvas": "#f8fafc",
    "surface": "#ffffff",
    "subtle": "#f1f5f9",
    "border": "#e2e8f0",
    "border_input": "#cbd5e1",
    "text_primary": "#0f172a",
    "text_secondary": "#475569",
    "text_muted": "#64748b",
    "brand_primary": "#0f766e",
    "brand_chart": "#2a9d8f",
    "brand_soft": "#ccfbf1",
    "brand_subtle": "#f0fdfa",
    "steel_blue": "#457b9d",
    "steel_soft": "#eaf3f8",
    "info_bg": "#f0f9ff",
    "info_fg": "#0369a1",
    "warning_bar": "#d97706",
    "warning_fg": "#b45309",
    "warning_bg": "#fffbeb",
    "warning_strong": "#92400e",
    "benchmark_red": "#ef4444",
}

QUADRANT_MAP = {
    0: "Habitual Staple",
    1: "Niche/Occasional",
    2: "Slow-Moving Necessity",
    3: "Novelty/Fad",
}

QUADRANT_SHORT = {
    "Habitual Staple": "Habitual Staple",
    "Slow-Moving Necessity": "Slow-Moving",
    "Novelty/Fad": "Novelty",
    "Niche/Occasional": "Niche",
}

QUADRANT_COLORS = {
    "Habitual Staple": COLORS["brand_primary"],
    "Slow-Moving Necessity": COLORS["steel_blue"],
    "Novelty/Fad": COLORS["warning_bar"],
    "Niche/Occasional": COLORS["text_muted"],
}

QUADRANT_BADGE_STYLES = {
    "Habitual Staple": (COLORS["brand_soft"], COLORS["brand_primary"]),
    "Slow-Moving Necessity": (COLORS["steel_soft"], COLORS["steel_blue"]),
    "Novelty/Fad": (COLORS["warning_bg"], COLORS["warning_strong"]),
    "Niche/Occasional": (COLORS["subtle"], COLORS["text_muted"]),
}

ANOMALY_DEPARTMENTS = {"missing", "other"}

# Verified pipeline constants from Pipeline.ipynb (CRISP-DM v2_leakage_free)
PIPELINE_CONSTANTS = {
    "total_prior_rows": 20_641_991,
    "total_departments": 21,
    "valid_departments": 19,
    "sensor_30d_pct": 11.49,
    "global_rpr_pct": 58.94,
    "avg_basket_items": 10.55,
    "all_new_basket_pct": 6.56,
    "total_aisles": 134,
    "total_transitions_dev": 1_533_312,
    "dev_users": 104_968,
    "holdout_users": 26_241,
    "new_item_opportunity_pct": 40.14,  # 100 - 59.86 recall ceiling
    "hab_cut": 0.25,
    "biweek_cut": 0.50,
}

# Verified PrefixSpan vs CloSpan experiment on 5,000 dev sequences (Pipeline.ipynb Cell 35)
SPM_COMPARISON = [
    {"support": "10%", "min_users": 500, "prefixspan": 143, "clospan": 143, "reduction_pct": 0.00},
    {"support": "15%", "min_users": 750, "prefixspan": 38, "clospan": 38, "reduction_pct": 0.00},
    {"support": "20%", "min_users": 1000, "prefixspan": 15, "clospan": 15, "reduction_pct": 0.00},
    {"support": "25%", "min_users": 1250, "prefixspan": 7, "clospan": 7, "reduction_pct": 0.00},
]

# Top closed sequential patterns at support >= 15% (Pipeline.ipynb Cell 35)
TOP_CLOSED_PATTERNS = [
    {"pattern": "fresh fruits \u2192 fresh fruits", "support_pct": 48.96, "users": 2448},
    {"pattern": "fresh fruits \u00d73", "support_pct": 37.08, "users": 1854},
    {"pattern": "fresh vegetables \u00d72", "support_pct": 36.98, "users": 1849},
    {"pattern": "fresh fruits \u2192 fresh vegetables", "support_pct": 33.82, "users": 1691},
]

NAV_PAGES = [
    ("bi_phi", "Dashboard BI & PHI"),
    ("aisle_rules", "Aturan Transisi Aisle (DS)"),
    ("buy_it_again", "Simulasi Buy It Again"),
]


def fmt_int_id(val: float | int) -> str:
    """Format integer with Indonesian thousand separator (dot)."""
    return f"{int(round(val)):,}".replace(",", ".")


def fmt_dec_id(val: float, decimals: int = 2) -> str:
    """Format decimal with Indonesian comma decimal separator."""
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_pct_id(val_ratio: float, decimals: int = 2, already_pct: bool = False) -> str:
    """Format ratio (0-1) or percentage (0-100) using Indonesian comma decimal."""
    v = val_ratio if already_pct else val_ratio * 100.0
    return f"{fmt_dec_id(v, decimals)}%"
