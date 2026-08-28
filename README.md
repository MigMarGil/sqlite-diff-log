# sqlite-diff-log 📦

[![CI](https://github.com/MigMarGil/sqlite-diff-log/actions/workflows/ci.yml/badge.svg)](https://github.com/MigMarGil/sqlite-diff-log/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Zero-dependency, trigger-based audit logging for SQLite databases. Automatically tracks `INSERT`, `UPDATE`, and `DELETE` operations as structured JSON diffs.

## Why this exists

Existing ecosystem tools like `sqlite-utils` require running CLI commands out-of-band or manually managing diffs inside application code. `sqlite-diff-log` delegates diff generation to SQLite's C core using native triggers and `json_object()`.

- **Zero Runtime Dependencies:** Built strictly with standard Python libraries (`sqlite3`, `json`).
- **SQLi Protected:** Identifiers are quoted and verified against `sqlite_master`.
- **Litestream / Replication Friendly:** Audit logs live inside standard SQLite tables, making them fully compatible with replication tools.

## Limitations

- **Single-column primary keys only:** Tables must use a single primary key column (e.g., `id`). Composite primary keys are currently not supported.

## Architecture
+------------------+         SQL Operations         +--------------------+
|  Application     |  --------------------------->  | Target Table       |
+------------------+   (INSERT / UPDATE / DELETE)   +--------------------+
|
Native SQLite Triggers
v
+------------------+         JSON Diffs             +--------------------+
| Audit Reader API |  <---------------------------  | _audit_log Table   |
+------------------+                                +--------------------+
## Quick Start

### Installation

```bash
pip install .

##Usage
import sqlite3
from sqlite_diff_log import SQLiteDiffLog

conn = sqlite3.connect("app.db")
audit = SQLiteDiffLog(conn)

# Attach triggers to target table (defaults to pk_col="id")
audit.attach_to_table("users", pk_col="id")

# Standard SQL operations generate audit events automatically
with conn:
    conn.execute("UPDATE users SET role = 'admin' WHERE id = 42")

# Query structured diffs
diffs = audit.get_logs("users")
print(diffs[0]["old_data"])  # {'id': 42, 'role': 'user'}
print(diffs[0]["new_data"])  # {'id': 42, 'role': 'admin'}

##Running Tests
python -m unittest test_sqlite_diff_log.py

##Licence
MIT
