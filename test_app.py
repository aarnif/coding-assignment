import unittest
from unittest.mock import patch

from markupsafe import escape

from app import CLOSING_MESSAGE, app, status
from data import ASSIGNMENTS


class HomeTest(unittest.TestCase):
    def test_lists_every_assignment_with_a_link(self):
        html = app.test_client().get("/").get_data(as_text=True)
        for assignment in ASSIGNMENTS:
            self.assertIn(assignment["title"], html)
            self.assertIn(f'href="/assignments/{assignment["id"]}"', html)

    def test_status_follows_the_submission(self):
        self.assertEqual(status(ASSIGNMENTS[0]), "Not submitted")
        self.assertEqual(status({"submission": {"text": "essay", "answers": ["a"]}}), "Reflection not answered")
        self.assertEqual(status({"submission": {"text": "essay", "answers": ["a", "b", "c"]}}), "Waiting for review")


class AssignmentPageTest(unittest.TestCase):
    def test_shows_the_title_and_task(self):
        for assignment in ASSIGNMENTS:
            html = app.test_client().get(f"/assignments/{assignment['id']}").get_data(as_text=True)
            self.assertIn(f"<h1>{assignment['title']}</h1>", html)
            self.assertIn(assignment["task"], html)

    def test_shows_the_submission_form(self):
        html = app.test_client().get("/assignments/1").get_data(as_text=True)
        self.assertIn('action="/assignments/1/submit"', html)
        self.assertIn('name="text"', html)

    def test_sample_link_fills_in_the_answer(self):
        sample = str(escape(ASSIGNMENTS[0]["sample_answer"]))
        client = app.test_client()
        self.assertNotIn(sample, client.get("/assignments/1").get_data(as_text=True))
        self.assertIn(sample, client.get("/assignments/1?sample_answer").get_data(as_text=True))

    def test_unknown_assignment_is_not_found(self):
        self.assertEqual(app.test_client().get("/assignments/999").status_code, 404)


QUESTIONS = ["First question?", "Second question?", "Third question?"]


# patch.dict puts the submission back after each test, and the fake
# write_questions keeps the tests from calling the model.
@patch.dict(ASSIGNMENTS[0]["submission"])
@patch("app.write_questions", return_value=QUESTIONS)
class SubmitTest(unittest.TestCase):
    def test_saves_the_text_and_shows_the_chat(self, write_questions):
        client = app.test_client()
        response = client.post("/assignments/1/submit", data={"text": " My essay "})
        self.assertEqual(response.headers["Location"], "/assignments/1")
        self.assertEqual(ASSIGNMENTS[0]["submission"]["text"], "My essay")
        write_questions.assert_not_called()
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn("My essay", html)
        self.assertIn('id="thinking"', html)
        self.assertIn("message-new", html)
        self.assertIn("<fieldset disabled>", html)

    def test_refuses_empty_text(self, write_questions):
        response = app.test_client().post("/assignments/1/submit", data={"text": "   "})
        self.assertIn('class="error"', response.get_data(as_text=True))
        self.assertIsNone(ASSIGNMENTS[0]["submission"]["text"])

    def test_second_submission_changes_nothing(self, write_questions):
        client = app.test_client()
        client.post("/assignments/1/submit", data={"text": "First"})
        client.post("/assignments/1/submit", data={"text": "Second"})
        self.assertEqual(ASSIGNMENTS[0]["submission"]["text"], "First")


@patch.dict(ASSIGNMENTS[0]["submission"], text="My essay")
@patch("app.write_questions", return_value=QUESTIONS)
class QuestionsTest(unittest.TestCase):
    def test_writes_the_questions_once(self, write_questions):
        client = app.test_client()
        for _ in range(2):
            response = client.post("/assignments/1/questions")
            self.assertEqual(response.get_json(), {"question": QUESTIONS[0]})
        write_questions.assert_called_once_with(ASSIGNMENTS[0]["task"], "My essay")
        self.assertEqual(ASSIGNMENTS[0]["submission"]["ai_questions"], QUESTIONS)
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn(QUESTIONS[0], html)
        self.assertNotIn(QUESTIONS[1], html)
        self.assertNotIn("message-new", html)

    def test_model_failure_saves_nothing(self, write_questions):
        write_questions.side_effect = OSError("timed out")
        with self.assertLogs(app.logger, "ERROR"):
            response = app.test_client().post("/assignments/1/questions")
        self.assertEqual(response.status_code, 500)
        self.assertIsNone(ASSIGNMENTS[0]["submission"]["ai_questions"])

    def test_needs_a_submission(self, write_questions):
        response = app.test_client().post("/assignments/2/questions")
        self.assertEqual(response.status_code, 404)
        write_questions.assert_not_called()


class AnswersTest(unittest.TestCase):
    def setUp(self):
        # Every test gets its own empty answers list, because saving an answer appends to it.
        patcher = patch.dict(ASSIGNMENTS[0]["submission"], text="My essay", ai_questions=QUESTIONS, answers=[])
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_asks_the_questions_one_at_a_time(self):
        client = app.test_client()
        response = client.post("/assignments/1/answers", data={"answer": " First answer "})
        self.assertEqual(response.get_json(), {"answer": "First answer", "reply": "2. Second question?", "answering": True})
        self.assertEqual(ASSIGNMENTS[0]["submission"]["answers"], ["First answer"])
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn("2. Second question?", html)
        self.assertNotIn("Third question?", html)
        # A return visit shows the thread without animation.
        self.assertNotIn("message-new", html)

    def test_third_answer_ends_the_conversation(self):
        client = app.test_client()
        for answer in ["First", "Second", "Third"]:
            response = client.post("/assignments/1/answers", data={"answer": answer})
        self.assertEqual(response.get_json(), {"answer": "Third", "reply": CLOSING_MESSAGE, "answering": False})
        html = client.get("/assignments/1").get_data(as_text=True)
        self.assertIn(str(escape(CLOSING_MESSAGE)), html)
        self.assertIn("<fieldset disabled>", html)
        self.assertEqual(status(ASSIGNMENTS[0]), "Waiting for review")

    def test_refuses_empty_answer(self):
        response = app.test_client().post("/assignments/1/answers", data={"answer": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ASSIGNMENTS[0]["submission"]["answers"], [])

    def test_ignores_answers_while_no_question_waits(self):
        client = app.test_client()
        with patch.dict(ASSIGNMENTS[0]["submission"], ai_questions=None):
            response = client.post("/assignments/1/answers", data={"answer": "Too early"})
            self.assertEqual(response.status_code, 409)
        for answer in ["First", "Second", "Third", "Too late"]:
            response = client.post("/assignments/1/answers", data={"answer": answer})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(ASSIGNMENTS[0]["submission"]["answers"], ["First", "Second", "Third"])
