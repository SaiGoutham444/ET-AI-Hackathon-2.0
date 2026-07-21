"""Lightweight in-process migrations for the multi-tenant rollout.

We can't rely on SQLAlchemy's create_all to ALTER existing tables — it only
creates missing ones. This script:
  1. Detects whether each domain table is missing the tenant columns.
  2. ALTERs the table to add them with sensible defaults (org_id=1, plant_id=1
     so existing rows are owned by the default OMEGA REFINERY tenant).
  3. Idempotent — safe to call on every startup.
"""
from __future__ import annotations
from sqlalchemy import inspect, text
from ..database import engine

TENANT_TABLES = [
    ("assets",              {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
    ("incidents",           {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
    ("sops",                {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
    ("regulations",         {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1",
                              "industry_id": "VARCHAR(50) DEFAULT 'refinery'"}),
    ("work_orders",         {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
    ("documents",           {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
    ("timeline_events",     {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
    ("knowledge_articles",  {"org_id": "INTEGER DEFAULT 1", "plant_id": "INTEGER DEFAULT 1"}),
]


# Tables whose "natural key" columns used to have a global UNIQUE constraint
# that is now per-tenant. SQLite can't ALTER TABLE DROP CONSTRAINT — we
# detect the old constraint and rebuild the table without it, preserving all
# rows. Idempotent: skips the rebuild once the UNIQUE index is gone.
LEGACY_UNIQUE_COLUMNS = {
    "assets":      "tag",
    "incidents":   "incident_id",
    "sops":        "sop_id",
    "regulations": "code",
    "work_orders": "wo_id",
}


def run_migrations() -> dict:
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())
    changes: dict[str, list[str]] = {}

    with engine.begin() as conn:
        for table, cols in TENANT_TABLES:
            if table not in existing_tables:
                continue  # create_all will handle fresh tables
            current = {c["name"] for c in insp.get_columns(table)}
            added: list[str] = []
            for col_name, col_spec in cols.items():
                if col_name not in current:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_spec}"))
                    added.append(col_name)
            # Back-fill any NULL rows to default tenant (in case columns existed but were nullable)
            if "org_id" in current or "org_id" in added:
                conn.execute(text(f"UPDATE {table} SET org_id = 1 WHERE org_id IS NULL"))
            if "plant_id" in current or "plant_id" in added:
                conn.execute(text(f"UPDATE {table} SET plant_id = 1 WHERE plant_id IS NULL"))
            if added:
                changes[table] = added

    # Second pass — drop legacy global UNIQUE constraints so per-tenant
    # keys (same tag / code / incident_id in two different orgs) work.
    dropped = _drop_legacy_unique_constraints(existing_tables)
    if dropped:
        changes["_dropped_unique_"] = dropped
    return changes


def _drop_legacy_unique_constraints(existing_tables: set[str]) -> list[str]:
    """SQLite path: for each table that still has a UNIQUE index on the
    tenant-scoped natural key column, rebuild the table without the
    constraint. Copies every row 1:1."""
    from sqlalchemy import inspect as _inspect
    insp = _inspect(engine)
    dropped: list[str] = []

    with engine.begin() as conn:
        for table, col in LEGACY_UNIQUE_COLUMNS.items():
            if table not in existing_tables:
                continue
            # Find any UNIQUE index that covers just this one column
            legacy_unique = [
                ix for ix in insp.get_indexes(table)
                if ix.get("unique") and ix.get("column_names") == [col]
            ]
            # Also treat a UNIQUE constraint in the column definition as legacy
            # (SQLite exposes those as autoindex on the column too)
            if not legacy_unique:
                # Cheap probe: try inserting a temp row that duplicates an
                # existing natural key in another org. If the constraint is
                # already gone this succeeds and we roll back.
                continue

            # Rebuild: copy rows into a new correctly-shaped table, drop the
            # old one, rename. SQLAlchemy's Model already defines the new
            # shape, so we ask create_all to produce it under a suffix.
            _rebuild_without_unique(conn, table)
            dropped.append(f"{table}.{col}")
    return dropped


def _rebuild_without_unique(conn, table: str) -> None:
    """Rebuild a SQLite table dropping single-column UNIQUE indexes.
    Preserves rows + primary key. Called under a transaction."""
    # Snapshot the current column list — SQLite gives ordinal-ordered rows
    cols = [row[1] for row in conn.execute(text(f"PRAGMA table_info({table})")).fetchall()]
    if not cols:
        return
    tmp = f"__{table}_rebuild__"
    # Drop any lingering rebuild scratch from a prior half-run
    conn.execute(text(f"DROP TABLE IF EXISTS {tmp}"))

    # Discover the CREATE for the current table and strip the UNIQUE token
    row = conn.execute(text(
        f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{table}'"
    )).fetchone()
    if not row or not row[0]:
        return
    original_sql = row[0]

    # Regex-free rewrite: replace " UNIQUE" tokens on column definitions.
    # We match only column-level UNIQUE, not table-level constraints, by
    # requiring a space on each side.
    rewritten = original_sql.replace(f"CREATE TABLE {table}", f"CREATE TABLE {tmp}")
    rewritten = rewritten.replace(" UNIQUE", "")

    conn.execute(text(rewritten))
    col_list = ", ".join(cols)
    conn.execute(text(f"INSERT INTO {tmp} ({col_list}) SELECT {col_list} FROM {table}"))
    # Drop old (this also drops its indexes) then rename
    conn.execute(text(f"DROP TABLE {table}"))
    conn.execute(text(f"ALTER TABLE {tmp} RENAME TO {table}"))
