-- Reference schema. magic2/store.py creates it on first use.
-- No database contents are included in Git.
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS records (
    kind TEXT,
    id TEXT,
    body TEXT,
    PRIMARY KEY(kind, id)
);
CREATE TABLE IF NOT EXISTS revisions (
    id INTEGER PRIMARY KEY,
    kind TEXT,
    record_id TEXT,
    body TEXT,
    created REAL
);

-- kind=reconstruction stores the validated Reconstruction JSON plus source hash,
-- split and manual_unverified status. No new table or destructive migration.
