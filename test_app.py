import unittest
from unittest.mock import patch

from markupsafe import escape

import assignments
from app import CLOSING_MESSAGE, app, status
from data import ASSIGNMENTS
from db import db, init_db


def tearDownModule():
    """Reset the database so the app shows no test data, and close the pool's connections."""
    with app.app_context():
        init_db()
        db.engine.dispose()


def saved(assignment_id=1):
    """Return the assignment and its submission as saved in the database."""
    with app.app_context():
        return assignments.get(assignment_id)


def logged_in_client(username="student"):
    """Return a test client logged in as the test student, or as the given test user."""
    client = app.test_client()
    client.post("/login", data={"username": username, "password": "password"})
    return client


class DatabaseTest(unittest.TestCase):
    """Starts every test with the assignments and no submissions, as after flask init-db."""

    def setUp(self):
        with app.app_context():
            init_db()


class LoginTest(DatabaseTest):
    def test_pages_need_a_login(self):
        client = app.test_client()
        self.assertEqual(client.get("/").headers["Location"], "/login")
        response = client.post("/assignments/1/submit", data={"text": "My essay"})
        self.assertEqual(response.headers["Location"], "/login")
        self.assertIsNone(saved()["text"])
        self.assertEqual(client.get("/login").status_code, 200)
        with client.get("/static/styles.css") as response:
            self.assertEqual(response.status_code, 200)

    def test_logs_in_and_out(self):
        client = app.test_client()
        response = client.post("/login", data={"username": "teacher", "password": "password"})
        self.assertEqual(response.headers["Location"], "/")
        self.assertIn("SameSite=Lax", response.headers["Set-Cookie"])
        self.assertIn("Logged in as <strong>teacher</strong>", client.get("/").get_data(as_text=True))
        self.assertEqual(client.post("/logout").headers["Location"], "/login")
        self.assertEqual(client.get("/").headers["Location"], "/login")

    def test_refuses_a_wrong_username_or_password(self):
        client = app.test_client()
        for username, password in [("student", "wrong"), ("nobody", "password")]:
            response = client.post("/login", data={"username": username, "password": password})
            self.assertIn("Wrong username or password.", response.get_data(as_text=True))
            self.assertIn(f'value="{username}"', response.get_data(as_text=True))
        self.assertEqual(client.get("/").headers["Location"], "/login")


class HomeTest(DatabaseTest):
    def test_lists_every_assignment_with_a_link(self):
        html = logged_in_client().get("/").get_data(as_text=True)
        self.assertIn("<h1>Assignments</h1>", html)
        for assignment in ASSIGNMENTS:
            self.assertIn(assignment["title"], html)
            self.assertIn(f'href="/assignments/{assignment["id"]}"', html)

    def test_status_follows_the_submission(self):
        self.assertEqual(status({"text": None, "answers": None}), "Not submitted")
        self.assertEqual(status({"text": "essay", "answers": ["a"]}), "Reflection not answered")
        self.assertEqual(status({"text": "essay", "answers": ["a", "b", "c"], "review": None}), "Waiting for review")
        self.assertEqual(status({"text": "essay", "answers": ["a", "b", "c"], "review": "Good"}), "Reviewed")


class AssignmentPageTest(DatabaseTest):
    def test_shows_the_title_and_task(self):
        client = logged_in_client()
        for assignment in ASSIGNMENTS:
            html = client.get(f"/assignments/{assignment['id']}").get_data(as_text=True)
            self.assertIn(f"<h1>{assignment['title']}</h1>", html)
            self.assertIn(assignment["task"], html)

    def test_shows_the_submission_form(self):
        html = logged_in_client().get("/assignments/1").get_data(as_text=True)
        self.assertIn('action="/assignments/1/submit"', html)
        self.assertIn('name="text"', html)

    def test_sample_link_fills_in_the_answer(self):
        sample = str(escape(ASSIGNMENTS[0]["sample_answer"]))
        client = logged_in_client()
        self.assertNotIn(sample, client.get("/assignments/1").get_data(as_text=True))
        self.assertIn(sample, client.get("/assignments/1?sample_answer").get_data(as_text=True))

    def test_unknown_assignment_is_not_found(self):
        self.assertEqual(logged_in_client().get("/assignments/999").status_code, 404)


QUESTIONS = ["First question?", "Second question?", "Third question?"]


# The fake write_questions keeps the tests from calling the model.
@patch("app.write_questions", return_value=QUESTIONS)
class SubmitTest(DatabaseTest):
    def test_saves_the_text_and_shows_the_chat(self, write_questions):
        client = logged_in_client()
        response = client.post("/assignments/1/submit", data={"text": " My essay "})
        self.assertEqual(response.headers["Location"], "/assignments/1")
        self.assertEqual(saved()["text"], "My essay")
        write_questions.assert_not_called()
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn("My essay", html)
        self.assertIn('id="thinking"', html)
        self.assertIn("message-new", html)
        self.assertIn("<fieldset disabled>", html)

    def test_refuses_empty_text(self, _write_questions):
        response = logged_in_client().post("/assignments/1/submit", data={"text": "   "})
        self.assertIn('class="error"', response.get_data(as_text=True))
        self.assertIsNone(saved()["text"])

    def test_second_submission_changes_nothing(self, _write_questions):
        client = logged_in_client()
        client.post("/assignments/1/submit", data={"text": "First"})
        client.post("/assignments/1/submit", data={"text": "Second"})
        with app.app_context():
            assignments.save_submission(1, "Third")  # as if it got past the route's check
        self.assertEqual(saved()["text"], "First")


@patch("app.write_questions", return_value=QUESTIONS)
class QuestionsTest(DatabaseTest):
    def setUp(self):
        super().setUp()
        with app.app_context():
            assignments.save_submission(1, "My essay")

    def test_writes_the_questions_once(self, write_questions):
        client = logged_in_client()
        for _ in range(2):
            response = client.post("/assignments/1/questions")
            self.assertEqual(response.get_json(), {"question": QUESTIONS[0]})
        write_questions.assert_called_once_with(ASSIGNMENTS[0]["task"], "My essay")
        self.assertEqual(saved()["ai_questions"], QUESTIONS)
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn(QUESTIONS[0], html)
        self.assertNotIn(QUESTIONS[1], html)
        self.assertNotIn("message-new", html)

    def test_keeps_the_questions_saved_first(self, _write_questions):
        with app.app_context():
            assignments.save_questions(1, QUESTIONS)
            # like a second tab whose model finished later
            self.assertEqual(assignments.save_questions(1, ["A?", "B?", "C?"]), QUESTIONS)

    def test_model_failure_saves_nothing(self, write_questions):
        write_questions.side_effect = OSError("timed out")
        with self.assertLogs(app.logger, "ERROR"):
            response = logged_in_client().post("/assignments/1/questions")
        self.assertEqual(response.status_code, 500)
        self.assertIsNone(saved()["ai_questions"])

    def test_needs_a_submission(self, write_questions):
        response = logged_in_client().post("/assignments/2/questions")
        self.assertEqual(response.status_code, 404)
        write_questions.assert_not_called()


class AnswersTest(DatabaseTest):
    def setUp(self):
        super().setUp()
        with app.app_context():
            assignments.save_submission(1, "My essay")
            assignments.save_questions(1, QUESTIONS)

    def test_asks_the_questions_one_at_a_time(self):
        client = logged_in_client()
        response = client.post("/assignments/1/answers", data={"answer": " First answer "})
        self.assertEqual(response.get_json(), {"answer": "First answer", "reply": "2. Second question?", "answering": True})
        self.assertEqual(saved()["answers"], ["First answer"])
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn("2. Second question?", html)
        self.assertNotIn("Third question?", html)
        # A return visit shows the thread without animation.
        self.assertNotIn("message-new", html)

    def test_third_answer_ends_the_conversation(self):
        client = logged_in_client()
        for answer in ["First", "Second", "Third"]:
            response = client.post("/assignments/1/answers", data={"answer": answer})
        self.assertEqual(response.get_json(), {"answer": "Third", "reply": CLOSING_MESSAGE, "answering": False})
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn(str(escape(CLOSING_MESSAGE)), html)
        self.assertIn("<fieldset disabled>", html)
        self.assertIn("Waiting for review", client.get("/").get_data(as_text=True))

    def test_refuses_empty_answer(self):
        response = logged_in_client().post("/assignments/1/answers", data={"answer": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(saved()["answers"], [])

    def test_ignores_answers_while_no_question_waits(self):
        client = logged_in_client()
        with app.app_context():
            assignments.save_submission(2, "Essay without questions")
        response = client.post("/assignments/2/answers", data={"answer": "Too early"})
        self.assertEqual(response.status_code, 409)
        for answer in ["First", "Second", "Third", "Too late"]:
            response = client.post("/assignments/1/answers", data={"answer": answer})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(saved()["answers"], ["First", "Second", "Third"])


def finish(assignment_id):
    """Save a submission with all three questions answered."""
    with app.app_context():
        assignments.save_submission(assignment_id, "My essay")
        assignments.save_questions(assignment_id, QUESTIONS)
        for answer in ["First", "Second", "Third"]:
            assignments.save_answer(assignment_id, answer)


class TeacherTest(DatabaseTest):
    def test_lists_only_finished_work(self):
        client = logged_in_client("teacher")
        self.assertIn("Nothing to review yet.", client.get("/").get_data(as_text=True))
        finish(1)
        with app.app_context():
            assignments.save_submission(2, "Unfinished essay")
        html = client.get("/").get_data(as_text=True)
        self.assertIn("<h1>Reviews</h1>", html)
        self.assertIn(ASSIGNMENTS[0]["title"], html)
        self.assertNotIn(ASSIGNMENTS[1]["title"], html)
        self.assertIn("Waiting for review", html)

    def test_cannot_submit_or_answer(self):
        client = logged_in_client("teacher")
        with app.app_context():
            assignments.save_submission(2, "My essay")
            assignments.save_questions(2, QUESTIONS)
        self.assertEqual(client.post("/assignments/1/submit", data={"text": "Essay"}).status_code, 403)
        self.assertEqual(client.post("/assignments/2/questions").status_code, 403)
        self.assertEqual(client.post("/assignments/2/answers", data={"answer": "Answer"}).status_code, 403)
        self.assertIsNone(saved(1)["text"])
        self.assertEqual(saved(2)["answers"], [])

    def test_sees_the_thread_without_the_answer_box(self):
        finish(1)
        html = logged_in_client("teacher").get("/assignments/1").get_data(as_text=True)
        self.assertIn("Third", html)
        self.assertIn('<p class="sender">Student</p>', html)
        self.assertNotIn('<p class="sender">You</p>', html)
        self.assertNotIn('name="answer"', html)
        self.assertIn("Back to reviews", html)


class ReviewTest(DatabaseTest):
    def setUp(self):
        super().setUp()
        finish(1)

    def test_review_shows_in_both_threads(self):
        teacher = logged_in_client("teacher")
        response = teacher.post("/assignments/1/review", data={"review": " Nice work! "})
        self.assertEqual(response.headers["Location"], "/assignments/1")
        self.assertEqual(saved()["review"], "Nice work!")
        html = teacher.get("/assignments/1").get_data(as_text=True)
        self.assertIn("Nice work!", html)
        self.assertIn("<fieldset disabled>", html)
        self.assertIn("Reviewed", teacher.get("/").get_data(as_text=True))
        student = logged_in_client()
        html = student.get("/assignments/1").get_data(as_text=True)
        self.assertIn("message-teacher", html)
        self.assertIn("Nice work!", html)
        self.assertIn("Reviewed", student.get("/").get_data(as_text=True))

    def test_reviews_only_finished_work_once(self):
        teacher = logged_in_client("teacher")
        teacher.post("/assignments/1/review", data={"review": "First"})
        teacher.post("/assignments/1/review", data={"review": "Second"})
        self.assertEqual(saved()["review"], "First")
        with app.app_context():
            assignments.save_submission(2, "Unfinished essay")
        teacher.post("/assignments/2/review", data={"review": "Too early"})
        self.assertIsNone(saved(2)["review"])

    def test_refuses_empty_review(self):
        response = logged_in_client("teacher").post("/assignments/1/review", data={"review": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Write your review before sending.", response.get_data(as_text=True))
        self.assertIsNone(saved()["review"])

    def test_student_cannot_review(self):
        response = logged_in_client().post("/assignments/1/review", data={"review": "Great"})
        self.assertEqual(response.status_code, 403)
        self.assertIsNone(saved()["review"])
