CREATE TABLE applications (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  company TEXT NOT NULL,
  name TEXT NOT NULL,
  phone TEXT NOT NULL,
  email TEXT NOT NULL,
  industry TEXT NOT NULL,
  wish_date TEXT NOT NULL,
  place TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  mail_state TEXT NOT NULL DEFAULT 'pending',
  admin_talk_state TEXT NOT NULL DEFAULT 'pending',
  customer_talk_state TEXT NOT NULL DEFAULT 'pending'
);
CREATE INDEX applications_created ON applications (created_at);
