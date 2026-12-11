-- PROTO-REFDATA — one-time administrator bootstrap (scripts/setup_admin.sh).
-- The only place this module uses a superuser, and only over a local Unix
-- socket. Creates two non-superuser roles and the dedicated throwaway database
-- and nothing else. Passwords arrive as psql variables and are never written
-- to the module. It never names, connects to or alters cyph_proto_math_vectors.
\set ON_ERROR_STOP on
DO $$ BEGIN
  IF inet_server_addr() IS NOT NULL THEN RAISE EXCEPTION 'bootstrap must use a local Unix socket'; END IF;
  IF current_database() = 'cyph_proto_math_vectors' THEN RAISE EXCEPTION 'refusing cyph_proto_math_vectors by name'; END IF;
END $$;
SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', r, p)
FROM (VALUES ('cyph_prd_owner', :'owner_password'), ('cyph_prd_runtime', :'runtime_password')) v(r, p)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v.r) \gexec
SELECT format('ALTER ROLE %I NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', r, p)
FROM (VALUES ('cyph_prd_owner', :'owner_password'), ('cyph_prd_runtime', :'runtime_password')) v(r, p) \gexec
SELECT 'CREATE DATABASE cyph_proto_refdata OWNER cyph_prd_owner'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyph_proto_refdata') \gexec
REVOKE ALL ON DATABASE cyph_proto_refdata FROM PUBLIC;
GRANT CONNECT ON DATABASE cyph_proto_refdata TO cyph_prd_owner;
GRANT CONNECT, TEMPORARY ON DATABASE cyph_proto_refdata TO cyph_prd_runtime;
