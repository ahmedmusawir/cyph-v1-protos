#!/usr/bin/env python3
"""TEST HARNESS ONLY: returns the dedicated database to EMPTY, installs the
schema and loads the synthetic fixtures (two pharmacies, their recipient
lists, the report identities). Runs as the owner role, never as the runtime
role. The guard verifies endpoint and identity first.

Usage: reset_schema.py [EXTRA_SQL_FILE]   (the extra file is used only by the planted-defect control)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pem import db  # noqa: E402

FIX = os.path.join(db.MODULE_ROOT, "fixtures")


def reset(extra_sql=None, out=print):
    owner = db.connect("owner", appname="pem-reset")
    owner.q("DROP SCHEMA IF EXISTS email CASCADE;")
    left = owner.one("select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace"
                     " where n.nspname not like 'pg\\_%' and n.nspname <> 'information_schema';")
    out("database %s emptied: %s user relations remain" % (db.DB_NAME, left))
    if left != "0":
        raise SystemExit("database is not empty")
    owner.run_file(os.path.join(db.MODULE_ROOT, "sql", "10_schema.sql"))
    owner.run_file(os.path.join(db.MODULE_ROOT, "sql", "20_functions.sql"))
    for table, name in (("pharmacy", "pharmacies.csv"), ("pharmacy_recipient", "recipients.csv"), ("report", "reports.csv")):
        with open(os.path.join(FIX, name), encoding="utf-8") as fh:
            owner.q("COPY email.%s FROM STDIN (FORMAT csv, HEADER);\n%s\\.\n" % (table, fh.read()))
    if extra_sql:
        owner.run_file(extra_sql)
        out("EXTRA SQL APPLIED (control only): " + os.path.basename(extra_sql))
    out("schema installed: " + owner.one(
        "select (select count(*) from email.pharmacy) || ' pharmacies, ' || (select count(*) from email.pharmacy_recipient) || ' listed recipients, '"
        " || (select count(*) from email.report) || ' reports, ' || (select count(*) from email.send) || ' sends, '"
        " || (select count(*) from email.send_history) || ' history rows, ' || (select count(*) from email.provider_event) || ' provider events';"))
    return owner


if __name__ == "__main__":
    reset(sys.argv[1] if len(sys.argv) > 1 else None)
