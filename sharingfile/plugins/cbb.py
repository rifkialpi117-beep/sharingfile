# (©)Codexbotz
# Developer: @rynzadyn2

from bot import Bot
from Data import Data
from helper_func import admin_only, is_admin_user
from pyrogram import filters
from pyrogram.errors import MessageNotModified
from pyrogram.types import CallbackQuery, Message
from pyrogram.enums import ParseMode
from ui_text import close_markup


@Bot.on_message(filters.private & filters.incoming & filters.command("help") & admin_only)
async def _help(client: Bot, msg: Message):
    await client.send_message(
        msg.chat.id,
        Data.HELP,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=close_markup(),
    )


@Bot.on_callback_query(filters.regex(r"^(help|close)$"))
async def cb_handler(client: Bot, query: CallbackQuery):
    data = query.data
    if data == "help":
        if not is_admin_user(query.from_user):
            await query.answer("Perintah ini khusus admin.", show_alert=True)
            return
        try:
            await query.message.edit_text(
                text=Data.HELP,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
                reply_markup=close_markup(),
            )
        except MessageNotModified:
            pass
    elif data == "close":
        await query.message.delete()
        try:
            await query.message.reply_to_message.delete()
        except BaseException:
            pass
