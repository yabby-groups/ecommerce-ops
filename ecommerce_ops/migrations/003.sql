CREATE TABLE product_master (
  id TEXT PRIMARY KEY, sku TEXT NOT NULL UNIQUE, spu TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE platform_listings (
  product_id TEXT NOT NULL REFERENCES product_master(id), store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT, payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, updated TEXT NOT NULL,
  PRIMARY KEY(product_id,store_id), UNIQUE(store_id,external_id)
);
CREATE TABLE companies (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT NOT NULL, source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE leads (
  id TEXT PRIMARY KEY, company_id TEXT NOT NULL REFERENCES companies(id),
  stage TEXT NOT NULL DEFAULT 'new', source TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE lead_events (
  id INTEGER PRIMARY KEY, lead_id TEXT NOT NULL REFERENCES leads(id),
  stage TEXT NOT NULL, source TEXT NOT NULL, occurred TEXT NOT NULL
);
CREATE TABLE business_contacts (
  id TEXT PRIMARY KEY, company_id TEXT NOT NULL REFERENCES companies(id), channel TEXT NOT NULL,
  address TEXT NOT NULL, contact_authority TEXT NOT NULL, source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE inquiries (
  id TEXT PRIMARY KEY, lead_id TEXT NOT NULL REFERENCES leads(id), payload TEXT NOT NULL CHECK(json_valid(payload)),
  source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE rfqs (
  id TEXT PRIMARY KEY, inquiry_id TEXT NOT NULL REFERENCES inquiries(id), payload TEXT NOT NULL CHECK(json_valid(payload)),
  source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE quotations (
  id TEXT NOT NULL, version INTEGER NOT NULL CHECK(version > 0), inquiry_id TEXT NOT NULL REFERENCES inquiries(id),
  payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, created TEXT NOT NULL,
  PRIMARY KEY(id,version)
);
CREATE TABLE quotation_items (
  quote_id TEXT NOT NULL, version INTEGER NOT NULL, line INTEGER NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)), PRIMARY KEY(quote_id,version,line),
  FOREIGN KEY(quote_id,version) REFERENCES quotations(id,version)
);
CREATE TABLE followups (
  id TEXT PRIMARY KEY, lead_id TEXT NOT NULL REFERENCES leads(id), due TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE trade_orders (
  id TEXT PRIMARY KEY, quote_id TEXT NOT NULL, version INTEGER NOT NULL, payload TEXT NOT NULL CHECK(json_valid(payload)),
  source TEXT NOT NULL, observed_at TEXT NOT NULL, FOREIGN KEY(quote_id,version) REFERENCES quotations(id,version)
);
CREATE TABLE trade_documents (
  id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES trade_orders(id), kind TEXT NOT NULL,
  payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE shipments (
  id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES trade_orders(id), payload TEXT NOT NULL CHECK(json_valid(payload)),
  source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE suppliers (
  id TEXT PRIMARY KEY, company_id TEXT NOT NULL REFERENCES companies(id), payload TEXT NOT NULL CHECK(json_valid(payload)),
  source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE supplier_products (
  supplier_id TEXT NOT NULL REFERENCES suppliers(id), product_id TEXT NOT NULL REFERENCES product_master(id),
  payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, observed_at TEXT NOT NULL,
  PRIMARY KEY(supplier_id,product_id)
);
CREATE TABLE content_assets (
  id TEXT PRIMARY KEY, product_id TEXT REFERENCES product_master(id), payload TEXT NOT NULL CHECK(json_valid(payload)),
  source TEXT NOT NULL, observed_at TEXT NOT NULL
);
CREATE TABLE content_publications (
  id TEXT PRIMARY KEY, asset_id TEXT NOT NULL REFERENCES content_assets(id), store_id TEXT NOT NULL REFERENCES stores(id),
  external_id TEXT, payload TEXT NOT NULL CHECK(json_valid(payload)), source TEXT NOT NULL, observed_at TEXT NOT NULL,
  UNIQUE(store_id,external_id)
);
CREATE TABLE content_metrics (
  publication_id TEXT NOT NULL REFERENCES content_publications(id), metric TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL,
  definition TEXT NOT NULL, value TEXT NOT NULL, source TEXT NOT NULL, observed_at TEXT NOT NULL,
  PRIMARY KEY(publication_id,metric,start,end,definition)
);
CREATE TABLE capability_evidence (
  id INTEGER PRIMARY KEY, store_id TEXT NOT NULL REFERENCES stores(id), market TEXT NOT NULL, account_type TEXT NOT NULL,
  capability TEXT NOT NULL, operation TEXT NOT NULL, environment TEXT NOT NULL, state TEXT NOT NULL,
  observed_at TEXT NOT NULL, source TEXT NOT NULL, payload TEXT NOT NULL CHECK(json_valid(payload))
);
CREATE INDEX capability_scope ON capability_evidence(store_id, market, account_type, capability, operation, environment, observed_at);
ALTER TABLE scheduled_tasks ADD COLUMN market TEXT NOT NULL DEFAULT '';
ALTER TABLE scheduled_tasks ADD COLUMN account_type TEXT NOT NULL DEFAULT '';
