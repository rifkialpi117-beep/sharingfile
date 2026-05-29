import sys
import threading

from sqlalchemy import TEXT, BigInteger, Column, Integer, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker

from config import DB_URI

BASE = declarative_base()
SESSION = None


def start() -> scoped_session:
    if not DB_URI:
        print(
            "ERROR: DATABASE_URL kosong.",
            file=sys.stderr,
        )
        sys.exit(1)
    if DB_URI.startswith("sqlite"):
        engine = create_engine(
            DB_URI, connect_args={"check_same_thread": False}
        )
    else:
        engine = create_engine(DB_URI, client_encoding="utf8")
    BASE.metadata.bind = engine
    BASE.metadata.create_all(engine)
    return scoped_session(sessionmaker(bind=engine, autoflush=False))


def get_session() -> scoped_session:
    global SESSION
    if SESSION is None:
        SESSION = start()
    return SESSION

INSERTION_LOCK = threading.RLock()


class Broadcast(BASE):
    __tablename__ = "broadcast"
    id = Column(BigInteger, primary_key=True)
    user_name = Column(TEXT)

    def __init__(self, id, user_name):
        self.id = id
        self.user_name = user_name


class DeliveredMedia(BASE):
    """Pesan media yang bot kirim ke user (untuk dicabut saat keluar grup/channel)."""

    __tablename__ = "delivered_media"
    pk = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, index=True, nullable=False)
    message_id = Column(BigInteger, nullable=False)

    def __init__(self, user_id, message_id):
        self.user_id = user_id
        self.message_id = message_id


#  Add user details -
async def add_user(id, user_name):
    session = get_session()
    with INSERTION_LOCK:
        msg = session.query(Broadcast).get(id)
        if not msg:
            usr = Broadcast(id, user_name)
            session.add(usr)
            session.commit()


async def delete_user(id):
    session = get_session()
    with INSERTION_LOCK:
        session.query(Broadcast).filter(Broadcast.id == id).delete()
        session.commit()


async def full_userbase():
    session = get_session()
    users = session.query(Broadcast).all()
    session.close()
    return users


async def query_msg():
    session = get_session()
    try:
        return session.query(Broadcast.id).order_by(Broadcast.id)
    finally:
        session.close()


async def add_delivered_messages(user_id: int, message_ids: list) -> None:
    if not message_ids:
        return
    session = get_session()
    with INSERTION_LOCK:
        existing = {
            row.message_id
            for row in session.query(DeliveredMedia.message_id).filter(
                DeliveredMedia.user_id == user_id
            )
        }
        for mid in message_ids:
            if mid and mid not in existing:
                session.add(DeliveredMedia(user_id, int(mid)))
                existing.add(mid)
        session.commit()


async def pop_delivered_messages(user_id: int) -> list:
    session = get_session()
    with INSERTION_LOCK:
        rows = (
            session.query(DeliveredMedia.message_id)
            .filter(DeliveredMedia.user_id == user_id)
            .all()
        )
        ids = [int(r[0]) for r in rows]
        if ids:
            session.query(DeliveredMedia).filter(
                DeliveredMedia.user_id == user_id
            ).delete()
            session.commit()
        return ids


async def has_delivered_messages(user_id: int) -> bool:
    session = get_session()
    try:
        return (
            session.query(DeliveredMedia.pk)
            .filter(DeliveredMedia.user_id == user_id)
            .first()
            is not None
        )
    finally:
        session.close()


async def all_delivered_user_ids() -> list:
    session = get_session()
    try:
        rows = session.query(DeliveredMedia.user_id).distinct().all()
        return [int(r[0]) for r in rows]
    finally:
        session.close()
