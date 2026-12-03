import unittest

from markupsafe import escape

from app import app, status
from data import ASSIGNMENTS


class HomeTest(unittest.TestCase):
    def test_lists_every_assignment_with_a_link(self):
        html = app.test_client().get("/").get_data(as_text=True)
        for assignment in ASSIGNMENTS:
            self.assertIn(assignment["title"], html)
            self.assertIn(f'href="/assignments/{assignment["id"]}"', html)

    def test_status_follows_the_submission(self):
        self.assertEqual(status(ASSIGNMENTS[0]), "Not submitted")
        self.assertEqual(status({"submission": {"text": "essay", "answers": None}}), "Reflection not answered")
        self.assertEqual(status({"submission": {"text": "essay", "answers": ["a", "b", "c"]}}), "Grade pending")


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
