import unittest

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

    def test_unknown_assignment_is_not_found(self):
        self.assertEqual(app.test_client().get("/assignments/999").status_code, 404)
