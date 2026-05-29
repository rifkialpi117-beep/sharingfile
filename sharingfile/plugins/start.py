# Developer: @rynzadyn2

import asyncio
import logging
from datetime import datetime
from time import time

from bot import Bot
from config import ADMINS, FORCE_SUB_CHANNEL, FORCE_SUB_GROUP, PROTECT_CONTENT
from fsub_links import save_links
from database.sql import add_user, delete_user, full_userbase, has_delivered_messages, query_msg
from pyrogram import enums, filters
from pyrogram.errors import FloodWait, InputUserDeactivated, UserIsBlocked
from pyrogram.types import CallbackQuery, InlineKeyboardMarkup, LinkPreviewOptions, Message

from helper_func import (
    admin_only,
    check_user_subscribed,
    deliver_share_payload,
    reply_to,
    revoke_delivered_media,
)
from ui_text import (
    MSG_BATCH_OK,
    MSG_FILE_FAIL,
    MSG_WAIT,
    get_force_message,
    get_start_message,
    order_vip_markup,
)

from .button import fsub_button, start_button

log = logging.getLogger(__name__)
_CMD = filters.command("start")

START_TIME = datetime.utcnow()
START_TIME_ISO = START_TIME.replace(microsecond=0).isoformat()
TIME_DURATION_UNITS = (
    ("week", 60 * 60 * 24 * 7),
    ("day", 60**2 * 24),
    ("hour", 60**2),
    ("min", 60),
    ("sec", 1),
)


async def _human_time_duration(seconds):
    if seconds == 0:
        return "inf"
    parts = []
    for unit, div in TIME_DURATION_UNITS:
        amount, seconds = divmod(int(seconds), div)
        if amount > 0:
            parts.append(f'{amount} {unit}{"" if amount == 1 else "s"}')
    return ", ".join(parts)


def _extract_payload(message: Message) -> str | None:
    if len(message.command) > 1:
        return "".join(message.command[1:])
    return None


async def _register_user(message: Message):
    try:
        await add_user(
            message.from_user.id,
            f"@{message.from_user.username}"
            if message.from_user.username
            else None,
        )
    except BaseException:
        pass


async def _reply_html(message: Message, text: str, reply_markup=None):
    return await message.reply_text(
        text=text,
        parse_mode=enums.ParseMode.HTML,
        reply_markup=reply_markup,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
        reply_parameters=reply_to(message),
    )


@Bot.on_message(_CMD & filters.private)
async def start_handler(client: Bot, message: Message):
    """Satu handler /start — hindari bentrok filter fsub_ok / fsub_needed."""
    await _register_user(message)
    user = message.from_user
    payload = _extract_payload(message)
    subscribed = await check_user_subscribed(client, user.id)

    log.info(
        "START handler | user=%s | subscribed=%s | has_link=%s",
        user.id,
        subscribed,
        bool(payload),
    )

    # /start BIASA (belum buka link media) — SELALU teks sambutan ini
    if not payload:
        await client.ensure_fsub_links()
        await _reply_html(
            message,
            get_start_message(user),
            InlineKeyboardMarkup(start_button(client)),
        )
        return

    # --- Di bawah ini: user sudah buka LINK media (ada payload) ---

    # Link media + sudah join channel/grup
    if subscribed:
        uid = user.id
        if await has_delivered_messages(uid) and not await check_user_subscribed(
            client, uid
        ):
            await revoke_delivered_media(client, uid)

        wait = await message.reply_text(
            MSG_WAIT,
            parse_mode=enums.ParseMode.HTML,
            reply_parameters=reply_to(message),
        )
        count = await deliver_share_payload(client, uid, payload)
        await wait.delete()
        vip_mk = order_vip_markup()
        if count == 0:
            await _reply_html(message, MSG_FILE_FAIL, vip_mk)
        elif count > 1:
            await _reply_html(
                message, MSG_BATCH_OK.format(count=count), vip_mk
            )
        return

    # Link media + belum join channel/grup
    await client.ensure_fsub_links()
    buttons = fsub_button(client, message)

    await _reply_html(
        message,
        get_force_message(user),
        InlineKeyboardMarkup(buttons),
    )


@Bot.on_callback_query(filters.regex(r"^open_fsub:(ch|gr)$"))
async def open_fsub_callback(client: Bot, query: CallbackQuery):
    target = query.data.split(":")[1]
    link = await client.resolve_fsub_link(target)
    if link:
        await query.answer(url=link)
        return
    label = "channel" if target == "ch" else "grup"
    chat_id = FORCE_SUB_CHANNEL if target == "ch" else FORCE_SUB_GROUP
    await query.answer(
        f"Link invite {label} belum ada (chat {chat_id}).\n\n"
        "Di Telegram: admin @gayindonesiaaabot → centang "
        "«Undang pengguna via tautan».\n\n"
        "Atau kirim ke bot (admin):\n"
        f"/setfsub {target} https://t.me/+xxxxx",
        show_alert=True,
    )


@Bot.on_message(filters.command("setfsub") & admin_only & filters.private)
async def setfsub_command(client: Bot, message: Message):
    """Admin: /setfsub ch https://t.me/+xxx  |  /setfsub gr https://t.me/+yyy"""
    parts = message.text.split(maxsplit=2)
    if len(parts) < 3:
        await _reply_html(
            message,
            "<b>Pakai:</b>\n"
            "<code>/setfsub ch https://t.me/+link_channel</code>\n"
            "<code>/setfsub gr https://t.me/+link_grup</code>",
        )
        return
    which, url = parts[1].lower(), parts[2].strip()
    if which not in ("ch", "gr", "channel", "grup", "group"):
        await _reply_html(message, "Target: <code>ch</code> atau <code>gr</code>")
        return
    if not url.startswith("https://t.me/"):
        await _reply_html(message, "Link harus <code>https://t.me/+...</code>")
        return
    if which in ("ch", "channel"):
        client.invitelink = url
        save_links(channel=url)
        await _reply_html(message, f"Link channel disimpan.\n{url}")
    else:
        client.invitelink2 = url
        save_links(group=url)
        await _reply_html(message, f"Link grup disimpan.\n{url}")


@Bot.on_callback_query(filters.regex(r"^joined:"))
async def sudah_join_callback(client: Bot, query: CallbackQuery):
    payload = query.data.split(":", 1)[1]
    user_id = query.from_user.id

    if not await check_user_subscribed(client, user_id):
        await query.answer(
            "Join channel & grup dulu, lalu tekan sᴜᴅᴀʜ ᴊᴏɪɴ.",
            show_alert=True,
        )
        return

    await query.answer("Mengirim file...")
    count = await deliver_share_payload(client, user_id, payload)
    if count > 0:
        try:
            await query.message.delete()
        except BaseException:
            pass
    else:
        await query.answer(
            "Gagal mengirim file. Pastikan sudah join channel & grup.",
            show_alert=True,
        )


@Bot.on_message(filters.command(["users", "stats"]) & admin_only)
async def get_users(client: Bot, message: Message):
    msg = await client.send_message(
        chat_id=message.chat.id, text="<code>Processing ...</code>"
    )
    users = await full_userbase()
    await msg.edit(f"{len(users)} <b>Pengguna menggunakan bot ini</b>")


@Bot.on_message(filters.command("broadcast") & admin_only)
async def send_text(client: Bot, message: Message):
    if message.reply_to_message:
        query = await query_msg()
        broadcast_msg = message.reply_to_message
        total = 0
        successful = 0
        blocked = 0
        deleted = 0
        unsuccessful = 0

        pls_wait = await message.reply(
            "<code>Broadcasting Message Tunggu Sebentar...</code>"
        )
        for row in query:
            chat_id = int(row[0])
            if chat_id not in ADMINS:
                try:
                    await broadcast_msg.copy(chat_id, protect_content=PROTECT_CONTENT)
                    successful += 1
                except FloodWait as e:
                    await asyncio.sleep(e.x)
                    await broadcast_msg.copy(chat_id, protect_content=PROTECT_CONTENT)
                    successful += 1
                except UserIsBlocked:
                    await delete_user(chat_id)
                    blocked += 1
                except InputUserDeactivated:
                    await delete_user(chat_id)
                    deleted += 1
                except BaseException:
                    unsuccessful += 1
                total += 1
        status = f"""<b><u>Berhasil Broadcast</u>
Jumlah Pengguna: <code>{total}</code>
Berhasil: <code>{successful}</code>
Gagal: <code>{unsuccessful}</code>
Pengguna diblokir: <code>{blocked}</code>
Akun Terhapus: <code>{deleted}</code></b>"""
        return await pls_wait.edit(status)
    else:
        msg = await message.reply(
            "<code>Gunakan Perintah ini Harus Sambil Reply ke pesan telegram yang ingin di Broadcast.</code>"
        )
        await asyncio.sleep(8)
        await msg.delete()


@Bot.on_message(filters.command("ping"))
async def ping_pong(client, m: Message):
    start = time()
    current_time = datetime.utcnow()
    uptime_sec = (current_time - START_TIME).total_seconds()
    uptime = await _human_time_duration(int(uptime_sec))
    m_reply = await m.reply_text("Pinging...")
    delta_ping = time() - start
    await m_reply.edit_text(
        "<b>PONG!!</b>\n"
        f"<b>Pinger:</b> <code>{delta_ping * 1000:.3f}ms</code>\n"
        f"<b>Uptime:</b> <code>{uptime}</code>\n"
    )


@Bot.on_message(filters.command("uptime"))
async def get_uptime(client, m: Message):
    current_time = datetime.utcnow()
    uptime_sec = (current_time - START_TIME).total_seconds()
    uptime = await _human_time_duration(int(uptime_sec))
    await m.reply_text(
        "🤖 <b>Bot Status:</b>\n"
        f"• <b>Uptime:</b> <code>{uptime}</code>\n"
        f"• <b>Start Time:</b> <code>{START_TIME_ISO}</code>"
    )
