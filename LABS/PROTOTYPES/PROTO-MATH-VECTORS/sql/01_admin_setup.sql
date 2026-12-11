-- PROTO-MATH-VECTORS — one-time administrator bootstrap. THE ONLY place this
-- module connects to the postgres maintenance database, and only through the
-- local Unix socket as the postgres superuser (scripts/setup_admin.sh).
-- Creates this prototype's role and database and nothing else. The password
-- arrives as psql variable :pmv_password and is never written to the repository.
\set ON_ERROR_STOP on
DO $$ BEGIN
  IF inet_server_addr() IS NOT NULL THEN RAISE EXCEPTION 'bootstrap must use the local Unix socket'; END IF;
END $$;
SELECT format('CREATE ROLE cyph_pmv_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', :'pmv_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cyph_pmv_runtime') \gexec
SELECT format('ALTER ROLE cyph_pmv_runtime PASSWORD %L', :'pmv_password') \gexec
SELECT 'CREATE DATABASE cyph_proto_math_vectors OWNER cyph_pmv_runtime'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'cyph_proto_math_vectors') \gexec
REVOKE ALL ON DATABASE cyph_proto_math_vectors FROM PUBLIC;
GRANT CONNECT, TEMPORARY ON DATABASE cyph_proto_math_vectors TO cyph_pmv_runtime;
