#!/usr/bin/env python3
"""The database guard, tested without connecting anywhere. Each case runs in a
child process, because a refusal ends the process (exit code 3)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [
    ("the prototype database by name", "db.name_check('cyph_proto_liberty', False)", 0),
    ("the live database, asked for as live", "db.name_check('cyph_proto_liberty_live', True)", 0),
    ("the live database, not asked for as live", "db.name_check('cyph_proto_liberty_live', False)", 3),
    ("the Part A database, asked for as live", "db.name_check('cyph_proto_liberty', True)", 3),
    ("cyph_proto_math_vectors", "db.name_check('cyph_proto_math_vectors', False)", 3),
    ("cyph_proto_refdata", "db.name_check('cyph_proto_refdata', False)", 3),
    ("cyph_proto_email", "db.name_check('cyph_proto_email', False)", 3),
    ("cyph_proto_email, asked for as live", "db.name_check('cyph_proto_email', True)", 3),
    ("the postgres maintenance database", "db.name_check('postgres', False)", 3),
    ("a product-like database name", "db.name_check('owedbook', False)", 3),
    ("Db() built for another database", "db.Db('importer', 't', database='postgres')", 3),
    ("Db() built for cyph_proto_email", "db.Db('importer', 't', database='cyph_proto_email')", 3),
    ("an unknown role class", "db.Db('superuser', 't')", 3),
    ("endpoint 127.0.0.1", "db.endpoint_check('127.0.0.1', '54350')", 0),
    ("endpoint localhost (a name)", "db.endpoint_check('localhost', '54350')", 3),
    ("endpoint ::1", "db.endpoint_check('::1', '54350')", 3),
    ("endpoint on the local network", "db.endpoint_check('192.168.1.10', '5432')", 3),
    ("endpoint a remote host name", "db.endpoint_check('db.example.com', '5432')", 3),
    ("endpoint a socket directory", "db.endpoint_check('/var/run/postgresql', '5432')", 3),
    ("endpoint port not a number", "db.endpoint_check('127.0.0.1', '5432; x')", 3),
    ("identity as expected", "db.identity_verdict('cyph_proto_liberty|cyph_plb_importer|cyph_plb_importer|f|f|127.0.0.1|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 0),
    ("identity: server says another database", "db.identity_verdict('postgres|cyph_plb_importer|cyph_plb_importer|f|f|127.0.0.1|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
    ("identity: server says cyph_proto_refdata", "db.identity_verdict('cyph_proto_refdata|cyph_plb_importer|cyph_plb_importer|f|f|127.0.0.1|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
    ("identity: the role is a superuser", "db.identity_verdict('cyph_proto_liberty|cyph_plb_importer|cyph_plb_importer|t|f|127.0.0.1|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
    ("identity: the role bypasses row security", "db.identity_verdict('cyph_proto_liberty|cyph_plb_importer|cyph_plb_importer|f|t|127.0.0.1|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
    ("identity: another role", "db.identity_verdict('cyph_proto_liberty|moose|moose|f|f|127.0.0.1|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
    ("identity: a non-local server address", "db.identity_verdict('cyph_proto_liberty|cyph_plb_importer|cyph_plb_importer|f|f|10.0.0.5|54350', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
    ("identity: another port", "db.identity_verdict('cyph_proto_liberty|cyph_plb_importer|cyph_plb_importer|f|f|127.0.0.1|5432', 'cyph_proto_liberty', 'cyph_plb_importer', '54350')", 3),
]
bad = 0
for label, code, want in CASES:
    p = subprocess.run([sys.executable, "-I", "-c", "import sys; sys.path.insert(0, %r); from plb import db; %s" % (HERE, code)],
                       capture_output=True, text=True, env={"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", "")})
    ok = p.returncode == want
    bad += not ok
    print("%-48s %-8s -> %s" % (label, "allowed" if p.returncode == 0 else "refused" if p.returncode == 3 else "error %d" % p.returncode, "PASS" if ok else "FAIL"))
print("DB-GUARD-SELFTEST: %s (%d cases)" % ("PASS" if not bad else "FAIL", len(CASES)))
sys.exit(1 if bad else 0)
