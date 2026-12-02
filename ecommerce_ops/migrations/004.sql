CREATE TABLE browser_login_checks (
  store_id TEXT NOT NULL REFERENCES stores(id),
  profile TEXT NOT NULL REFERENCES browser_profiles(id),
  entry TEXT NOT NULL,
  state TEXT NOT NULL CHECK(state IN ('LOGGED_IN','LOGIN_REQUIRED','VERIFICATION_REQUIRED','ACCESS_DENIED','UNKNOWN')),
  checked TEXT NOT NULL,
  permissions TEXT NOT NULL CHECK(json_valid(permissions)),
  tab TEXT NOT NULL,
  PRIMARY KEY(store_id, profile)
);
