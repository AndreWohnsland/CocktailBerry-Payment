"""How a card's NFC ID is shown everywhere in the GUI."""


def format_card_id(nfc_id: str) -> str:
    """Group the hex UID in fours ("9A853015" -> "9A85 3015") so staff can compare it at a glance."""
    return " ".join(nfc_id[i : i + 4] for i in range(0, len(nfc_id), 4))
