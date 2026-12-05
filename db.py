"""The database and the command that creates its tables."""

import click
from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

from data import ASSIGNMENTS

db = SQLAlchemy()


@click.command("init-db")
def init_db_command():
    """Create the tables and add the assignments. Deletes any saved submissions."""
    with current_app.open_resource("schema.sql", "r") as file:
        db.session.execute(text(file.read()))
    db.session.execute(
        text("INSERT INTO assignments (id, title, course, task, sample_answer)"
             " VALUES (:id, :title, :course, :task, :sample_answer)"),
        ASSIGNMENTS,
    )
    db.session.commit()
    click.echo("Created the tables and added the assignments.")
