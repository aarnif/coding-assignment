from flask import Flask, render_template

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
