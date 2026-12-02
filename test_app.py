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
