DROP TABLE IF EXISTS submissions, assignments;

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
    answers text[] NOT NULL DEFAULT '{}'
);
