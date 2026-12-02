CREATE TABLE browser_profiles (id TEXT PRIMARY KEY);
INSERT INTO browser_profiles VALUES ('default');
CREATE TABLE stores (
  id TEXT PRIMARY KEY, platform TEXT NOT NULL, external_id TEXT NOT NULL,
  profile TEXT NOT NULL REFERENCES browser_profiles(id),
  currency TEXT NOT NULL CHECK(length(currency)=3), timezone TEXT NOT NULL,
  UNIQUE(platform, external_id)
);
CREATE TABLE operation_tasks (
  id TEXT PRIMARY KEY, store_id TEXT NOT NULL REFERENCES stores(id),
  target TEXT NOT NULL, action TEXT NOT NULL,
  impact TEXT NOT NULL, level INTEGER NOT NULL CHECK(level BETWEEN 0 AND 3),
  state TEXT NOT NULL DEFAULT 'ready', checkpoint TEXT NOT NULL DEFAULT '',
  updated TEXT NOT NULL
);
CREATE TABLE operation_runs (
  id INTEGER PRIMARY KEY, task_id TEXT NOT NULL REFERENCES operation_tasks(id),
  started TEXT NOT NULL, finished TEXT, result TEXT
);
CREATE TABLE operation_events (
  id INTEGER PRIMARY KEY, task_id TEXT NOT NULL REFERENCES operation_tasks(id),
  occurred TEXT NOT NULL, event TEXT NOT NULL, evidence TEXT NOT NULL
);
CREATE TABLE approvals (
  task_id TEXT PRIMARY KEY REFERENCES operation_tasks(id), scope TEXT NOT NULL,
  approved_by TEXT NOT NULL, expires TEXT NOT NULL, consumed TEXT
);
CREATE TABLE tab_bindings (
  profile TEXT NOT NULL REFERENCES browser_profiles(id), target_id TEXT NOT NULL,
  task_id TEXT NOT NULL UNIQUE REFERENCES operation_tasks(id),
  PRIMARY KEY(profile, target_id)
);

CREATE TABLE products (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE product_assets (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE competitors (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE product_observations (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE inventory_snapshots (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE price_history (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE orders (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE customer_service_tasks (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE marketing_campaigns (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE advertising_metrics (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE daily_metrics (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE lessons_learned (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);

CREATE TABLE platform_capabilities (
  store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT NOT NULL, observed_at TEXT NOT NULL, source TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)),
  PRIMARY KEY(store_id, external_id)
);
