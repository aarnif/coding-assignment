"""Ask a model for three questions about a student's submission."""

import json
import os

from dotenv import load_dotenv
from openrouter import OpenRouter

from prompts import SYSTEM_PROMPT, USER_PROMPT

load_dotenv()


QUESTIONS_SCHEMA = {
    "type": "object",
    "properties": {"questions": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3}},
    "required": ["questions"],
}


def parse_questions(reply):
    """Return the three questions in the model's JSON reply, or raise ValueError."""
    data = json.loads(reply)
    questions = data.get("questions") if isinstance(data, dict) else None
    if not (
        isinstance(questions, list)
        and len(questions) == 3
        and all(isinstance(question, str) and question.strip() for question in questions)
    ):
        raise ValueError(f"Expected three questions, got: {reply}")
    return [question.strip() for question in questions]


def write_questions(task, submission):
    """Return the model's three questions about the submission."""
    with OpenRouter(api_key=os.getenv("OPENROUTER_API_KEY"),
                    server_url=os.getenv("SERVER_URL")) as client:
        response = client.chat.send(
            model=os.getenv("MODEL"),
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": USER_PROMPT.format(
                    task=task, submission=submission)},
            ],
            response_format={"type": "json_schema", "json_schema": {
                "name": "questions", "schema": QUESTIONS_SCHEMA}},
            reasoning_effort=os.getenv("REASONING_EFFORT"),
            timeout_ms=60_000,
            retries=None,  # the client would otherwise retry for up to an hour
        )
    return parse_questions(response.choices[0].message.content)
