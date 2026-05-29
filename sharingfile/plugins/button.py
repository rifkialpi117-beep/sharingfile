# Developer: @rynzadyn2

import config
from helper_func import fsub_channel_enabled, fsub_group_enabled
from pyrogram.types import InlineKeyboardButton
from ui_text import (
    BTN_JOIN_CHANNEL,
    BTN_JOIN_GROUP,
    BTN_JOIN_VIP,
    BTN_SUDAH_JOIN,
    order_vip_button,
    owner_contact_url,
)


def _payload_from_message(message) -> str | None:
    if len(message.command) > 1:
        return message.command[1]
    return None


def _sudah_join_button(client, payload: str):
    if not payload:
        return None
    cb_data = f"joined:{payload}"
    if len(cb_data) <= 64:
        return InlineKeyboardButton(text=BTN_SUDAH_JOIN, callback_data=cb_data)
    return InlineKeyboardButton(
        text=BTN_SUDAH_JOIN,
        url=f"https://t.me/{client.username}?start={payload}",
    )


def _append_order_vip(rows: list) -> list:
    vip = order_vip_button()
    if vip:
        rows.append([vip])
    return rows


def _channel_button(client) -> InlineKeyboardButton | None:
    if not config.FORCE_SUB_CHANNEL:
        return None
    if getattr(client, "invitelink", None):
        return InlineKeyboardButton(text=BTN_JOIN_CHANNEL, url=client.invitelink)
    return InlineKeyboardButton(text=BTN_JOIN_CHANNEL, callback_data="open_fsub:ch")


def _group_button(client) -> InlineKeyboardButton | None:
    if not config.FORCE_SUB_GROUP:
        return None
    if getattr(client, "invitelink2", None):
        return InlineKeyboardButton(text=BTN_JOIN_GROUP, url=client.invitelink2)
    return InlineKeyboardButton(text=BTN_JOIN_GROUP, callback_data="open_fsub:gr")


def start_button(client):
    rows = []
    vip_url = owner_contact_url()
    if vip_url:
        rows.append([InlineKeyboardButton(text=BTN_JOIN_VIP, url=vip_url)])

    join_row = []
    ch = _channel_button(client)
    gr = _group_button(client)
    if ch:
        join_row.append(ch)
    if gr:
        join_row.append(gr)
    if join_row:
        rows.append(join_row)

    return rows


def fsub_button(client, message):
    payload = _payload_from_message(message)
    rows = []
    join_row = []
    ch = _channel_button(client)
    gr = _group_button(client)
    if ch:
        join_row.append(ch)
    if gr:
        join_row.append(gr)
    if join_row:
        rows.append(join_row)

    rows = _append_order_vip(rows)

    joined = _sudah_join_button(client, payload)
    if joined:
        rows.append([joined])
    return rows if rows else None
