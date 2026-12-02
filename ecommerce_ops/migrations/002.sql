CREATE TABLE scheduled_tasks (
  id TEXT PRIMARY KEY REFERENCES operation_tasks(id),
  kind TEXT NOT NULL,
  input TEXT NOT NULL,
  page_url TEXT NOT NULL,
  priority INTEGER NOT NULL,
  due REAL NOT NULL,
  period INTEGER NOT NULL,
  timeout INTEGER NOT NULL,
  max_attempts INTEGER NOT NULL,
  call_budget INTEGER NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0,
  state TEXT NOT NULL DEFAULT 'PENDING' CHECK(state IN (
    'PENDING','RUNNING','PAUSED','WAITING_FOR_HUMAN','SUCCEEDED','FAILED','CANCELLED','UNKNOWN')),
  checkpoint TEXT NOT NULL DEFAULT '',
  result TEXT NOT NULL DEFAULT '',
  verification TEXT NOT NULL DEFAULT 'UNKNOWN'
);
CREATE INDEX scheduled_due ON scheduled_tasks(state, due, priority);
CREATE TABLE scheduled_attempts (
  id INTEGER PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES scheduled_tasks(id),
  day TEXT NOT NULL,
  tokens INTEGER,
  state TEXT NOT NULL DEFAULT 'RUNNING',
  evidence TEXT NOT NULL DEFAULT ''
);
