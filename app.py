from flask import Flask, abort, redirect, render_template, request

from data import ASSIGNMENTS
from ai import write_questions


app = Flask(__name__)


def status(assignment):
    submission = assignment["submission"]
    if submission["text"] is None:
        return "Not submitted"
    if submission["answers"] is None:
        return "Reflection not answered"
    return "Grade pending"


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
    if assignment["submission"]["text"] is None:
        text = assignment["sample_answer"] if "sample_answer" in request.args else ""
        return render_template("assignment.html", assignment=assignment, text=text)
    return render_template("chat.html", assignment=assignment)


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
    return {"question": submission["ai_questions"][0]}
