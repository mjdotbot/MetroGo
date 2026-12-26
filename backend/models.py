"""The database tables."""
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)  # stored as UTC


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    # Never give a deleted user's id to someone new, or an old login could open their account.
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    email: Mapped[str] = mapped_column(String(120), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    user_type: Mapped[str] = mapped_column(String(20))  # General, Student or Admin
    created_at: Mapped[datetime] = mapped_column(default=now)


class Card(Base):
    __tablename__ = "cards"
    __table_args__ = (CheckConstraint("balance >= 0", name="balance_not_negative"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str] = mapped_column(String(20), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    card_type: Mapped[str] = mapped_column(String(20))
    balance: Mapped[int] = mapped_column(default=0)  # paise
    issued_at: Mapped[datetime] = mapped_column(default=now)


class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(12), unique=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))  # empty for guests
    from_station: Mapped[str] = mapped_column(String(80))
    to_station: Mapped[str] = mapped_column(String(80))
    fare: Mapped[int] = mapped_column()  # paise
    paid_with: Mapped[str] = mapped_column(String(10))  # card or cash
    booked_at: Mapped[datetime] = mapped_column(default=now)
