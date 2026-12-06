"""The database and the command that creates its tables."""

import click
from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from data import ASSIGNMENTS, USERS

db = SQLAlchemy()


def init_db():
    """Run schema.sql and insert the users and assignments from data.py."""
    with current_app.open_resource("schema.sql", "r") as file:
        db.session.execute(text(file.read()))
    db.session.execute(
        text("INSERT INTO users (id, username, password_hash, is_teacher)"
             " VALUES (:id, :username, :password_hash, :is_teacher)"),
        [{**user, "password_hash": generate_password_hash(user["password"])}
         for user in USERS],
    )
    db.session.execute(
        text("INSERT INTO assignments (id, title, course, task, sample_answer)"
             " VALUES (:id, :title, :course, :task, :sample_answer)"),
        ASSIGNMENTS,
    )
    db.session.commit()


@click.command("init-db")
def init_db_command():
    """Create the tables and add the users and assignments. Deletes any saved submissions."""
    init_db()
    click.echo("Created the tables and added the users and assignments.")
