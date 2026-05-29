# Developer: @rynzadyn2
"""Simpan link invite channel/grup (config.env atau data/fsub_links.json)."""

import json
import os

_BASE = os.path.dirname(os.path.abspath(__file__))
_PATH = os.path.join(_BASE, "data", "fsub_links.json")


def _ensure_dir() -> None:
    os.makedirs(os.path.dirname(_PATH), exist_ok=True)


def load_saved() -> dict:
    try:
        with open(_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_links(*, channel: str | None = None, group: str | None = None) -> dict:
    data = load_saved()
    if channel:
        data["channel"] = channel.strip()
    if group:
        data["group"] = group.strip()
    _ensure_dir()
    with open(_PATH, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    return data


def channel_link() -> str:
    from config import FORCE_SUB_CHANNEL_LINK

    return (FORCE_SUB_CHANNEL_LINK or load_saved().get("channel") or "").strip()


def group_link() -> str:
    from config import FORCE_SUB_GROUP_LINK

    return (FORCE_SUB_GROUP_LINK or load_saved().get("group") or "").strip()
