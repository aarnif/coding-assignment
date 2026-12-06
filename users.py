"""The SQL query for the users."""

from sqlalchemy import text

from db import db


def get(username):
    """Return the user with this username, or None if there is no such user."""
    return db.session.execute(text(
        "SELECT * FROM users WHERE username = :username"
    ), {"username": username}).mappings().first()
