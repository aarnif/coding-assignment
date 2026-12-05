import os

from flask import Flask, abort, redirect, render_template, request

from data import ASSIGNMENTS
from ai import write_questions
from db import db, init_db_command

# Written by the app, not the model, so the last message needs no waiting.
CLOSING_MESSAGE = "Thanks! Your work and answers are now waiting for your teacher's review."

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
db.init_app(app)
app.cli.add_command(init_db_command)


def status(assignment):
    submission = assignment["submission"]
    if submission["text"] is None:
        return "Not submitted"
    if len(submission["answers"]) < 3:
        return "Reflection not answered"
    return "Waiting for review"


def waiting_for_answer(submission):
    """Return True while a question is waiting for the student's answer."""
    return submission["ai_questions"] is not None and len(submission["answers"]) < 3


def chat_messages(submission):
    """Return the thread as (sender, text) pairs. A bot message with no text is still being written."""
    messages = [("student", submission["text"])]
    if submission["ai_questions"] is None:
        return messages + [("bot", None)]
    for number, question in enumerate(submission["ai_questions"], start=1):
        messages.append(("bot", f"{number}. {question}"))
        if number > len(submission["answers"]):
            return messages
        messages.append(("student", submission["answers"][number - 1]))
    return messages + [("bot", CLOSING_MESSAGE)]


def find_assignment(assignment_id):
    for assignment in ASSIGNMENTS:
        if assignment["id"] == assignment_id:
            return assignment
    abort(404)


@app.route("/")
def index():
    return render_template("index.html", assignments=ASSIGNMENTS, status=status)


@app.route("/assignments/<int:assignment_id>")
def assignment_page(assignment_id):
    assignment = find_assignment(assignment_id)
    submission = assignment["submission"]
    if submission["text"] is None:
        text = assignment["sample_answer"] if "sample_answer" in request.args else ""
        return render_template("assignment.html", assignment=assignment, text=text)
    return render_template("chat.html", assignment=assignment, messages=chat_messages(submission),
                           answering=waiting_for_answer(submission))


@app.post("/assignments/<int:assignment_id>/submit")
def submit(assignment_id):
    assignment = find_assignment(assignment_id)
    submission = assignment["submission"]
    # Only the first submission counts. Otherwise a student could read the questions,
    # then submit a rewritten text from another tab or with the back button.
    if submission["text"] is not None:
        return redirect(f"/assignments/{assignment_id}")
    text = request.form.get("text", "").strip()
    if not text:
        return render_template("assignment.html", assignment=assignment, text=text,
                               error="Write your answer before submitting.")
    submission["text"] = text
    return redirect(f"/assignments/{assignment_id}")


@app.post("/assignments/<int:assignment_id>/questions")
def prepare_questions(assignment_id):
    assignment = find_assignment(assignment_id)
    submission = assignment["submission"]
    if submission["text"] is None:
        abort(404)
    if submission["ai_questions"] is None:
        questions = write_questions(assignment["task"], submission["text"])
        # A reload or another tab may have saved questions while the model was writing; keep those.
        if submission["ai_questions"] is None:
            submission["ai_questions"] = questions
    # The questions are asked one at a time, so the page only gets the first.
    return {"question": submission["ai_questions"][0]}  # pylint: disable=unsubscriptable-object


@app.post("/assignments/<int:assignment_id>/answers")
def save_answer(assignment_id):
    assignment = find_assignment(assignment_id)
    submission = assignment["submission"]
    if not waiting_for_answer(submission):
        return {"error": "No question is waiting for an answer. Reload the page."}, 409
    text = request.form.get("answer", "").strip()
    if not text:
        return {"error": "Write your answer before sending."}, 400
    submission["answers"].append(text)
    # The thread now ends with the bot's reply: the next question or the closing message.
    reply = chat_messages(submission)[-1][1]
    return {"answer": text, "reply": reply, "answering": waiting_for_answer(submission)}
