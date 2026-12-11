-- PROTO-LIBERTY schema. Installed by the owner role into an EMPTY database.
-- Tables are reached two ways only:
--   readers  SELECT, and only rows of their own store (row-level security)
--   importer no table access at all; it calls the functions in 20_functions.sql
\set ON_ERROR_STOP on
CREATE SCHEMA plb;
REVOKE ALL ON SCHEMA plb FROM PUBLIC;

-- One row per pharmacy location. The key-and-NPI pair is held on OUR side (L-15).
CREATE TABLE plb.store (
  store_id     smallint PRIMARY KEY,
  label        text NOT NULL UNIQUE,
  customer_key text NOT NULL CHECK (customer_key <> ''),
  npi          text NOT NULL CHECK (npi ~ '^[0-9]{10}$'),
  reader_role  name NOT NULL UNIQUE,                 -- the database role that stands in for this store's users
  CONSTRAINT store_pair_unique UNIQUE (customer_key, npi),
  CONSTRAINT store_npi_unique  UNIQUE (npi),
  CONSTRAINT store_key_unique  UNIQUE (customer_key)
);

-- Simulated clock (L-23), one per store: every import function call for a store moves
-- that store's clock on by one second. The product would use the real time. Nothing
-- outside the functions can set it. One clock per store, so that a session working
-- for one store never holds a row another store's import needs (rework RW-1).
CREATE TABLE plb.sim_clock (
  store_id smallint PRIMARY KEY REFERENCES plb.store,
  ticks    bigint NOT NULL
);

-- One row per import run (L-13).
CREATE TABLE plb.import_run (
  run_id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  store_id          smallint NOT NULL REFERENCES plb.store,
  window_start      date NOT NULL,
  window_end        date NOT NULL,
  started_at        timestamptz NOT NULL,
  ended_at          timestamptz,
  start_page        integer NOT NULL CHECK (start_page >= 1),
  resumed_run       bigint REFERENCES plb.import_run,
  pages_stored      integer NOT NULL DEFAULT 0,
  last_stored_page  integer NOT NULL,                 -- highest page stored by this run (start_page - 1 if none)
  progress_page     integer NOT NULL,                 -- highest page recorded as done
  received          integer NOT NULL DEFAULT 0,
  inserted          integer NOT NULL DEFAULT 0,
  updated           integer NOT NULL DEFAULT 0,
  unchanged         integer NOT NULL DEFAULT 0,       -- includes rows older than what is stored (see stale)
  rejected          integer NOT NULL DEFAULT 0,
  stale             integer NOT NULL DEFAULT 0,       -- part of unchanged: rows whose marker is older than the stored one
  unknown_fields    jsonb NOT NULL DEFAULT '{}',      -- field name -> how many rows carried it; never a value
  reached_last_page boolean NOT NULL DEFAULT false,
  status            text NOT NULL CHECK (status IN ('running', 'succeeded', 'incomplete', 'refused_location')),
  end_reason        text,
  CONSTRAINT run_window_order CHECK (window_end >= window_start),
  CONSTRAINT run_count_identity CHECK (received = inserted + updated + unchanged + rejected),     -- L-9, enforced here
  CONSTRAINT run_stale_within_unchanged CHECK (stale <= unchanged),
  CONSTRAINT run_success_needs_last_page CHECK (status <> 'succeeded' OR (reached_last_page AND progress_page = last_stored_page)),  -- L-13
  CONSTRAINT run_progress_not_ahead CHECK (progress_page <= last_stored_page),                  -- progress never runs ahead of storage
  CONSTRAINT run_end_recorded CHECK ((status = 'running') = (ended_at IS NULL))
);

-- Which database session opened a run that is still open (rework RW-1). This row is the
-- ONLY thing that makes a run writable, and only by that session. It is written by
-- open_run after the store's key-and-NPI pair was presented, and removed when the run
-- ends. No role but the owner has any privilege on this table: a caller cannot read
-- it, write it or lock it. A session is named by its process number and the moment it
-- started, both taken from the server, never from the caller.
CREATE TABLE plb.run_session (
  run_id        bigint PRIMARY KEY REFERENCES plb.import_run,
  backend_pid   integer NOT NULL,
  backend_start timestamptz NOT NULL
);

-- The stored claim. Identity is store plus claim identifier (L-1). No delete path exists (L-8).
CREATE TABLE plb.claim (
  store_id     smallint NOT NULL REFERENCES plb.store,
  claim_id     text NOT NULL CHECK (claim_id <> '' AND char_length(claim_id) <= 64),   -- exactly as received (L-2); limit: our assumption
  fill_date    date NOT NULL,                                  -- a calendar date, no time, no zone (L-3)
  drug_code    text NOT NULL CHECK (drug_code <> '' AND char_length(drug_code) <= 32), -- text, leading zeros kept (L-3); limit: our assumption
  quantity     numeric NOT NULL CHECK (quantity >= 0),         -- exact decimal (L-3)
  paid_cents   bigint NOT NULL CHECK (paid_cents >= 0),        -- exact cents (L-3)
  last_changed timestamptz NOT NULL,                           -- the feed's last-changed marker (ASSUMED to exist)
  fingerprint  text NOT NULL,                                  -- over the five accepted fields
  first_run    bigint NOT NULL REFERENCES plb.import_run,
  last_run     bigint NOT NULL REFERENCES plb.import_run,      -- the run that last changed this row
  updated_at   timestamptz NOT NULL,
  PRIMARY KEY (store_id, claim_id)
);

-- The version a correction replaced (L-6).
CREATE TABLE plb.claim_history (
  history_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  store_id        smallint NOT NULL,
  claim_id        text NOT NULL,
  fill_date       date NOT NULL,
  drug_code       text NOT NULL,
  quantity        numeric NOT NULL,
  paid_cents      bigint NOT NULL,
  last_changed    timestamptz NOT NULL,
  fingerprint     text NOT NULL,
  stored_by_run   bigint NOT NULL REFERENCES plb.import_run,
  replaced_by_run bigint NOT NULL REFERENCES plb.import_run,
  replaced_at     timestamptz NOT NULL,
  FOREIGN KEY (store_id, claim_id) REFERENCES plb.claim
);

-- Rows that could not be stored (L-9). For a page refused for location: the reason only.
CREATE TABLE plb.rejected_row (
  reject_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_id     bigint NOT NULL REFERENCES plb.import_run,
  store_id   smallint NOT NULL REFERENCES plb.store,
  page_no    integer NOT NULL,
  row_no     integer NOT NULL,
  claim_id   text CHECK (char_length(claim_id) <= 64),   -- only when the row has one within the limit and its location is right
  reason     text NOT NULL,
  field_name text,              -- one of the named fields, never an unknown field
  raw_text   text CHECK (char_length(raw_text) <= 64)    -- the first 64 characters of the raw text of that named field
);

-- Which store the connected reader belongs to. session_user, so it cannot be changed with SET ROLE.
CREATE FUNCTION plb.my_store() RETURNS smallint
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = plb, pg_temp AS
$$ SELECT store_id FROM plb.store WHERE reader_role = session_user $$;
REVOKE ALL ON FUNCTION plb.my_store() FROM PUBLIC;

-- The read barrier (L-16): enforced by the database on all four tables.
ALTER TABLE plb.claim         ENABLE ROW LEVEL SECURITY;
ALTER TABLE plb.claim_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE plb.import_run    ENABLE ROW LEVEL SECURITY;
ALTER TABLE plb.rejected_row  ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_store ON plb.claim         FOR SELECT USING (store_id = plb.my_store());
CREATE POLICY own_store ON plb.claim_history FOR SELECT USING (store_id = plb.my_store());
CREATE POLICY own_store ON plb.import_run    FOR SELECT USING (store_id = plb.my_store());
CREATE POLICY own_store ON plb.rejected_row  FOR SELECT USING (store_id = plb.my_store());

GRANT USAGE ON SCHEMA plb TO cyph_plb_reader_a, cyph_plb_reader_b, cyph_plb_importer;
GRANT EXECUTE ON FUNCTION plb.my_store() TO cyph_plb_reader_a, cyph_plb_reader_b;
GRANT SELECT ON plb.claim, plb.claim_history, plb.import_run, plb.rejected_row TO cyph_plb_reader_a, cyph_plb_reader_b;
-- No reader may write. The importer has no privilege on any table. Nobody but the owner sees plb.store,
-- plb.sim_clock or plb.run_session.
