# (©)Codexbotz
# Developer: @rynzadyn2

import asyncio
import base64
import logging
import re

import config
from database.sql import add_delivered_messages, pop_delivered_messages
from pyrogram import filters
from ui_text import MSG_REVOKE, order_vip_markup
from pyrogram.enums import ChatMemberStatus, MessageOriginType, ParseMode
from pyrogram.errors import FloodWait, UserNotParticipant
from pyrogram.types import ReplyParameters

log = logging.getLogger(__name__)

_MEMBER_OK = (
    ChatMemberStatus.OWNER,
    ChatMemberStatus.ADMINISTRATOR,
    ChatMemberStatus.MEMBER,
)

_MEDIA_ATTRS = (
    "photo",
    "video",
    "document",
    "audio",
    "voice",
    "video_note",
    "animation",
    "sticker",
)


def reply_to(message) -> ReplyParameters | None:
    if message and getattr(message, "id", None):
        return ReplyParameters(message_id=message.id)
    return None


def is_admin_user(user) -> bool:
    if not user:
        return False
    if user.id in config.ADMINS:
        return True
    owner = (config.OWNER or "").lstrip("@").lower()
    if owner and user.username and user.username.lower() == owner:
        return True
    return False


async def admin_filter(_, __, message):
    return is_admin_user(message.from_user)


admin_only = filters.create(admin_filter)


def fsub_channel_enabled(client) -> bool:
    return bool(config.FORCE_SUB_CHANNEL)


def fsub_group_enabled(client) -> bool:
    return bool(config.FORCE_SUB_GROUP)


def fsub_required(client) -> bool:
    return bool(config.FORCE_SUB_CHANNEL or config.FORCE_SUB_GROUP)


async def _check_membership(client, chat_id: int, user_id: int) -> bool:
    try:
        member = await client.get_chat_member(chat_id=chat_id, user_id=user_id)
    except UserNotParticipant:
        return False
    except Exception as exc:
        log.warning(
            "get_chat_member gagal | chat=%s user=%s: %s", chat_id, user_id, exc
        )
        return False
    return member.status in _MEMBER_OK


async def check_user_subscribed(client, user_id: int) -> bool:
    if user_id in config.ADMINS:
        return True
    if not fsub_required(client):
        return True
    if config.FORCE_SUB_GROUP:
        if not await _check_membership(client, config.FORCE_SUB_GROUP, user_id):
            return False
    if config.FORCE_SUB_CHANNEL:
        if not await _check_membership(client, config.FORCE_SUB_CHANNEL, user_id):
            return False
    return True


async def is_user_subscribed(filter, client, update):
    return await check_user_subscribed(client, update.from_user.id)


async def not_user_subscribed(filter, client, update):
    if not fsub_required(client):
        return False
    return not await check_user_subscribed(client, update.from_user.id)


fsub_ok = filters.create(is_user_subscribed)
fsub_needed = filters.create(not_user_subscribed)


def _channel_match(chat_id: int, db_channel_id: int) -> bool:
    if chat_id is None:
        return False
    a, b, c = int(chat_id), int(db_channel_id), int(config.CHANNEL_ID)
    return a == b or a == c


def _forwarded_db_message_id(message, db_channel_id: int):
    origin = message.forward_origin
    if not origin:
        return None

    if origin.type == MessageOriginType.CHANNEL:
        chat = getattr(origin, "chat", None)
        msg_id = getattr(origin, "message_id", None)
        if chat and msg_id and _channel_match(chat.id, db_channel_id):
            return msg_id

    if origin.type == MessageOriginType.CHAT:
        sender_chat = getattr(origin, "sender_chat", None)
        msg_id = getattr(origin, "message_id", None)
        if sender_chat and msg_id and _channel_match(sender_chat.id, db_channel_id):
            return msg_id

    return None


async def encode(string: str) -> str:
    return base64.urlsafe_b64encode(string.encode("ascii")).decode().strip("=")


async def decode(base64_string: str) -> str:
    s = base64_string.strip().replace(" ", "+")
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s.encode("ascii")).decode("ascii")


def _msg_range(start: int, end: int):
    if start <= end:
        return list(range(start, end + 1))
    ids = []
    i = start
    while True:
        ids.append(i)
        i -= 1
        if i < end:
            break
    return ids


def parse_share_payload(string: str, db_channel_id: int):
    # Batch baru: getb.12.45
    if string.startswith("getb."):
        parts = string.split(".")
        if len(parts) == 3:
            try:
                return _msg_range(int(parts[1]), int(parts[2]))
            except ValueError:
                return None

    # Batch: getb-12-45
    if string.startswith("getb-"):
        parts = string.split("-")
        if len(parts) == 3:
            try:
                return _msg_range(int(parts[1]), int(parts[2]))
            except ValueError:
                return None

    parts = string.split("-")
    ch = abs(db_channel_id)

    if len(parts) == 3 and parts[0] == "get":
        try:
            return _msg_range(int(parts[1]) // ch, int(parts[2]) // ch)
        except (ValueError, ZeroDivisionError):
            return None

    if len(parts) == 2 and parts[0] == "get":
        try:
            return [int(parts[1]) // ch]
        except (ValueError, ZeroDivisionError):
            return None

    return None


def build_batch_payload(start_id: int, end_id: int) -> str:
    return f"getb.{start_id}.{end_id}"


def _is_media(msg) -> bool:
    if getattr(msg, "media", None) is not None:
        return True
    return any(getattr(msg, name, None) for name in _MEDIA_ATTRS)


def _deliverable(msg) -> bool:
    """Pesan yang dikirim ke user: media (termasuk yang ada caption/teks) atau teks."""
    if not msg or getattr(msg, "empty", False) or getattr(msg, "service", None):
        return False
    if _is_media(msg):
        return True
    return bool((msg.text or "").strip())


def _normalize_sent(result):
    if not result:
        return []
    if isinstance(result, list):
        return [m for m in result if m and getattr(m, "id", None)]
    if getattr(result, "id", None):
        return [result]
    return []


async def _attach_order_vip(client, sent) -> None:
    """Pastikan tombol Order VIP ada (media, teks, atau media+caption)."""
    markup = order_vip_markup()
    if not markup:
        return
    for msg in _normalize_sent(sent):
        try:
            await msg.edit_reply_markup(markup)
        except FloodWait as e:
            await asyncio.sleep(e.x)
            try:
                await msg.edit_reply_markup(markup)
            except Exception:
                pass
        except Exception:
            pass


def _normalize_messages(raw) -> list:
    if raw is None:
        return []
    items = raw if isinstance(raw, list) else [raw]
    return [m for m in items if m and not getattr(m, "empty", False)]


_LINK_C_RE = re.compile(
    r"https?://(?:www\.)?(?:t\.me|telegram\.me)/c/(\d+)/(\d+)",
    re.IGNORECASE,
)
_LINK_ANY_RE = re.compile(
    r"https?://(?:www\.)?(?:t\.me|telegram\.me)/(?:c/)?([\w]+)/(\d+)",
    re.IGNORECASE,
)


def _channel_id_from_link_part(part: str) -> int | None:
    if not part or not part.isdigit():
        return None
    if part.startswith("100"):
        return int(f"-{part}")
    return int(f"-100{part}")


def _db_channel_link_part(db_channel_id: int) -> str:
    s = str(abs(int(db_channel_id)))
    return s[3:] if s.startswith("100") else s


def db_post_link(db_channel_id: int, message_id: int) -> str:
    return f"https://t.me/c/{_db_channel_link_part(db_channel_id)}/{message_id}"


def _parse_post_reference(text: str) -> tuple[int | None, int | None]:
    """Ambil (message_id, channel_id dari link) dari teks atau angka saja."""
    raw = (text or "").strip()
    if not raw:
        return None, None
    if raw.isdigit():
        return int(raw), None

    m = _LINK_C_RE.search(raw) or _LINK_ANY_RE.search(raw)
    if not m:
        return None, None

    ch_part, msg_id = m.group(1), int(m.group(2))
    link_ch = _channel_id_from_link_part(ch_part) if ch_part.isdigit() else None
    return msg_id, link_ch


def _deleted_post_error(msg_id: int, db_channel_id: int) -> str:
    return (
        f"Post ID <code>{msg_id}</code> sudah <b>dihapus</b> dari channel Database.\n\n"
        "Jangan pakai link lama. Lakukan ini:\n"
        "1. Kirim foto/video baru ke bot\n"
        "2. Copy link dari balasan bot (ada <b>Link post DB</b>)\n"
        "3. Paste ke <code>/batch</code>\n\n"
        f"Atau kirim angka ID saja, contoh: <code>{msg_id}</code> tidak akan "
        f"berfungsi jika post sudah hilang."
    )


def _wrong_channel_error(link_ch: int, db_channel_id: int) -> str:
    return (
        f"Link dari channel lain (<code>{link_ch}</code>), bukan Database "
        f"(<code>{db_channel_id}</code>).\n"
        "Copy link hanya dari channel Database tempat bot menyimpan file."
    )


async def _fetch_db_post(client, msg_id: int):
    msg = await fetch_one_message(client, msg_id)
    if msg:
        return msg
    return None


async def resolve_db_message(client, message):
    """
    Validasi pesan/link dari channel database via API Telegram.
    Returns (message, error_text).
    """
    db_id = client.db_channel.id

    fwd_id = _forwarded_db_message_id(message, db_id)
    if fwd_id:
        msg = await _fetch_db_post(client, fwd_id)
        if msg:
            return msg, None
        return None, _deleted_post_error(fwd_id, db_id)

    if message.forward_origin:
        return None, "Forward bukan dari channel database."

    if not message.text:
        return None, (
            "Kirim <b>link post</b>, <b>angka ID</b>, atau <b>forward</b> "
            "pesan dari channel Database."
        )

    text = message.text.strip()
    msg_id, link_ch = _parse_post_reference(text)

    if msg_id is None:
        if "t.me/" in text.lower() or "telegram.me/" in text.lower():
            return None, (
                "Format link tidak dikenali.\n"
                f"Contoh: <code>{db_post_link(db_id, 123)}</code>"
            )
        return None, (
            "Kirim link post Database atau angka ID pesan.\n"
            f"Contoh link: <code>{db_post_link(db_id, 123)}</code>\n"
            "Contoh ID: <code>564</code>"
        )

    if link_ch is not None and not _channel_match(link_ch, db_id):
        return None, _wrong_channel_error(link_ch, db_id)

    msg = await _fetch_db_post(client, msg_id)
    if msg:
        return msg, None

    if link_ch is not None or "t.me/" in text.lower():
        try:
            api_msg = await client.get_messages(message_ids=text)
            if api_msg and getattr(api_msg, "empty", False):
                return None, _deleted_post_error(msg_id, db_id)
        except Exception:
            pass
        return None, _deleted_post_error(msg_id, db_id)

    return None, _deleted_post_error(msg_id, db_id)


async def get_message_id(client, message):
    msg, _ = await resolve_db_message(client, message)
    return msg.id if msg else 0


async def _get_messages_by_ids(client, message_ids: list) -> list:
    """Ambil pesan dari channel DB via channels.GetMessages (bot boleh pakai ini)."""
    if not message_ids:
        return []

    chat_id = client.db_channel.id
    unique_ids = list(dict.fromkeys(message_ids))
    found = []

    for i in range(0, len(unique_ids), 200):
        chunk = unique_ids[i : i + 200]
        try:
            raw = await client.get_messages(chat_id, chunk)
            found.extend(_normalize_messages(raw))
        except FloodWait as e:
            await asyncio.sleep(e.x)
            raw = await client.get_messages(chat_id, chunk)
            found.extend(_normalize_messages(raw))
        except Exception as exc:
            log.warning("get_messages chunk gagal: %s", exc)
            for mid in chunk:
                try:
                    one = await client.get_messages(chat_id, mid)
                    found.extend(_normalize_messages(one))
                except Exception:
                    pass

    return sorted({m.id: m for m in found}.values(), key=lambda m: m.id)


async def fetch_messages_in_range(client, start_id: int, end_id: int) -> list:
    low, high = min(start_id, end_id), max(start_id, end_id)
    if high - low > 200:
        return []
    return await _get_messages_by_ids(client, list(range(low, high + 1)))


async def fetch_one_message(client, msg_id: int):
    msgs = await _get_messages_by_ids(client, [msg_id])
    return msgs[0] if msgs else None


def _message_caption(msg):
    if not msg.caption:
        return ""
    return getattr(msg.caption, "html", None) or str(msg.caption)


def _message_ids_from_result(result) -> list:
    if not result:
        return []
    if isinstance(result, list):
        return [m.id for m in result if m and getattr(m, "id", None)]
    if getattr(result, "id", None):
        return [result.id]
    return []


def _should_track_delivered(user_id: int, client) -> bool:
    if not config.REVOKE_MEDIA_ON_LEAVE:
        return False
    if user_id in config.ADMINS:
        return False
    return fsub_required(client)


async def _copy_one(client, chat_id: int, msg):
    if bool(config.CUSTOM_CAPTION) and getattr(msg, "document", None):
        caption = config.CUSTOM_CAPTION.format(
            previouscaption=_message_caption(msg),
            filename=msg.document.file_name,
        )
    else:
        caption = _message_caption(msg) or None

    if chat_id in config.ADMINS:
        reply_markup = msg.reply_markup if config.DISABLE_CHANNEL_BUTTON else None
    else:
        reply_markup = order_vip_markup()

    copy_kw = dict(
        chat_id=chat_id,
        parse_mode=ParseMode.HTML,
        protect_content=config.PROTECT_CONTENT,
        reply_markup=reply_markup,
    )
    if caption is not None:
        copy_kw["caption"] = caption

    try:
        sent = await msg.copy(**copy_kw)
    except FloodWait as e:
        await asyncio.sleep(e.x)
        try:
            sent = await msg.copy(**copy_kw)
        except Exception:
            return None
    except Exception as exc:
        log.warning("copy gagal msg_id=%s: %s", msg.id, exc)
        return None

    if sent and chat_id not in config.ADMINS:
        await _attach_order_vip(client, sent)
    return sent


async def revoke_delivered_media(client, user_id: int) -> int:
    """Hapus media yang pernah dikirim bot ke user (chat pribadi)."""
    message_ids = await pop_delivered_messages(user_id)
    if not message_ids:
        return 0

    deleted = 0
    for i in range(0, len(message_ids), 100):
        chunk = message_ids[i : i + 100]
        try:
            await client.delete_messages(user_id, chunk)
            deleted += len(chunk)
        except FloodWait as e:
            await asyncio.sleep(e.x)
            try:
                await client.delete_messages(user_id, chunk)
                deleted += len(chunk)
            except Exception as exc:
                log.warning("revoke delete gagal user=%s: %s", user_id, exc)
        except Exception as exc:
            log.warning("revoke delete gagal user=%s: %s", user_id, exc)

    if deleted:
        log.info("Media dicabut | user=%s | pesan=%s", user_id, deleted)
        try:
            await client.send_message(
                user_id,
                MSG_REVOKE,
                reply_markup=order_vip_markup(),
            )
        except Exception:
            pass
    return deleted


async def deliver_share_payload(client, chat_id: int, base64_string: str) -> int:
    try:
        string = await decode(base64_string)
    except Exception as exc:
        log.warning("decode payload gagal: %s", exc)
        return 0

    ids = parse_share_payload(string, client.db_channel.id)
    if not ids:
        log.warning("parse payload gagal: %s", string)
        return 0

    log.info("Kirim file | payload=%s | rentang=%s", string, len(ids))
    track = _should_track_delivered(chat_id, client)
    delivered_ids = []

    # Satu file
    if len(ids) == 1:
        msg = await fetch_one_message(client, ids[0])
        if msg:
            sent = await _copy_one(client, chat_id, msg)
            norm = _normalize_sent(sent)
            if norm:
                delivered_ids = [s.id for s in norm]
                if track:
                    await add_delivered_messages(chat_id, delivered_ids)
                return len(norm)
        log.warning("Pesan tidak ditemukan id=%s", ids[0])
        return 0

    # Batch: kirim media + teks (copy + tombol Order VIP di setiap pesan)
    low, high = min(ids), max(ids)
    messages = await fetch_messages_in_range(client, low, high)
    to_send = sorted([m for m in messages if _deliverable(m)], key=lambda m: m.id)

    log.info(
        "Batch fetch | id %s-%s | pesan=%s | kirim=%s",
        low,
        high,
        len(messages),
        len(to_send),
    )

    if not to_send:
        return 0

    delivered_ids = []
    for msg in to_send:
        sent = await _copy_one(client, chat_id, msg)
        for s in _normalize_sent(sent):
            delivered_ids.append(s.id)
        await asyncio.sleep(0.35)

    if track and delivered_ids:
        await add_delivered_messages(chat_id, delivered_ids)

    sent_count = len(delivered_ids)
    log.info("Batch selesai | terkirim=%s", sent_count)
    return sent_count


async def verify_batch_range(client, start_id: int, end_id: int) -> tuple[bool, int, str]:
    if abs(end_id - start_id) > 200:
        return False, 0, "Maksimal 200 pesan per batch."

    start_msg = await fetch_one_message(client, start_id)
    if not start_msg:
        return False, 0, (
            f"Post pertama (ID <code>{start_id}</code>) tidak ada / sudah dihapus."
        )

    end_msg = await fetch_one_message(client, end_id)
    if not end_msg:
        return False, 0, (
            f"Post terakhir (ID <code>{end_id}</code>) tidak ada / sudah dihapus."
        )

    messages = await fetch_messages_in_range(client, start_id, end_id)
    media = [m for m in messages if _is_media(m)]
    if not media:
        return False, 0, (
            f"Tidak ada foto/video antara ID <code>{start_id}</code> "
            f"sampai <code>{end_id}</code>.\n"
            "Pastikan kedua link menunjuk ke post yang masih ada di channel Database."
        )
    return True, len(media), ""
