# (©)Codexbotz
# Developer: @rynzadyn2

import asyncio

from pyrogram import Client, filters
from pyrogram.errors import FloodWait
from pyrogram.types import LinkPreviewOptions, Message

from bot import Bot
from config import CHANNEL_ID, DISABLE_CHANNEL_BUTTON, LOGGER
from helper_func import admin_only, db_post_link, encode, reply_to
from ui_text import MSG_ADMIN_LINK_OK, MSG_ADMIN_WAIT, pe, share_link_markup

# Semua media (foto, video, file, dll.) dari admin -> buat link
_ADMIN_MEDIA = filters.media


@Bot.on_message(filters.private & admin_only & _ADMIN_MEDIA)
async def channel_post_media(client: Bot, message: Message):
    await _create_share_link(client, message)


@Bot.on_message(
    filters.private
    & admin_only
    & filters.text
    & ~filters.command(
        [
            "start",
            "users",
            "broadcast",
            "ping",
            "uptime",
            "batch",
            "logs",
            "genlink",
            "delvar",
            "getvar",
            "setvar",
            "speedtest",
            "update",
            "stats",
            "vars",
            "id",
            "help",
        ]
    )
)
async def channel_post_text(client: Bot, message: Message):
    await _create_share_link(client, message)


async def _create_share_link(client: Bot, message: Message):
    LOGGER(__name__).info(
        "Buat link | admin=%s | media=%s",
        message.from_user.id,
        message.media or "text",
    )
    reply_text = await message.reply_text(
        MSG_ADMIN_WAIT,
        reply_parameters=reply_to(message),
    )
    try:
        post_message = await message.copy(
            chat_id=client.db_channel.id, disable_notification=True
        )
    except FloodWait as e:
        await asyncio.sleep(e.x)
        post_message = await message.copy(
            chat_id=client.db_channel.id, disable_notification=True
        )
    except Exception as e:
        LOGGER(__name__).warning(e)
        await reply_text.edit_text(
            f"{pe(13)} <b>Gagal menyimpan ke channel database.</b>\n"
            f"{pe(14)} Pastikan bot admin di channel database."
        )
        return

    converted_id = post_message.id * abs(client.db_channel.id)
    base64_string = await encode(f"get-{converted_id}")
    link = f"https://t.me/{client.username}?start={base64_string}"
    post_link = db_post_link(client.db_channel.id, post_message.id)
    reply_markup = share_link_markup(link)

    await reply_text.edit(
        MSG_ADMIN_LINK_OK.format(
            link=link, post_link=post_link, post_id=post_message.id
        ),
        reply_markup=reply_markup,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )

    if not DISABLE_CHANNEL_BUTTON:
        try:
            await post_message.edit_reply_markup(reply_markup)
        except FloodWait as e:
            await asyncio.sleep(e.x)
            await post_message.edit_reply_markup(reply_markup)
        except Exception:
            pass


@Bot.on_message(filters.channel & filters.incoming & filters.chat(CHANNEL_ID))
async def new_post(client: Client, message: Message):
    if DISABLE_CHANNEL_BUTTON:
        return

    converted_id = message.id * abs(client.db_channel.id)
    base64_string = await encode(f"get-{converted_id}")
    link = f"https://t.me/{client.username}?start={base64_string}"
    reply_markup = share_link_markup(link)
    try:
        await message.edit_reply_markup(reply_markup)
    except FloodWait as e:
        await asyncio.sleep(e.x)
        await message.edit_reply_markup(reply_markup)
    except Exception:
        pass
