import unittest

from ai import parse_questions


class ParseQuestionsTest(unittest.TestCase):
    def test_reads_three_questions(self):
        self.assertEqual(parse_questions('{"questions": [" a ", "b", "c"]}'), ["a", "b", "c"])

    def test_rejects_anything_else(self):
        for reply in ['{"questions": ["a", "b"]}', '{"questions": ["a", "b", " "]}', '["a", "b", "c"]', "Great work!"]:
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                parse_questions(reply)
