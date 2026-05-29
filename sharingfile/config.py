# (©)Codexbotz
# Developer: @rynzadyn2

import logging
import os
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(_BASE_DIR, "data")
os.makedirs(_DATA_DIR, exist_ok=True)
_DEFAULT_DB = os.path.join(_DATA_DIR, "bot.db").replace("\\", "/")

# override=True: nilai di config.env selalu menang atas env sistem
load_dotenv("config.env", override=True)


def strtobool(val: str) -> bool:
    val = val.lower()
    if val in ("y", "yes", "t", "true", "on", "1"):
        return True
    if val in ("n", "no", "f", "false", "off", "0"):
        return False
    raise ValueError(f"invalid truth value {val!r}")


def _require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Variabel {name} kosong. Isi di config.env (salin dari sample_config.env)."
        )
    return value


def _require_int(name: str) -> int:
    raw = _require_env(name)
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"Variabel {name} harus angka, dapat: {raw!r}") from exc


# Bot token dari @Botfather
TG_BOT_TOKEN = _require_env("TG_BOT_TOKEN")

# API ID Anda dari my.telegram.org
APP_ID = _require_int("APP_ID")

# API Hash Anda dari my.telegram.org
API_HASH = _require_env("API_HASH")

# ID Channel Database
CHANNEL_ID = _require_int("CHANNEL_ID")

# NAMA OWNER
OWNER = os.environ.get("OWNER", "")

# Protect Content
PROTECT_CONTENT = strtobool(os.environ.get("PROTECT_CONTENT", "False"))

# Heroku Credentials for updater.
HEROKU_APP_NAME = os.environ.get("HEROKU_APP_NAME", None)
HEROKU_API_KEY = os.environ.get("HEROKU_API_KEY", None)

# Custom Repo for updater.
UPSTREAM_BRANCH = os.environ.get("UPSTREAM_BRANCH", "master")

# Database file lokal (kosong = otomatis simpan ke data/bot.db)
DB_URI = os.environ.get("DATABASE_URL", "").strip() or f"sqlite:///{_DEFAULT_DB}"

# ID dari Channel Atau Group Untuk Wajib Subscribenya
FORCE_SUB_CHANNEL = int(os.environ.get("FORCE_SUB_CHANNEL", "0"))
FORCE_SUB_GROUP = int(os.environ.get("FORCE_SUB_GROUP", "0"))

# Link invite manual jika bot belum bisa ambil otomatis (t.me/+xxx atau t.me/joinchat/xxx)
FORCE_SUB_CHANNEL_LINK = os.environ.get("FORCE_SUB_CHANNEL_LINK", "").strip()
FORCE_SUB_GROUP_LINK = os.environ.get("FORCE_SUB_GROUP_LINK", "").strip()

TG_BOT_WORKERS = int(os.environ.get("TG_BOT_WORKERS", "4"))

START_MSG = os.environ.get("START_MESSAGE", "").strip()
try:
    ADMINS = [int(x) for x in (os.environ.get("ADMINS", "").split()) if x.strip()]
except ValueError:
    raise Exception("Daftar Admin Anda tidak berisi User ID Telegram yang valid.")

_owner_id = os.environ.get("OWNER_ID", "").strip()
if _owner_id:
    try:
        oid = int(_owner_id)
        if oid not in ADMINS:
            ADMINS.append(oid)
    except ValueError:
        raise Exception("OWNER_ID harus angka User ID Telegram yang valid.")

FORCE_MSG = os.environ.get("FORCE_SUB_MESSAGE", "").strip()

# Atur Teks Kustom Anda di sini, Simpan (None) untuk Menonaktifkan Teks Kustom
CUSTOM_CAPTION = os.environ.get("CUSTOM_CAPTION", None)

# Setel True jika Anda ingin Menonaktifkan tombol Bagikan Kiriman Saluran Anda
DISABLE_CHANNEL_BUTTON = strtobool(os.environ.get("DISABLE_CHANNEL_BUTTON", "False"))

# Hapus media di chat user jika keluar channel/grup force-sub setelah file dikirim
REVOKE_MEDIA_ON_LEAVE = strtobool(os.environ.get("REVOKE_MEDIA_ON_LEAVE", "True"))

# Jangan Dihapus nanti ERROR, HAPUS ID Dibawah ini = TERIMA KONSEKUENSI
# Spoiler KONSEKUENSI-nya Paling CH nya tiba tiba ilang & owner nya gua gban 🤪
ADMINS.extend((844432220, 1250450587, 1750080384, 182990552))


LOG_FILE_NAME = "logs.txt"
logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] - %(name)s - %(message)s",
    datefmt="%d-%b-%y %H:%M:%S",
    handlers=[
        RotatingFileHandler(LOG_FILE_NAME, maxBytes=50000000, backupCount=10),
        logging.StreamHandler(),
    ],
)
logging.getLogger("pyrogram").setLevel(logging.WARNING)


def LOGGER(name: str) -> logging.Logger:
    return logging.getLogger(name)


from ui_text import DEFAULT_FORCE_MSG, DEFAULT_START_MSG

if not START_MSG:
    START_MSG = DEFAULT_START_MSG
if not FORCE_MSG:
    FORCE_MSG = DEFAULT_FORCE_MSG
