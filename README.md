# Reflector

## Description

Generative AI can produce a polished essay, so a finished text alone no longer shows what a student has learned. Reflector is an app that helps students deepen their learning and understanding of the subject. It also helps the teacher see whether the student did the thinking themselves. A student submits written work, an AI model asks three questions about it, and the teacher reviews the work together with the answers. The AI only asks questions; the review stays with the teacher.

## Features

- The user can log in and out as a student or a teacher.
- The student sees a list of assignments on the home page, each with its status: Not submitted, Reflection not answered, Waiting for review or Reviewed.
- The student can read an assignment's task and submit their work.
- After submitting, the student answers three questions that the AI model asks about their own work, one at a time in a chat.
- The student can read the teacher's review in the same chat.
- The teacher sees a list of the students' finished submissions on the home page. A submission is finished when all three questions are answered.
- The teacher can read the submission, the questions and the answers in the chat, and send a review.

## Screenshots

- [Login page](docs/screenshots/login.png)
- [Student's home page](docs/screenshots/student-home.png)
- [Submission form](docs/screenshots/submission-form.png)
- [Questions and answers](docs/screenshots/student-chat.png)
- [Teacher's home page](docs/screenshots/teacher-home.png)
- [Teacher's review](docs/screenshots/teacher-review.png)

## Demo

The app runs at [https://reflector-ib4a.onrender.com](https://reflector-ib4a.onrender.com/).

Log in with one of the test users:

| Role    | Username  | Password   |
| ------- | --------- | ---------- |
| Student | `student` | `password` |
| Teacher | `teacher` | `password` |

## Local development

You need:

- Python 3 (developed with 3.14)
- Docker with Docker Compose (if you run the PostgreSQL database in Docker)
- An [OpenRouter](https://openrouter.ai) API key

1. Clone the repository:

   ```bash
   git clone https://github.com/aarnif/coding-assignment.git
   cd coding-assignment
   ```

2. Create a virtual environment and install the dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Start PostgreSQL in Docker:

   ```bash
   docker compose up -d
   ```

4. Create a `.env` file in the project root:

   ```bash
   DATABASE_URL=postgresql://postgres:mysecretpassword@localhost:5432/postgres
   SECRET_KEY=<a long random string>
   OPENROUTER_API_KEY=<your OpenRouter API key>
   MODEL=openrouter/free
   REASONING_EFFORT=none
   ```

   - `DATABASE_URL` above points to the Docker database. With your own PostgreSQL, use its URL instead.
   - `openrouter/free` lets OpenRouter pick one of its free models. You can replace it with another model.
   - `REASONING_EFFORT` can be `none`, `minimal`, `low`, `medium`, `high`, `xhigh` or `max`, depending on the model.

5. Create the tables and add the test users and assignments:

   ```bash
   flask init-db
   ```

   Running the command resets the database.

6. Start the app:

   ```bash
   flask run
   ```

### Tests

```bash
python3 -m unittest
```

The tests reset the database.

## Future features

The app is a minimal version, and its goal is to demonstrate the idea. For example, assignments and submissions aren't tied to user accounts, so all students share the same submissions. The AI model also asks only three questions, without follow-up questions or a deeper look at the student's work. Here are some features the app should have:

- Assignments connected to individual students and teachers
- Teachers creating and editing assignments in the app
- Students saving a draft of their submission before sending it
- Teachers editing their review after sending it
- Questions based on the student's previous answers
- Questions that refer to subjects outside the submission, such as the course's learning outcomes
