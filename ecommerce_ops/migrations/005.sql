ALTER TABLE scheduled_attempts ADD COLUMN reserved_tokens INTEGER NOT NULL DEFAULT 0;
ALTER TABLE scheduled_tasks ADD COLUMN agent TEXT;
ALTER TABLE scheduled_tasks ADD COLUMN parent_id TEXT REFERENCES operation_tasks(id);
ALTER TABLE scheduled_tasks ADD COLUMN lease_until REAL;
CREATE TABLE agent_settings (
    id TEXT PRIMARY KEY,
    state TEXT NOT NULL DEFAULT 'enabled' CHECK(state IN ('enabled','disabled','paused')),
    model TEXT
);
CREATE TABLE task_dependencies (
    task_id TEXT NOT NULL REFERENCES scheduled_tasks(id),
    prerequisite TEXT NOT NULL REFERENCES scheduled_tasks(id),
    PRIMARY KEY(task_id, prerequisite),
    CHECK(task_id <> prerequisite)
);
CREATE INDEX task_prerequisite ON task_dependencies(prerequisite);
CREATE TABLE verified_experience (
    id INTEGER PRIMARY KEY,
    source_task TEXT NOT NULL REFERENCES scheduled_tasks(id),
    review_task TEXT NOT NULL REFERENCES scheduled_tasks(id),
    operation TEXT NOT NULL,
    correction TEXT NOT NULL,
    evidence TEXT NOT NULL,
    verified_at REAL NOT NULL,
    expires REAL NOT NULL,
    disabled INTEGER NOT NULL DEFAULT 0 CHECK(disabled IN (0,1)),
    UNIQUE(source_task, review_task, operation)
);
