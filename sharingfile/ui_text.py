# Teks & tombol bot — emoji premium + font tombol kecil

import logging
import os

from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

log = logging.getLogger(__name__)

PREMIUM_EMOJI_IDS = (
    "5812299196371308322",
    "5821453562680448557",
    "5411590687663608498",
    "5319190934510904031",
    "5850378311993134902",
    "5307843983102204243",
    "5956143844457189176",
    "5312123810638483121",
    "5382194935057372936",
    "5312361253610475399",
    "5267500801240092311",
    "5197371802136892976",
    "5197269100878907942",
    "5814369173039484904",
    "5814272257102450252",
)

EMOJI_WAVE = "5350596259365273418"
EMOJI_ROCKET = "5188481279963715781"
EMOJI_KEY = "5307843983102204243"
EMOJI_VIP = "6271271702408204490"

BTN_JOIN_CHANNEL = "ᴊᴏɪɴ ᴄʜᴀɴɴᴇʟ"
BTN_JOIN_GROUP = "ᴊᴏɪɴ ɢʀᴜᴘ"
BTN_SUDAH_JOIN = "sᴜᴅᴀʜ ᴊᴏɪɴ"
BTN_ORDER_VIP = "ᴏʀᴅᴇʀ ᴠɪᴘ"
BTN_JOIN_VIP = "ᴊᴏɪɴ ᴠɪᴘ"
BTN_CLOSE = "ᴛᴜᴛᴜᴘ"
BTN_SHARE = "sʜᴀʀᴇ ʟɪɴᴋ"

DEVELOPER = "rynzadyn2"
DEVELOPER_TAG = f'<a href="https://t.me/{DEVELOPER}">@{DEVELOPER}</a>'

_SMALL_CAPS = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ",
)

_START_BODY = (
    "Sᴀʏᴀ ᴅᴀᴘᴀᴛ ᴍᴇɴʏɪᴍᴘᴀɴ ғɪʟᴇ ᴘʀɪʙᴀᴅɪ ᴅɪ Cʜᴀɴɴᴇʟ Tᴇʀᴛᴇɴᴛᴜ "
    "ᴅᴀɴ ᴘᴇɴɢɢᴜɴᴀ ʟᴀɪɴ ᴅᴀᴘᴀᴛ ᴍᴇɴɢᴀᴋsᴇsɴʏᴀ ᴅᴀʀɪ ʟɪɴᴋ ᴋʜᴜsᴜs."
)

# Teks di profil bot (sebelum tekan START)
BOT_PROFILE_DESCRIPTION = f"Hᴇʟʟᴏ!\n\n{_START_BODY}\n\nTekan START."

BOT_PROFILE_SHORT = "ғɪʟᴇ sʜᴀʀɪɴɢ ʙᴏᴛ"


def small_caps(text: str) -> str:
    if not text:
        return "ᴜsᴇʀ"
    return text.translate(_SMALL_CAPS)


def pe(index: int, fallback: str = "⭐") -> str:
    eid = PREMIUM_EMOJI_IDS[index % len(PREMIUM_EMOJI_IDS)]
    return f'<tg-emoji emoji-id="{eid}">{fallback}</tg-emoji>'


def pe_id(emoji_id: str, fallback: str = "⭐") -> str:
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


def dev_footer() -> str:
    return f"\n\n{pe(13)} <b>Development</b> by {DEVELOPER_TAG}"


def owner_contact_url() -> str | None:
    owner = (os.environ.get("OWNER", "") or DEVELOPER).lstrip("@").strip()
    if not owner:
        return None
    return f"https://t.me/{owner}"


def order_vip_button() -> InlineKeyboardButton | None:
    url = owner_contact_url()
    if not url:
        return None
    return InlineKeyboardButton(text=BTN_ORDER_VIP, url=url)


def order_vip_markup(extra_rows: list | None = None) -> InlineKeyboardMarkup | None:
    btn = order_vip_button()
    if not btn:
        return None
    rows = list(extra_rows or [])
    rows.append([btn])
    return InlineKeyboardMarkup(rows)


def close_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton(BTN_CLOSE, callback_data="close")]])


def share_link_markup(link: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                BTN_SHARE,
                url=f"https://telegram.me/share/url?url={link}",
            )
        ],
    ]
    vip = order_vip_button()
    if vip:
        rows.append([vip])
    return InlineKeyboardMarkup(rows)


# Format /start persis: emoji premium + Hᴇʟʟᴏ {nama} + paragraf rocket
DEFAULT_START_MSG = (
    f'{pe_id(EMOJI_WAVE, "👋")} Hᴇʟʟᴏ {{name_sc}}\n\n'
    f'{pe_id(EMOJI_ROCKET, "🚀")} {_START_BODY}'
)

# Teks saat user buka LINK media tapi belum join channel/grup
DEFAULT_FORCE_MSG = (
    f'{pe_id(EMOJI_WAVE, "👋")} Hᴇʟʟᴏ {{name_sc}}\n\n'
    f'{pe_id(EMOJI_KEY, "🔑")} Jᴏɪɴ ᴄʜᴀɴɴᴇʟ & ɢʀᴜᴘ ᴅᴜʟᴜ ᴜɴᴛᴜᴋ ʙᴜᴋᴀ ғɪʟᴇ. '
    f"Sᴇᴛᴇʟᴀʜ ᴊᴏɪɴ, ᴛᴇᴋᴀɴ sᴜᴅᴀʜ ᴊᴏɪɴ.\n\n"
    f'{pe_id(EMOJI_VIP, "🟡")} Bᴜᴛᴜʜ VIP? Tᴇᴋᴀɴ ᴏʀᴅᴇʀ ᴠɪᴘ.'
)

MSG_WAIT = f"{pe(10)} <code>Memproses file...</code> {pe(11)}"
MSG_FILE_FAIL = (
    f"{pe(12)} <b>File tidak ditemukan atau gagal dikirim.</b>\n"
    f"{pe(13)} Minta link baru ke admin."
)
MSG_BATCH_OK = (
    f"{pe(14)} <b>Berhasil!</b> {{count}} file dikirim ke chat Anda. {pe(0)}"
)
MSG_REVOKE = (
    f"{pe(4)} <b>Akses file dicabut.</b>\n"
    f"{pe(5)} Anda keluar dari channel/grup VIP.\n"
    f"{pe(6)} Media dari bot telah dihapus dari chat ini."
)
MSG_ADMIN_LINK_OK = (
    f"{pe(7)} <b>Link berhasil dibuat</b> {pe(8)}\n\n"
    f"<code>{{link}}</code>\n\n"
    f"{pe(9)} <b>Link post DB</b> (untuk /batch):\n"
    f"<code>{{post_link}}</code>\n"
    f"{pe(10)} <b>ID post:</b> <code>{{post_id}}</code>"
)
MSG_ADMIN_WAIT = f"{pe(11)} <code>Menyimpan ke database...</code> {pe(12)}"


def format_user_fields(user) -> dict:
    first = user.first_name or "User"
    return {
        "first": first,
        "name_sc": small_caps(first),
        "last": user.last_name or "",
        "username": f"@{user.username}" if user.username else "",
        "mention": user.mention,
        "id": user.id,
    }


def get_start_message(user) -> str:
    return DEFAULT_START_MSG.format(**format_user_fields(user))


def get_force_message(user) -> str:
    return DEFAULT_FORCE_MSG.format(**format_user_fields(user))


async def sync_bot_profile(client) -> None:
    """Update teks intro bot di Telegram (yang tampil sebelum user tekan START)."""
    try:
        await client.set_bot_info_description(BOT_PROFILE_DESCRIPTION)
        await client.set_bot_info_short_description(BOT_PROFILE_SHORT)
        log.info("Profil bot Telegram di-update (deskripsi intro)")
    except Exception as exc:
        log.warning("Gagal update profil bot: %s", exc)
