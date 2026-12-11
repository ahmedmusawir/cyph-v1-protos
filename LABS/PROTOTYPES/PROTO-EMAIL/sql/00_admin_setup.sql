-- PROTO-EMAIL — one-time administrator bootstrap (scripts/setup_admin.sh).
-- The only place this module uses a superuser, and only over a local Unix
-- socket. Creates two non-superuser roles and the dedicated throwaway database
-- and nothing else. Passwords arrive as psql variables and are never written
-- to the module. It never connects to or alters the #1 math database or the
-- #4 reference-data database; both are refused by name.
\set ON_ERROR_STOP on
DO $$ BEGIN
  IF inet_server_addr() IS NOT NULL THEN RAISE EXCEPTION 'bootstrap must use a local Unix socket'; END IF;
  IF current_database() IN ('cyph_proto_math_vectors', 'cyph_proto_refdata') THEN
    RAISE EXCEPTION 'refusing % by name', current_database(); END IF;
END $$;
SELECT format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', r, p)
FROM (VALUES ('cyph_pem_owner', :'owner_password'), ('cyph_pem_runtime', :'runtime_password')) v(r, p)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v.r) \gexec
SELECT format('ALTER ROLE %I NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', r, p)
FROM (VALUES ('cyph_pem_owner', :'owner_password'), ('cyph_pem_runtime', :'runtime_password')) v(r, p) \gexec
SELECT 'CREATE DATABASE cyph_proto_email OWNER cyph_pem_owner'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyph_proto_email') \gexec
REVOKE ALL ON DATABASE cyph_proto_email FROM PUBLIC;
GRANT CONNECT ON DATABASE cyph_proto_email TO cyph_pem_owner;
GRANT CONNECT ON DATABASE cyph_proto_email TO cyph_pem_runtime;
