# (©)Codexbotz
# Developer: @rynzadyn2

from pyrogram import Client, filters
from pyrogram.types import LinkPreviewOptions, Message

from bot import Bot
from helper_func import (
    admin_only,
    build_batch_payload,
    encode,
    reply_to,
    resolve_db_message,
    verify_batch_range,
)
from ui_text import pe, share_link_markup

_ASK_FILTERS = filters.forwarded | (filters.text & ~filters.forwarded)


@Bot.on_message(filters.private & admin_only & filters.command("batch"))
async def batch(client: Client, message: Message):
    await message.reply_text(
        f"{pe(4)} <b>Mode /batch</b> {pe(5)}\n\n"
        f"{pe(6)} <b>Cara termudah:</b>\n"
        "1. Kirim foto/video ke bot\n"
        "2. Copy <b>Link post DB</b> dari balasan bot\n"
        "3. Paste link/ID post <b>PERTAMA</b> lalu <b>TERAKHIR</b>",
        reply_parameters=reply_to(message),
    )

    first_msg = None
    while True:
        try:
            first_message = await client.ask(
                text="<b>Step 1/2:</b> Link post DB / ID angka — post PERTAMA:",
                chat_id=message.from_user.id,
                filters=_ASK_FILTERS,
                timeout=120,
            )
        except BaseException:
            return
        first_msg, err = await resolve_db_message(client, first_message)
        if first_msg:
            break
        await first_message.reply_text(
            f"<b>Error:</b> {err}",
            reply_parameters=reply_to(first_message),
        )

    second_msg = None
    while True:
        try:
            second_message = await client.ask(
                text="<b>Step 2/2:</b> Link post DB / ID angka — post TERAKHIR:",
                chat_id=message.from_user.id,
                filters=_ASK_FILTERS,
                timeout=120,
            )
        except BaseException:
            return
        second_msg, err = await resolve_db_message(client, second_message)
        if second_msg:
            break
        await second_message.reply_text(
            f"<b>Error:</b> {err}",
            reply_parameters=reply_to(second_message),
        )

    f_msg_id, s_msg_id = first_msg.id, second_msg.id

    if abs(s_msg_id - f_msg_id) > 200:
        await second_message.reply_text(
            "<b>Error:</b> Maksimal 200 pesan per batch.",
            reply_parameters=reply_to(second_message),
        )
        return

    ok, media_count, err = await verify_batch_range(client, f_msg_id, s_msg_id)
    if not ok:
        await second_message.reply_text(
            f"<b>Error:</b> {err}",
            reply_parameters=reply_to(second_message),
        )
        return

    payload = build_batch_payload(f_msg_id, s_msg_id)
    base64_string = await encode(payload)
    link = f"https://t.me/{client.username}?start={base64_string}"
    await second_message.reply_text(
        f"{pe(7)} <b>Link batch siap</b> {pe(8)}\n"
        f"({media_count} media, ID {f_msg_id}-{s_msg_id})\n\n"
        f"<code>{link}</code>",
        reply_parameters=reply_to(second_message),
        reply_markup=share_link_markup(link),
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )


@Bot.on_message(filters.private & admin_only & filters.command("genlink"))
async def link_generator(client: Client, message: Message):
    await message.reply_text(
        f"{pe(9)} <b>Mode /genlink</b> {pe(10)}\nPaste link post DB atau angka ID.",
        reply_parameters=reply_to(message),
    )

    while True:
        try:
            channel_message = await client.ask(
                text="Kirim link post DB atau angka ID:",
                chat_id=message.from_user.id,
                filters=_ASK_FILTERS,
                timeout=120,
            )
        except BaseException:
            return
        msg, err = await resolve_db_message(client, channel_message)
        if msg:
            ch = abs(client.db_channel.id)
            base64_string = await encode(f"get-{msg.id * ch}")
            link = f"https://t.me/{client.username}?start={base64_string}"
            await channel_message.reply_text(
                f"{pe(11)} <b>Link berhasil dibuat</b> {pe(12)}\n\n<code>{link}</code>",
                reply_parameters=reply_to(channel_message),
                reply_markup=share_link_markup(link),
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
            return
        await channel_message.reply_text(
            f"<b>Error:</b> {err}",
            reply_parameters=reply_to(channel_message),
        )
