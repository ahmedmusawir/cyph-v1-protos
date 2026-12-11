#!/usr/bin/env python3
"""SETUP ONLY: returns the dedicated database to EMPTY, installs the schema and
loads the two invented stores. This is the one step that runs as the owner
role, which is not subject to the read barrier. The suite's imports, checks
and grading never use it. The guard verifies endpoint and identity first.

It also makes the one check that only the owner can make: a second store with
an already used key-and-NPI pair is refused (L-15).

Usage: reset_schema.py [--live] [--sql-dir DIR]
  --live     the Part C database (cyph_proto_liberty_live); no invented stores are loaded
  --sql-dir  where 10_schema.sql and 20_functions.sql are read from (controls use a temporary copy)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from plb import db  # noqa: E402


def reset(live=False, sql_dir=None, out=print):
    sql_dir = sql_dir or os.path.join(db.MODULE_ROOT, "sql")
    owner = db.connect("owner", "plb-setup", live=live)
    owner.q("DROP SCHEMA IF EXISTS plb CASCADE;")
    left = owner.one("select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace"
                     " where n.nspname not like 'pg\\_%' and n.nspname <> 'information_schema';")
    out("database %s emptied: %s user relations remain" % (owner.database, left))
    if left != "0":
        raise SystemExit("database is not empty")
    owner.run_file(os.path.join(sql_dir, "10_schema.sql"))
    owner.run_file(os.path.join(sql_dir, "20_functions.sql"))
    if not live:
        with open(os.path.join(db.MODULE_ROOT, "fixtures", "stores.csv"), encoding="utf-8") as fh:
            owner.q("COPY plb.store FROM STDIN (FORMAT csv, HEADER);\n%s\\.\n" % fh.read())
        for label, sql in (("same pair again", "insert into plb.store select 3, 'x', customer_key, npi, 'r3' from plb.store where store_id = 1;"),
                           ("same NPI, another key", "insert into plb.store select 3, 'x', 'INVENTED-KEY-X', npi, 'r3' from plb.store where store_id = 1;"),
                           ("same key, another NPI", "insert into plb.store select 3, 'x', customer_key, '9000000037', 'r3' from plb.store where store_id = 1;")):
            try:
                owner.q(sql)
                out("SETUP-CHECK second store with %s: NOT REFUSED" % label)
                raise SystemExit("store configuration accepted a repeated pair")
            except db.DbError as e:
                out("SETUP-CHECK second store with %s: refused (%s)" % (label, e.sqlstate))
    out("schema installed: %s stores, %s runs, %s claims" % (
        owner.one("select count(*) from plb.store;"), owner.one("select count(*) from plb.import_run;"),
        owner.one("select count(*) from plb.claim;")))
    return owner


if __name__ == "__main__":
    a = sys.argv[1:]
    reset(live="--live" in a, sql_dir=a[a.index("--sql-dir") + 1] if "--sql-dir" in a else None)
