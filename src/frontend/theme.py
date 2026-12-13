from nicegui import ui

# =============================================================================
# COLOR PALETTE
# =============================================================================
# Define your brand colors here. Change these values to customize the theme.

COLORS = {
    # Primary brand color - used for main actions, highlights
    "primary": "#39489e",  # Indigo
    # Secondary brand color - used for secondary actions
    "secondary": "#ff2866",  # Pink
    # Neutral color - used for less prominent elements
    "neutral": "#90a4ae",  # Blue Gray (lighter)
    # Accent color - for special highlights
    "accent": "#ff7043",  # Deep Orange
    # Background colors (dark mode)
    "background": "#121212",  # Dark background
    "surface": "#1e1e1e",  # Card/surface background (slightly lighter)
    "surface_elevated": "#2d2d2d",  # Elevated surfaces (dialogs, menus)
    # Text colors (light for dark mode)
    "text_primary": "#ffffff",  # Main text (white)
    "text_secondary": "#b0b0b0",  # Secondary text (light gray)
    "text_muted": "#9e9e9e",  # Muted text; lightest gray that still passes 4.5:1 on surface
    # Indigo tint for text, icons, focus and selection on dark surfaces (primary itself is too dark for text)
    "primary_light": "#8c9eff",
    # Semantic colors (slightly brighter for dark mode)
    "positive": "#66bb6a",  # Success/positive actions
    "negative": "#ef5350",  # Error/destructive actions
    "warning": "#ffb74d",  # Warning states
    "info": "#42a5f5",  # Informational
    # Dark mode colors for Quasar
    "dark": "#1e1e1e",
    "dark_page": "#121212",
}


# =============================================================================
# CSS CLASS DEFINITIONS
# =============================================================================
# Custom CSS classes that use our color palette


def get_custom_css() -> str:
    """Generate custom CSS using our color palette."""
    return f"""
    :root {{
        --color-primary: {COLORS["primary"]};
        --color-secondary: {COLORS["secondary"]};
        --color-neutral: {COLORS["neutral"]};
        --color-accent: {COLORS["accent"]};
        --color-background: {COLORS["background"]};
        --color-surface: {COLORS["surface"]};
        --color-surface-elevated: {COLORS["surface_elevated"]};
        --color-text-primary: {COLORS["text_primary"]};
        --color-text-secondary: {COLORS["text_secondary"]};
        --color-text-muted: {COLORS["text_muted"]};
    }}

    /* Background utility classes */
    .bg-app {{ background-color: {COLORS["background"]} !important; }}
    .bg-surface {{ background-color: {COLORS["surface"]} !important; }}
    .bg-surface-elevated {{ background-color: {COLORS["surface_elevated"]} !important; }}
    .bg-primary {{ background-color: {COLORS["primary"]} !important; }}
    .bg-secondary {{ background-color: {COLORS["secondary"]} !important; }}
    .bg-neutral {{ background-color: {COLORS["neutral"]} !important; }}

    /* Text utility classes */
    .text-app-primary {{ color: {COLORS["text_primary"]} !important; }}
    .text-app-secondary {{ color: {COLORS["text_secondary"]} !important; }}
    .text-app-muted {{ color: {COLORS["text_muted"]} !important; }}
    .text-primary-light {{ color: {COLORS["primary_light"]} !important; }}
    .text-on-primary {{ color: white !important; }}
    .text-on-secondary {{ color: white !important; }}

    /* Border utility classes */
    .border-primary {{ border-color: {COLORS["primary"]} !important; }}
    .border-secondary {{ border-color: {COLORS["secondary"]} !important; }}
    .border-neutral {{ border-color: {COLORS["neutral"]} !important; }}

    /* Dark mode overrides for Quasar components */
    .q-card {{
        background-color: {COLORS["surface"]} !important;
        color: {COLORS["text_primary"]} !important;
        border-radius: 16px !important;
        box-shadow: none !important;
    }}
    .q-dialog__inner > div, .q-dialog .q-card, .q-menu {{
        background-color: {COLORS["surface_elevated"]} !important;
        color: {COLORS["text_primary"]} !important;
    }}

    .q-tab-panels {{
        background-color: transparent !important;
    }}

    .q-tab-panel {{
        color: {COLORS["text_primary"]} !important;
    }}

    .q-field__control {{
        color: {COLORS["text_primary"]} !important;
    }}

    .q-field__label {{
        color: {COLORS["text_secondary"]} !important;
    }}

    .q-input, .q-field__native {{
        color: {COLORS["text_primary"]} !important;
    }}

    /* Dense fields sized to sit level with the 44px / 48px buttons beside them */
    .field-44 .q-field__control, .field-44 .q-field__marginal {{ height: 44px; min-height: 44px; }}
    .field-48 .q-field__control, .field-48 .q-field__marginal {{ height: 48px; min-height: 48px; }}
    .field-48 .q-field__control {{ border-radius: 12px; }}
    .field-48:not(.q-field--float) .q-field__label {{ top: 14px; }}

    /* Focus, motion, numbers */
    :focus-visible {{ outline: 2px solid {COLORS["primary_light"]}; outline-offset: 2px; }}
    .q-btn, a {{ transition: background-color .18s ease, border-color .18s ease, color .18s ease, transform .1s ease; }}
    .q-btn:active:not([disabled]) {{ transform: scale(.97); }}
    @media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
    .num {{ font-variant-numeric: tabular-nums; }}
    .card-id {{ font-family: 'Roboto Mono', ui-monospace, Menlo, Consolas, monospace; letter-spacing: .04em; }}
    @media (max-width: 900px) {{ .hide-sm {{ display: none !important; }} }}

    /* Header: icon tabs, the active one on a filled pill instead of an underline */
    .app-tabs .q-tab {{
        min-height: 44px; padding: 0 14px; border-radius: 10px;
        color: {COLORS["text_secondary"]}; font-size: 15px; font-weight: 500;
    }}
    .app-tabs .q-tab--active {{ background: {COLORS["surface_elevated"]}; color: {COLORS["text_primary"]}; }}
    .app-tabs .q-tab--active .q-tab__icon {{ color: {COLORS["primary_light"]}; }}
    .app-tabs .q-tab__label {{ font-size: 15px; }}

    /* API status pill; details panel on hover, keyboard focus or tap (.open) */
    .api-status {{
        position: relative; display: flex; align-items: center; gap: 8px; height: 36px; padding: 0 14px;
        border-radius: 999px; border: 0; background: {COLORS["surface_elevated"]};
        color: {COLORS["text_secondary"]}; font: inherit; font-size: 13px; cursor: default;
    }}
    .api-status.offline {{ background: rgba(239, 83, 80, .18); color: #ffcdd2; }}
    .api-dot {{ width: 8px; height: 8px; border-radius: 50%; background: {COLORS["positive"]}; }}
    .api-status.offline .api-dot {{ background: {COLORS["negative"]}; }}
    .api-tip {{
        position: absolute; top: calc(100% + 8px); right: 0; z-index: 10; white-space: nowrap; text-align: left;
        background: {COLORS["surface_elevated"]}; border: 1px solid #3a3a3a; border-radius: 10px; padding: 10px 12px;
        color: {COLORS["text_primary"]}; line-height: 1.5; box-shadow: 0 8px 24px rgba(0, 0, 0, .5);
        opacity: 0; transform: translateY(-4px); pointer-events: none;
        transition: opacity .15s ease, transform .15s ease;
    }}
    .api-status:hover .api-tip, .api-status:focus-visible .api-tip, .api-status.open .api-tip {{
        opacity: 1; transform: none;
    }}
    @media (max-width: 900px) {{
        .api-status {{ width: 44px; height: 44px; padding: 0; justify-content: center; background: transparent; }}
        .api-status.offline {{ background: transparent; }}
    }}

    /* Amount presets and steppers: one selected state, no competing fills */
    .amount-btn {{
        background: {COLORS["surface_elevated"]} !important; color: {COLORS["text_primary"]} !important;
        border: 2px solid {COLORS["surface_elevated"]}; border-radius: 12px !important; font-weight: 700;
    }}
    .amount-btn.selected {{ background: {COLORS["primary"]} !important; border-color: {COLORS["primary_light"]}; }}
    /* Quasar's focus overlay would wash out the selected fill after a click */
    .amount-btn.selected .q-focus-helper {{ display: none; }}
    .amount-step {{ border: 1px solid #3a3a3a; font-weight: 500; }}

    /* Card strip tile: indigo while scanning or holding a card, green once the card is done */
    .scan-tile {{
        width: 64px; height: 64px; flex: none; border-radius: 18px; background: rgba(57, 72, 158, .3);
        display: flex; align-items: center; justify-content: center;
    }}
    .scan-tile.done {{ background: rgba(102, 187, 106, .15); }}

    /* Card holder: one pill shape, the hue tells adult from under 18 */
    .holder-badge {{
        display: inline-block; padding: 3px 12px; border-radius: 999px; font-size: 13px; font-weight: 700;
        white-space: nowrap; background: {COLORS["surface_elevated"]}; color: #d0d0d0;
    }}
    .holder-badge.minor {{ background: rgba(140, 158, 255, .2); color: {COLORS["primary_light"]}; }}

    /* Manage: filter chips and roomier rows */
    .chip {{
        height: 44px; padding: 0 16px; border-radius: 999px !important; border: 1px solid #3a3a3a;
        color: {COLORS["text_secondary"]} !important; font-weight: 500;
    }}
    .chip[aria-pressed="true"] {{
        background: {COLORS["primary"]} !important; border-color: {COLORS["primary_light"]}; color: #fff !important;
    }}
    .manage-table tbody td {{ height: 56px; padding-top: 6px; padding-bottom: 6px; }}
    .manage-table .q-table__top {{ padding: 0 0 4px; }}
    """


# =============================================================================
# THEME APPLICATION
# =============================================================================


def apply_theme() -> None:
    """Apply the theme to the NiceGUI app."""
    # Enable dark mode
    ui.dark_mode(True)

    # Set Quasar's built-in color system
    ui.colors(
        primary=COLORS["primary"],
        secondary=COLORS["secondary"],
        accent=COLORS["accent"],
        positive=COLORS["positive"],
        negative=COLORS["negative"],
        warning=COLORS["warning"],
        info=COLORS["info"],
        dark=COLORS["dark"],
        dark_page=COLORS["dark_page"],
    )

    # Add custom CSS for additional styling options
    ui.add_css(get_custom_css())

    # Style the body background
    ui.query("body").classes("bg-app")


def apply_page_background() -> None:
    """Apply background styling to the current page."""
    ui.query("body").style(f"background-color: {COLORS['background']}")


# =============================================================================
# STYLE HELPERS
# =============================================================================
# Convenience functions for consistent styling across components


class Styles:
    """Pre-defined style class combinations for common UI patterns."""

    # Headers and titles
    HEADER = "text-app-primary font-bold"
    SUBHEADER = "text-app-secondary font-semibold"

    # Body text
    TEXT = "text-app-primary"
    TEXT_SECONDARY = "text-app-secondary"
    TEXT_MUTED = "text-app-muted"

    # Cards and containers
    CARD = "bg-surface"

    # Buttons (use with color prop for Quasar colors)
    BUTTON_PRIMARY = ""  # Use color="primary" prop
    BUTTON_SECONDARY = ""  # Use color="secondary" prop

    # Status indicators
    STATUS_SUCCESS = "text-positive"
    STATUS_ERROR = "text-negative"
    STATUS_WARNING = "text-warning"
    STATUS_INFO = "text-info"
