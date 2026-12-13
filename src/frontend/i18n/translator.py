from dataclasses import dataclass
from pathlib import Path

import yaml

from src.frontend.core.config import config as cfg

TRANSLATION_DIR = Path(__file__).parent / "translations"


@dataclass
class Translations:
    action: str
    amount: str
    balance: str
    cancel: str
    clear: str
    created_at: str
    delete: str
    nfc_card_not_registered: str
    nfc_timeout: str
    refresh: str
    request_error: str
    tab_config: str
    tab_create: str
    tab_history: str
    tab_manage: str
    tab_top_up: str
    app_name: str
    api_connected: str
    api_offline: str
    api_status_connected: str
    api_status_offline: str
    api_status_checked: str
    api_status_checked_failed: str
    card_scan: str
    card_scan_another: str
    card_clear: str
    card_ready: str
    card_busy: str
    card_scanning: str
    card_simulating: str
    card_found: str
    card_no_card: str
    card_not_registered: str
    card_register: str
    holder_adult: str
    holder_minor: str
    topup_scan_title: str
    topup_current: str
    topup_after: str
    topup_add_to_card: str
    topup_adding: str
    topup_failed: str
    topup_added: str
    topup_new_balance: str
    topup_was: str
    topup_scan_next: str
    topup_view_history: str
    session_last: str
    topup_unregistered: str
    topup_unregistered_hint: str
    topup_session_empty: str
    topup_session_total: str
    create_scan_title: str
    create_holder: str
    create_adult_hint: str
    create_minor_hint: str
    create_starting_balance: str
    create_card: str
    create_creating: str
    create_done: str
    create_exists: str
    create_top_up_instead: str
    create_reset_open: str
    create_reset_now: str
    create_reset_hint: str
    create_reset_cta: str
    create_reset_done: str
    create_register_next: str
    create_session_empty: str
    create_session_total: str
    history_card_id: str
    history_empty: str
    history_when: str
    history_event: str
    history_amount: str
    history_balance_after: str
    history_entries: str
    history_top_up: str
    manage_filter: str
    manage_scan_filter: str
    manage_filter_all: str
    manage_filter_empty: str
    manage_refresh: str
    manage_col_card: str
    manage_col_holder: str
    manage_col_balance: str
    manage_top_up: str
    manage_top_up_card: str
    manage_history: str
    manage_more: str
    manage_delete_card_confirm: str
    manage_card_deleted_msg: str
    manage_prev_page: str
    manage_next_page: str
    manage_page_range: str
    settings_connection: str
    settings_cards: str
    settings_display: str
    settings_test: str
    settings_test_ok: str
    settings_test_failed: str
    settings_api_address: str
    settings_api_port: str
    settings_api_token: str
    settings_default_amount: str
    settings_scan_timeout: str
    settings_language: str
    settings_native: str
    settings_native_hint: str
    settings_fullscreen: str
    settings_fullscreen_hint: str
    settings_restart_hint: str
    settings_unsaved: str
    settings_no_changes: str
    settings_discard: str
    settings_save: str
    settings_saved: str
    settings_invalid: str


def load_translations(lang: str = cfg.language) -> Translations:
    file_path = TRANSLATION_DIR / f"{lang}.yaml"
    if not file_path.exists():
        file_path = TRANSLATION_DIR / "en.yaml"
    with file_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return Translations(**data)


# Singleton instance for app-wide use
translations = load_translations()
