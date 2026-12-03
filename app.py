from flask import Flask, abort, render_template, request

from data import ASSIGNMENTS

app = Flask(__name__)


def status(assignment):
    submission = assignment["submission"]
    if submission["text"] is None:
        return "Not submitted"
    if submission["answers"] is None:
        return "Reflection not answered"
    return "Grade pending"


@app.route("/")
def index():
    return render_template("index.html", assignments=ASSIGNMENTS, status=status)


@app.route("/assignments/<int:assignment_id>")
def assignment_page(assignment_id):
    for assignment in ASSIGNMENTS:
        if assignment["id"] == assignment_id:
            text = assignment["sample_answer"] if "sample_answer" in request.args else ""
            return render_template("assignment.html", assignment=assignment, text=text)
    abort(404)
