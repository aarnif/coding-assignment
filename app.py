import os

from flask import Flask, abort, redirect, render_template, request, session
from werkzeug.security import check_password_hash

import assignments
import users
from ai import write_questions
from db import db, init_db_command

# Written by the app, not the model, so the last message needs no waiting.
CLOSING_MESSAGE = "Thanks! Your work and answers are now waiting for your teacher's review."

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
db.init_app(app)
app.cli.add_command(init_db_command)


def status(assignment):
    if assignment["text"] is None:
        return "Not submitted"
    if len(assignment["answers"]) < 3:
        return "Reflection not answered"
    if assignment["review"] is None:
        return "Waiting for review"
    return "Reviewed"


def waiting_for_answer(submission):
    """Return True while a question is waiting for the student's answer."""
    return submission["ai_questions"] is not None and len(submission["answers"]) < 3


def waiting_for_review(submission):
    """Return True once all three questions are answered, until the teacher sends a review."""
    return len(submission["answers"]) == 3 and submission["review"] is None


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
    messages.append(("bot", CLOSING_MESSAGE))
    if submission["review"] is not None:
        messages.append(("teacher", submission["review"]))
    return messages


def find_assignment(assignment_id):
    assignment = assignments.get(assignment_id)
    if assignment is None:
        abort(404)
    return assignment


@app.before_request
def require_login():
    """Send visitors who haven't logged in to the login page."""
    if "username" not in session and request.endpoint not in ("login", "static"):
        return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    user = users.get(username)
    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", username=username, error="Wrong username or password.")
    session["username"] = user["username"]
    session["is_teacher"] = user["is_teacher"]
    return redirect("/")


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def index():
    if session["is_teacher"]:
        return render_template("index.html", heading="Reviews", assignments=assignments.get_finished(), status=status)
    return render_template("index.html", heading="Assignments", assignments=assignments.get_all(), status=status)


@app.route("/assignments/<int:assignment_id>")
def assignment_page(assignment_id):
    assignment = find_assignment(assignment_id)
    if assignment["text"] is None:
        text = assignment["sample_answer"] if "sample_answer" in request.args else ""
        return render_template("assignment.html", assignment=assignment, text=text)
    return render_template("chat.html", assignment=assignment, messages=chat_messages(assignment),
                           answering=waiting_for_answer(assignment), reviewing=waiting_for_review(assignment))


@app.post("/assignments/<int:assignment_id>/submit")
def submit(assignment_id):
    if session["is_teacher"]:
        abort(403)
    assignment = find_assignment(assignment_id)
    # Only the first submission counts. Otherwise a student could read the questions,
    # then submit a rewritten text from another tab or with the back button.
    if assignment["text"] is not None:
        return redirect(f"/assignments/{assignment_id}")
    text = request.form.get("text", "").strip()
    if not text:
        return render_template("assignment.html", assignment=assignment, text=text,
                               error="Write your answer before submitting.")
    assignments.save_submission(assignment_id, text)
    return redirect(f"/assignments/{assignment_id}")


@app.post("/assignments/<int:assignment_id>/questions")
def prepare_questions(assignment_id):
    if session["is_teacher"]:
        abort(403)
    assignment = find_assignment(assignment_id)
    if assignment["text"] is None:
        abort(404)
    questions = assignment["ai_questions"]
    if questions is None:
        questions = write_questions(assignment["task"], assignment["text"])
        # A reload or another tab may have saved questions while the model was writing; keep those.
        questions = assignments.save_questions(assignment_id, questions)
    # The questions are asked one at a time, so the page only gets the first.
    return {"question": questions[0]}


@app.post("/assignments/<int:assignment_id>/answers")
def save_answer(assignment_id):
    if session["is_teacher"]:
        abort(403)
    find_assignment(assignment_id)
    text = request.form.get("answer", "").strip()
    if not text:
        return {"error": "Write your answer before sending."}, 400
    submission = assignments.save_answer(assignment_id, text)
    if submission is None:
        return {"error": "No question is waiting for an answer. Reload the page."}, 409
    # The thread now ends with the bot's reply: the next question or the closing message.
    reply = chat_messages(submission)[-1][1]
    return {"answer": text, "reply": reply, "answering": waiting_for_answer(submission)}


@app.post("/assignments/<int:assignment_id>/review")
def save_review(assignment_id):
    if not session["is_teacher"]:
        abort(403)
    assignment = find_assignment(assignment_id)
    if assignment["text"] is None:
        abort(404)
    text = request.form.get("review", "").strip()
    if not text:
        return render_template("chat.html", assignment=assignment, messages=chat_messages(assignment),
                               reviewing=waiting_for_review(assignment), error="Write your review before sending."), 400
    assignments.save_review(assignment_id, text)
    return redirect(f"/assignments/{assignment_id}")
