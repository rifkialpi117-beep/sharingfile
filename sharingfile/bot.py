# (©)Codexbotz
# Developer: @rynzadyn2

import config as app_config
import pyromod.listen
import sys
from typing import List, Optional

from pyrogram import Client, enums

from config import (
    API_HASH,
    APP_ID,
    CHANNEL_ID,
    FORCE_SUB_CHANNEL,
    FORCE_SUB_GROUP,
    LOGGER,
    OWNER,
    TG_BOT_TOKEN,
    TG_BOT_WORKERS,
)
from fsub_links import channel_link, group_link, save_links


class Bot(Client):
    def __init__(self):
        super().__init__(
            name="Bot",
            api_hash=API_HASH,
            api_id=APP_ID,
            plugins={"root": "plugins"},
            workers=TG_BOT_WORKERS,
            bot_token=TG_BOT_TOKEN,
        )
        self.LOGGER = LOGGER
        self.invitelink = None
        self.invitelink2 = None

    async def ensure_fsub_links(self) -> None:
        """Muat / coba ulang link invite sebelum tampilkan tombol join."""
        if FORCE_SUB_CHANNEL and not self.invitelink:
            link = await self._resolve_invite_link(
                FORCE_SUB_CHANNEL, channel_link(), "FORCE_SUB_CHANNEL"
            )
            if link:
                self.invitelink = link
                save_links(channel=link)
        if FORCE_SUB_GROUP and not self.invitelink2:
            link = await self._resolve_invite_link(
                FORCE_SUB_GROUP, group_link(), "FORCE_SUB_GROUP"
            )
            if link:
                self.invitelink2 = link
                save_links(group=link)

    async def resolve_fsub_link(self, target: str) -> str | None:
        if target == "ch":
            if self.invitelink:
                return self.invitelink
            link = await self._resolve_invite_link(
                FORCE_SUB_CHANNEL, channel_link(), "FORCE_SUB_CHANNEL"
            )
            if link:
                self.invitelink = link
                save_links(channel=link)
            return link
        if target == "gr":
            if self.invitelink2:
                return self.invitelink2
            link = await self._resolve_invite_link(
                FORCE_SUB_GROUP, group_link(), "FORCE_SUB_GROUP"
            )
            if link:
                self.invitelink2 = link
                save_links(group=link)
            return link
        return None

    async def _resolve_invite_link(
        self, chat_id: int, manual_link: str, label: str
    ) -> Optional[str]:
        if manual_link:
            self.LOGGER(__name__).info(f"{label}: link manual config.env")
            return manual_link

        try:
            info = await self.get_chat(chat_id)
            if info.invite_link:
                self.LOGGER(__name__).info(f"{label}: invite dari get_chat")
                return info.invite_link
            if info.username:
                link = f"https://t.me/{info.username}"
                self.LOGGER(__name__).info(f"{label}: publik @{info.username}")
                return link
        except Exception as exc:
            self.LOGGER(__name__).warning(f"{label} get_chat gagal ({chat_id}): {exc}")

        for method_name, call in (
            ("export", lambda: self.export_chat_invite_link(chat_id)),
            ("create", lambda: self.create_chat_invite_link(chat_id)),
        ):
            try:
                result = await call()
                link = result if isinstance(result, str) else result.invite_link
                self.LOGGER(__name__).info(f"{label}: {method_name} invite OK")
                return link
            except Exception:
                pass

        self.LOGGER(__name__).warning(
            "%s (id=%s): belum ada link invite — tombol join pakai callback. "
            "Admin bot @%s: centang «Undang pengguna via tautan», atau "
            "/setfsub ch|gr https://t.me/+...",
            label,
            chat_id,
            self.username,
        )
        return None

    async def _register_owner_admin(self) -> None:
        if not OWNER:
            return
        username = OWNER.lstrip("@")
        try:
            user = await self.get_users(username)
            if user.id not in app_config.ADMINS:
                app_config.ADMINS.append(user.id)
            self.LOGGER(__name__).info(
                "Owner terdaftar sebagai admin | @%s | id=%s",
                username,
                user.id,
            )
        except Exception as exc:
            self.LOGGER(__name__).warning(
                "Gagal resolve OWNER=@%s. Isi OWNER_ID di config.env. %s",
                username,
                exc,
            )

    async def _setup_force_sub_channel(self) -> None:
        if not FORCE_SUB_CHANNEL:
            return

        link = await self._resolve_invite_link(
            FORCE_SUB_CHANNEL, channel_link(), "FORCE_SUB_CHANNEL"
        )
        if link:
            self.invitelink = link
            self.LOGGER(__name__).info(
                f"FORCE_SUB_CHANNEL OK | chat_id={FORCE_SUB_CHANNEL}"
            )
            return

        self.invitelink = None

    async def _setup_force_sub_group(self) -> None:
        if not FORCE_SUB_GROUP:
            return

        link = await self._resolve_invite_link(
            FORCE_SUB_GROUP, group_link(), "FORCE_SUB_GROUP"
        )
        if link:
            self.invitelink2 = link
            self.LOGGER(__name__).info(
                f"FORCE_SUB_GROUP OK | chat_id={FORCE_SUB_GROUP}"
            )
            return

        self.invitelink2 = None

    async def start(
        self,
        *,
        use_qr: bool = False,
        except_ids: Optional[List[int]] = None,
    ):
        try:
            await super().start(use_qr=use_qr, except_ids=except_ids or [])
            usr_bot_me = await self.get_me()
            self.username = usr_bot_me.username
            self.namebot = usr_bot_me.first_name
            self.LOGGER(__name__).info(
                "TG_BOT_TOKEN OK | name=%s | username=@%s",
                self.namebot,
                self.username,
            )
        except Exception as exc:
            self.LOGGER(__name__).warning(exc)
            self.LOGGER(__name__).info(
                "Bot berhenti. Cek TG_BOT_TOKEN di config.env"
            )
            sys.exit(1)

        await self._register_owner_admin()
        await self._setup_force_sub_channel()
        await self._setup_force_sub_group()

        try:
            db_channel = await self.get_chat(CHANNEL_ID)
            self.db_channel = db_channel
            test = await self.send_message(
                chat_id=db_channel.id,
                text="Test Message",
                disable_notification=True,
            )
            await test.delete()
            self.LOGGER(__name__).info(
                "CHANNEL_ID database OK | title=%s | chat_id=%s",
                db_channel.title,
                db_channel.id,
            )
        except Exception as exc:
            self.LOGGER(__name__).warning(exc)
            self.LOGGER(__name__).warning(
                "Pastikan @%s adalah admin di channel database. CHANNEL_ID=%s",
                self.username,
                CHANNEL_ID,
            )
            self.LOGGER(__name__).info("Bot berhenti.")
            sys.exit(1)

        self.set_parse_mode(enums.ParseMode.HTML)

        from ui_text import sync_bot_profile

        await sync_bot_profile(self)
        self.LOGGER(__name__).info(
            "UI teks aktif | profil bot + /start pakai ui_text.py"
        )
        if app_config.REVOKE_MEDIA_ON_LEAVE and (
            FORCE_SUB_CHANNEL or FORCE_SUB_GROUP
        ):
            self.LOGGER(__name__).info(
                "REVOKE_MEDIA_ON_LEAVE aktif — bot harus admin di channel/grup "
                "force-sub agar deteksi keluar member jalan."
            )
        self.LOGGER(__name__).info(
            "BOT AKTIF | owner=@%s | development: https://t.me/rynzadyn2",
            OWNER or "unknown",
        )

    async def stop(self, *args):
        await super().stop()
        self.LOGGER(__name__).info("Bot stopped.")
