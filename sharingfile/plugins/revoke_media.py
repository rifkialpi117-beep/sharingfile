# Cabut media di chat user jika keluar channel/grup force-sub

import asyncio
import logging

from bot import Bot
from config import ADMINS, FORCE_SUB_CHANNEL, FORCE_SUB_GROUP, REVOKE_MEDIA_ON_LEAVE
from database.sql import all_delivered_user_ids, has_delivered_messages
from helper_func import check_user_subscribed, revoke_delivered_media
from pyrogram import filters
from pyrogram.enums import ChatMemberStatus
from pyrogram.types import ChatMemberUpdated

log = logging.getLogger(__name__)

_MEMBER_OK = (
    ChatMemberStatus.OWNER,
    ChatMemberStatus.ADMINISTRATOR,
    ChatMemberStatus.MEMBER,
)

_LEFT_STATUSES = frozenset(
    {
        ChatMemberStatus.LEFT,
        ChatMemberStatus.BANNED,
    }
)

_FSUB_CHATS = [c for c in (FORCE_SUB_CHANNEL, FORCE_SUB_GROUP) if c]
_REVOKE_INTERVAL = 60


def _was_member(status) -> bool:
    return status in _MEMBER_OK


def _membership_dropped(update: ChatMemberUpdated) -> bool:
    old = update.old_chat_member
    new = update.new_chat_member
    user = (new.user if new else None) or (old.user if old else None)
    if not user or user.is_bot:
        return False

    if new and new.status in _LEFT_STATUSES:
        return True

    old_ok = old and _was_member(old.status)
    new_ok = new and _was_member(new.status)
    return old_ok and not new_ok


async def _try_revoke_user(client: Bot, user_id: int, source: str) -> int:
    if user_id in ADMINS:
        return 0
    if not await has_delivered_messages(user_id):
        return 0
    if await check_user_subscribed(client, user_id):
        return 0
    removed = await revoke_delivered_media(client, user_id)
    if removed:
        log.info("Revoke %s | user=%s | pesan=%s", source, user_id, removed)
    return removed


async def _revoke_poll_loop(client: Bot):
    """Cek berkala user yang masih punya media tersimpan — cadangan jika event Telegram tidak masuk."""
    while True:
        await asyncio.sleep(_REVOKE_INTERVAL)
        try:
            for user_id in await all_delivered_user_ids():
                await _try_revoke_user(client, user_id, "poll")
        except Exception as exc:
            log.warning("revoke poll error: %s", exc)


if _FSUB_CHATS and REVOKE_MEDIA_ON_LEAVE:

    @Bot.on_chat_member_updated(filters.chat(_FSUB_CHATS))
    async def on_fsub_member_left(client: Bot, update: ChatMemberUpdated):
        if not _membership_dropped(update):
            return
        user_id = update.new_chat_member.user.id
        await _try_revoke_user(client, user_id, f"event:{update.chat.id}")

    @Bot.on_start()
    async def _start_revoke_poll(client: Bot):
        asyncio.create_task(_revoke_poll_loop(client))
        log.info(
            "Revoke media aktif | poll=%ss | chats=%s",
            _REVOKE_INTERVAL,
            _FSUB_CHATS,
        )
