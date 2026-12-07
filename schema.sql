DROP TABLE IF EXISTS submissions, assignments, users;

CREATE TABLE users (
    id integer PRIMARY KEY,
    username text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    is_teacher boolean NOT NULL
);

CREATE TABLE assignments (
    id integer PRIMARY KEY,
    title text NOT NULL,
    course text NOT NULL,
    task text NOT NULL,
    sample_answer text NOT NULL
);

CREATE TABLE submissions (
    assignment_id integer PRIMARY KEY REFERENCES assignments,
    text text NOT NULL,
    ai_questions text[],
    answers text[] NOT NULL DEFAULT '{}',
    review text
);
