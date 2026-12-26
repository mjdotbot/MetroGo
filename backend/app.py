"""MetroGo backend: serves the web pages and the /api routes they call."""
import csv
import os
import re
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, g, jsonify, request, session
from sqlalchemy import create_engine, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import fares
from models import Base, Card, Ticket, User

BACKEND = Path(__file__).resolve().parent
FRONTEND = BACKEND.parent / "frontend"
STORAGE = BACKEND / "storage"  # the SQLite file and the secret key live here

MAX_TOPUP = 2000 * 100
MAX_BALANCE = 5000 * 100


class ApiError(Exception):
    """Raise this to send a clear message back to the page."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def get_secret_key():
    """Signs the login cookie. Made once, then reused so logins survive restarts."""
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    path = STORAGE / "secret.key"
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip()


def get_students():
    """Emails that may sign up as a student."""
    with open(BACKEND / "data" / "students.csv", newline="", encoding="utf-8") as file:
        return {row["email"].strip().lower() for row in csv.DictReader(file)}


def iso(moment):
    return moment.isoformat(timespec="seconds") + "Z"


def user_json(user):
    return {"id": user.id, "name": user.name, "email": user.email, "user_type": user.user_type}


def card_json(card):
    if card is None:
        return None
    return {
        "number": card.number,
        "card_type": card.card_type,
        "balance": card.balance,
        "discount_percent": fares.DISCOUNTS[card.card_type],
        "issued_at": iso(card.issued_at),
    }


def ticket_json(ticket):
    return {
        "code": ticket.code,
        "from": ticket.from_station,
        "to": ticket.to_station,
        "fare": ticket.fare,
        "paid_with": ticket.paid_with,
        "booked_at": iso(ticket.booked_at),
    }


def read_body(*fields):
    """The JSON sent by the page, with the named text fields checked and trimmed."""
    body = request.get_json()
    if not isinstance(body, dict):
        raise ApiError("Send the form as JSON.")
    values = []
    for field in fields:
        value = body.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ApiError(f"Please fill in: {field.replace('_', ' ')}.")
        values.append(value if field == "password" else value.strip())
    return values


def read_amount():
    """A whole number of rupees, returned in paise."""
    body = request.get_json()
    amount = body.get("amount") if isinstance(body, dict) else None
    if type(amount) is not int or not 1 <= amount * 100 <= MAX_TOPUP:
        raise ApiError(f"Enter a whole amount from ₹1 to ₹{MAX_TOPUP // 100}.")
    return amount * 100


def current_user():
    user_id = session.get("user_id")
    return g.db.get(User, user_id) if user_id else None


def require_user():
    user = current_user()
    if user is None:
        raise ApiError("Please log in first.", 401)
    return user


def require_admin():
    user = require_user()
    if user.user_type != "Admin":
        raise ApiError("Only an admin can do that.", 403)
    return user


def card_of(user):
    return g.db.scalar(select(Card).where(Card.user_id == user.id)) if user else None


def create_admin(engine):
    """Adds the admin account the first time the app starts."""
    with Session(engine) as db:
        if db.scalar(select(User).where(User.user_type == "Admin")):
            return
        email = (os.getenv("ADMIN_EMAIL") or "admin@metrogo.local").strip().lower()
        password = os.getenv("ADMIN_PASSWORD") or secrets.token_urlsafe(9)
        db.add(User(name="Admin", email=email, user_type="Admin",
                    password_hash=generate_password_hash(password)))
        db.commit()
        if not os.getenv("ADMIN_PASSWORD"):
            print(f"\n  Admin account created. Save this, it is shown only once:\n"
                  f"  Email:    {email}\n  Password: {password}\n", flush=True)


def create_app(database_url=None):
    load_dotenv(BACKEND / ".env")
    STORAGE.mkdir(exist_ok=True)
    database_url = (database_url or os.getenv("DATABASE_URL")
                    or f"sqlite:///{(STORAGE / 'metrogo.db').as_posix()}")
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    create_admin(engine)

    app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
    app.config.update(
        SECRET_KEY=get_secret_key(),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("HTTPS_ONLY") == "1",
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    app.json.ensure_ascii = False

    @app.before_request
    def open_db():
        g.db = Session(engine)

    @app.teardown_request
    def close_db(_error):
        if "db" in g:
            g.db.close()  # anything not committed is undone

    @app.errorhandler(ApiError)
    def api_error(error):
        return jsonify(error=error.message), error.status

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error=error.description), error.code
        return error

    # ---------- Pages ----------

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    # ---------- Stations, fares and tickets ----------

    @app.get("/api/stations")
    def stations():
        return jsonify(fares.NETWORK)

    def make_quote(start, end, pay_with):
        card = card_of(current_user()) if pay_with == "card" else None
        try:
            return fares.quote(start, end, card.card_type if card else None), card
        except ValueError as error:
            raise ApiError(str(error))

    @app.get("/api/fare")
    def fare():
        args = request.args
        result, _card = make_quote(args.get("from", ""), args.get("to", ""), args.get("pay_with"))
        return jsonify(result)

    @app.post("/api/tickets")
    def book_ticket():
        start, end, pay_with = read_body("from", "to", "pay_with")
        if pay_with not in ("card", "cash"):
            raise ApiError("Pay with card or cash.")
        user = current_user()
        # The price is always worked out here. A price sent by the page is ignored.
        trip, card = make_quote(start, end, pay_with)

        if pay_with == "card":
            require_user()
            if card is None:
                raise ApiError("You don't have a metro card yet.")
            # One step, so two bookings at once can't spend the same money.
            paid = g.db.execute(
                update(Card)
                .where(Card.id == card.id, Card.balance >= trip["fare"])
                .values(balance=Card.balance - trip["fare"])
            )
            if paid.rowcount == 0:
                raise ApiError("Not enough balance on your card. Please top up.")

        ticket = Ticket(code=secrets.token_hex(4).upper(), user_id=user.id if user else None,
                        from_station=start, to_station=end, fare=trip["fare"], paid_with=pay_with)
        g.db.add(ticket)
        g.db.commit()
        return jsonify(ticket_json(ticket)), 201

    @app.get("/api/tickets")
    def ride_history():
        user = require_user()
        rows = g.db.scalars(select(Ticket).where(Ticket.user_id == user.id)
                            .order_by(Ticket.id.desc()).limit(200))
        return jsonify([ticket_json(row) for row in rows])

    # ---------- Accounts ----------

    @app.get("/api/me")
    def me():
        user = current_user()
        return jsonify(user=user_json(user) if user else None, card=card_json(card_of(user)))

    @app.post("/api/signup")
    def signup():
        name, email, password, user_type = read_body("name", "email", "password", "user_type")
        email = email.lower()
        if len(name) > 80:
            raise ApiError("That name is too long.")
        if len(email) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ApiError("Enter a valid email address.")
        if not 8 <= len(password) <= 128:
            raise ApiError("Use a password of 8 to 128 characters.")
        if user_type not in fares.DISCOUNTS:
            raise ApiError("Choose General or Student.")
        if user_type == "Student" and email not in get_students():
            raise ApiError("That email isn't on the student list.")
        user = User(name=name, email=email, user_type=user_type,
                    password_hash=generate_password_hash(password))
        g.db.add(user)
        try:
            g.db.commit()
        except IntegrityError:
            raise ApiError("An account with that email already exists.", 409)
        session.clear()
        session["user_id"] = user.id
        return jsonify(user_json(user)), 201

    @app.post("/api/login")
    def login():
        email, password = read_body("email", "password")
        user = g.db.scalar(select(User).where(User.email == email.lower()))
        if user is None or not check_password_hash(user.password_hash, password):
            raise ApiError("Email or password is wrong.", 401)
        session.clear()
        session["user_id"] = user.id
        return jsonify(user_json(user))

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(ok=True)

    # ---------- Metro card ----------

    @app.post("/api/card")
    def issue_card():
        user = require_user()
        if user.user_type == "Admin":
            raise ApiError("Admin accounts can't hold a metro card.")
        if card_of(user):
            raise ApiError("You already have a metro card.", 409)
        number = f"PM{secrets.randbelow(10**8):08d}"
        card = Card(number=number, user_id=user.id, card_type=user.user_type, balance=0)
        g.db.add(card)
        try:
            g.db.commit()
        except IntegrityError:
            raise ApiError("Couldn't issue the card. Please try again.", 409)
        return jsonify(card_json(card)), 201

    @app.post("/api/card/topup")
    def top_up():
        card = card_of(require_user())
        amount = read_amount()
        if card is None:
            raise ApiError("You don't have a metro card yet.")
        added = g.db.execute(
            update(Card)
            .where(Card.id == card.id, Card.balance + amount <= MAX_BALANCE)
            .values(balance=Card.balance + amount)
        )
        if added.rowcount == 0:
            raise ApiError(f"A card can hold at most ₹{MAX_BALANCE // 100}.")
        g.db.commit()
        g.db.refresh(card)
        return jsonify(card_json(card))

    # ---------- Admin ----------

    @app.get("/api/admin/summary")
    def admin_summary():
        require_admin()
        rows = g.db.execute(select(User, Card).outerjoin(Card, Card.user_id == User.id)
                            .where(User.user_type != "Admin").order_by(User.id)).all()
        tickets, income = g.db.execute(select(func.count(Ticket.id), func.sum(Ticket.fare))).one()
        recent = g.db.scalars(select(Ticket).order_by(Ticket.id.desc()).limit(50))
        return jsonify(
            users=[{**user_json(user), "card": card_json(card)} for user, card in rows],
            ticket_count=tickets,
            fares_total=int(income or 0),
            recent_tickets=[ticket_json(row) for row in recent],
        )

    @app.delete("/api/admin/users/<int:user_id>")
    def delete_user(user_id):
        require_admin()
        user = g.db.get(User, user_id)
        if user is None:
            raise ApiError("That user no longer exists.", 404)
        if user.user_type == "Admin":
            raise ApiError("An admin account can't be deleted here.")
        # Their tickets stay in the totals, but no longer point to a person.
        g.db.execute(update(Ticket).where(Ticket.user_id == user_id).values(user_id=None))
        g.db.execute(delete(Card).where(Card.user_id == user_id))
        g.db.delete(user)
        g.db.commit()
        return jsonify(ok=True)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
