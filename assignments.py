"""The SQL queries for the assignments and their submissions."""

from sqlalchemy import text

from db import db


def get_all():
    """Return every assignment, with the submission fields that its status needs."""
    return db.session.execute(text(
        "SELECT a.id, a.title, a.course, s.text, s.answers, s.review"
        " FROM assignments a LEFT JOIN submissions s ON s.assignment_id = a.id"
        " ORDER BY a.id"
    )).mappings().all()


def get_finished():
    """Return the assignments whose submission has all three answers, for the teacher to review."""
    return db.session.execute(text(
        "SELECT a.id, a.title, a.course, s.text, s.answers, s.review"
        " FROM assignments a JOIN submissions s ON s.assignment_id = a.id"
        " WHERE cardinality(s.answers) = 3 ORDER BY a.id"
    )).mappings().all()


def get(assignment_id):
    """Return the assignment with its submission, or None if there is no such assignment."""
    return db.session.execute(text(
        "SELECT a.*, s.text, s.ai_questions, s.answers, s.review"
        " FROM assignments a LEFT JOIN submissions s ON s.assignment_id = a.id"
        " WHERE a.id = :id"
    ), {"id": assignment_id}).mappings().first()


def save_submission(assignment_id, submission_text):
    """Save the student's text, unless the assignment already has a submission."""
    db.session.execute(text(
        "INSERT INTO submissions (assignment_id, text) VALUES (:id, :text) ON CONFLICT DO NOTHING"
    ), {"id": assignment_id, "text": submission_text})
    db.session.commit()


def save_questions(assignment_id, questions):
    """Save the questions unless some are saved already, and return the saved ones."""
    saved = db.session.execute(text(
        "UPDATE submissions SET ai_questions = coalesce(ai_questions, :questions)"
        " WHERE assignment_id = :id RETURNING ai_questions"
    ), {"id": assignment_id, "questions": questions}).scalar()
    db.session.commit()
    return saved


def save_answer(assignment_id, answer):
    """Add the answer if a question is waiting for one. Return the updated submission, or None."""
    submission = db.session.execute(text(
        "UPDATE submissions SET answers = array_append(answers, :answer)"
        " WHERE assignment_id = :id AND ai_questions IS NOT NULL AND cardinality(answers) < 3"
        " RETURNING text, ai_questions, answers, review"
    ), {"id": assignment_id, "answer": answer}).mappings().first()
    db.session.commit()
    return submission


def save_review(assignment_id, review):
    """Save the teacher's review, unless the work isn't finished or already has a review."""
    db.session.execute(text(
        "UPDATE submissions SET review = :review"
        " WHERE assignment_id = :id AND cardinality(answers) = 3 AND review IS NULL"
    ), {"id": assignment_id, "review": review})
    db.session.commit()
