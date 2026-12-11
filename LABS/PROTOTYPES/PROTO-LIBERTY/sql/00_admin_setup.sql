-- PROTO-LIBERTY: one-time administrator bootstrap (scripts/setup_admin.sh).
-- The only place this module uses the server's superuser, and only over a local
-- Unix socket. It creates four non-superuser roles and two dedicated databases
-- and nothing else. Passwords arrive as psql variables and are never written to
-- the module. The three other prototype databases are refused by name.
--   cyph_plb_owner      owns the schema; used for installing it and nothing else
--   cyph_plb_importer   the importer; can only call the import functions
--   cyph_plb_reader_a   stands in for store A's signed-in users; read-only, own store
--   cyph_plb_reader_b   the same for store B
--   cyph_proto_liberty        Part A (invented data)
--   cyph_proto_liberty_live   Part C only (Addendum 02 section 6)
\set ON_ERROR_STOP on
DO $$ BEGIN
  IF inet_server_addr() IS NOT NULL THEN RAISE EXCEPTION 'bootstrap must use a local Unix socket'; END IF;
  IF current_database() IN ('cyph_proto_math_vectors', 'cyph_proto_refdata', 'cyph_proto_email') THEN
    RAISE EXCEPTION 'refusing % by name', current_database(); END IF;
  IF EXISTS (SELECT 1 FROM pg_database WHERE datname IN ('cyph_proto_math_vectors', 'cyph_proto_refdata', 'cyph_proto_email')) THEN
    RAISE EXCEPTION 'this server holds another prototype database; use a server of its own'; END IF;
END $$;
SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', r, p)
FROM (VALUES ('cyph_plb_owner', :'pw_owner'), ('cyph_plb_importer', :'pw_importer'),
             ('cyph_plb_reader_a', :'pw_reader_a'), ('cyph_plb_reader_b', :'pw_reader_b')) v(r, p)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v.r) \gexec
SELECT format('ALTER ROLE %I NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', r, p)
FROM (VALUES ('cyph_plb_owner', :'pw_owner'), ('cyph_plb_importer', :'pw_importer'),
             ('cyph_plb_reader_a', :'pw_reader_a'), ('cyph_plb_reader_b', :'pw_reader_b')) v(r, p) \gexec
SELECT format('CREATE DATABASE %I OWNER cyph_plb_owner', d) FROM (VALUES ('cyph_proto_liberty'), ('cyph_proto_liberty_live')) v(d)
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = v.d) \gexec
REVOKE ALL ON DATABASE cyph_proto_liberty FROM PUBLIC;
REVOKE ALL ON DATABASE cyph_proto_liberty_live FROM PUBLIC;
GRANT CONNECT ON DATABASE cyph_proto_liberty, cyph_proto_liberty_live TO cyph_plb_owner, cyph_plb_importer, cyph_plb_reader_a, cyph_plb_reader_b;
-- Rework RW-1: a run belongs to the database session that opened it. The import functions run as
-- the owner and must be able to see when an importer session started. PostgreSQL shows that only
-- to a member of the session's role, so the owner is made a member of the importer role. The
-- importer role has no table privilege, so this gives the owner nothing else.
GRANT cyph_plb_importer TO cyph_plb_owner;
