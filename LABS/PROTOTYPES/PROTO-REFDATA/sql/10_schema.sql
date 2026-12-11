-- PROTO-REFDATA schema. Run by cyph_prd_owner in cyph_proto_refdata
-- (scripts/reset_schema.sh). The runtime role cyph_prd_runtime may read
-- everything and write staging. It has NO write privilege on the published
-- tables release and price (RW-1): they are written only by
-- refdata.publish_release, a SECURITY DEFINER function owned by cyph_prd_owner
-- (sql/20_functions.sql).
\set ON_ERROR_STOP on
CREATE SCHEMA refdata;
SET search_path = refdata;

CREATE TABLE source (
  source_code    text PRIMARY KEY CHECK (source_code ~ '^[A-Z]{3,8}$'),
  effective_rule text NOT NULL CHECK (effective_rule IN ('FIRST_OF_NEXT_MONTH', 'ON_PUBLICATION_DATE')),
  note           text NOT NULL
);
INSERT INTO source VALUES
 ('FUL', 'FIRST_OF_NEXT_MONTH', 'CMS: FUL values are effective on the first day of the month following the publication'),
 ('AAC', 'ON_PUBLICATION_DATE', 'SYNTHETIC FIXTURES ONLY in this prototype; the rule is a fixture assumption, not a fact about any real AAC list'),
 ('WAC', 'ON_PUBLICATION_DATE', 'SYNTHETIC FIXTURES ONLY in this prototype; the rule is a fixture assumption, not a fact about any real WAC feed');

-- ---------------------------------------------------------------- staging (mutable)
CREATE TABLE stage (
  stage_id                    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_code                 text NOT NULL REFERENCES source,
  calc_period                 text NOT NULL CHECK (calc_period ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  synthetic                   boolean NOT NULL,
  file_name                   text NOT NULL,
  retrieval_sha256            text NOT NULL CHECK (retrieval_sha256 ~ '^[0-9a-f]{64}$'),
  content_sha256              text CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
  byte_count                  bigint NOT NULL,
  row_count                   integer,
  status                      text NOT NULL CHECK (status IN ('STAGED', 'REJECTED', 'HELD_FOR_REVIEW', 'PUBLISHED')),
  status_reason               text NOT NULL,
  publication_date            date,
  publication_evidence_sha256 text CHECK (publication_evidence_sha256 ~ '^[0-9a-f]{64}$'),
  release_id                  bigint,
  staged_at                   timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Staging rows are deliberately unconstrained: the published tables carry the constraints.
CREATE TABLE stage_row (
  stage_id bigint NOT NULL REFERENCES stage,
  line_no  integer NOT NULL,
  ndc_raw  text, ndc11 text, rate_raw text, rate_dec numeric, unit text,
  PRIMARY KEY (stage_id, line_no)
);
CREATE TABLE stage_reason (
  stage_id bigint NOT NULL REFERENCES stage,
  level    text NOT NULL CHECK (level IN ('FILE', 'ROW')),
  line_no  integer,
  code     text NOT NULL,
  detail   text NOT NULL,
  CHECK ((level = 'ROW') = (line_no IS NOT NULL))
);

-- ---------------------------------------------------------------- published (append-only)
CREATE TABLE release (
  release_id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_code                 text NOT NULL REFERENCES source,
  calc_period                 text NOT NULL CHECK (calc_period ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  release_key                 text NOT NULL UNIQUE,
  synthetic                   boolean NOT NULL,
  publication_date            date NOT NULL,
  publication_evidence_sha256 text NOT NULL CHECK (publication_evidence_sha256 ~ '^[0-9a-f]{64}$'),
  effective_date              date NOT NULL,
  retrieval_sha256            text NOT NULL CHECK (retrieval_sha256 ~ '^[0-9a-f]{64}$'),
  content_sha256              text NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
  byte_count                  bigint NOT NULL,
  row_count                   integer NOT NULL CHECK (row_count > 0),
  file_name                   text NOT NULL,
  content_identical_to        bigint REFERENCES release,
  stage_id                    bigint NOT NULL REFERENCES stage,
  published_at                timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK (release_key = source_code || ':' || calc_period),
  CHECK (effective_date >= publication_date),
  UNIQUE (source_code, effective_date)
);
CREATE TABLE price (
  release_id bigint  NOT NULL REFERENCES release,
  line_no    integer NOT NULL,
  ndc_raw    text    NOT NULL,
  ndc11      text    NOT NULL CHECK (ndc11 ~ '^[0-9]{11}$'),
  rate_raw   text    NOT NULL CHECK (rate_raw ~ '^[0-9]+(\.[0-9]+)?$'),
  rate_dec   numeric NOT NULL,
  unit       text    NOT NULL CHECK (unit <> ''),
  PRIMARY KEY (release_id, ndc11),
  CHECK (ndc11 = replace(ndc_raw, '-', '')),
  CHECK (rate_dec = rate_raw::numeric)
);
CREATE TABLE audit (
  audit_id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  at               timestamptz NOT NULL DEFAULT clock_timestamp(),
  event            text NOT NULL CHECK (event IN ('STAGED', 'REJECTED', 'HELD_FOR_REVIEW', 'REPLAY_NO_CHANGE',
                     'REPLAY_ALREADY_STAGED', 'PUBLICATION_DATE_VERIFIED', 'PUBLISH_REFUSED_NO_PUBLICATION_DATE',
                     'PUBLISHED', 'CONTENT_IDENTICAL_TO_PREDECESSOR')),
  source_code      text NOT NULL,
  calc_period      text NOT NULL,
  stage_id         bigint,
  release_id       bigint,
  sha256_presented text,
  sha256_published text,
  detail           text NOT NULL
);
CREATE TABLE update_check (
  check_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  at             timestamptz NOT NULL DEFAULT clock_timestamp(),
  source_code    text NOT NULL REFERENCES source,
  http_status    integer NOT NULL,
  listing_sha256 text,
  outcome        text NOT NULL CHECK (outcome IN ('NEW_RELEASE_LISTED', 'NO_NEW_RELEASE', 'COULD_NOT_CHECK')),
  message        text NOT NULL
);

CREATE FUNCTION forbid_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'refdata.% is append-only: % is not allowed', TG_TABLE_NAME, TG_OP USING ERRCODE = 'restrict_violation';
END $$;
CREATE TRIGGER release_no_change   BEFORE UPDATE OR DELETE ON release      FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER price_no_change     BEFORE UPDATE OR DELETE ON price        FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER audit_no_change     BEFORE UPDATE OR DELETE ON audit        FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER check_no_change     BEFORE UPDATE OR DELETE ON update_check FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER release_no_truncate BEFORE TRUNCATE ON release      FOR EACH STATEMENT EXECUTE FUNCTION forbid_change();
CREATE TRIGGER price_no_truncate   BEFORE TRUNCATE ON price        FOR EACH STATEMENT EXECUTE FUNCTION forbid_change();
CREATE TRIGGER audit_no_truncate   BEFORE TRUNCATE ON audit        FOR EACH STATEMENT EXECUTE FUNCTION forbid_change();
CREATE TRIGGER check_no_truncate   BEFORE TRUNCATE ON update_check FOR EACH STATEMENT EXECUTE FUNCTION forbid_change();

-- ---------------------------------------------------------------- sealing (RW-1)
-- These triggers bind every role that can INSERT at all, the owner included.
-- price_sealed: a price row may be added only in the transaction that created
--   its release. The release row's xmin is compared with the current top-level
--   transaction id, so a publication must not run inside a savepoint or an
--   EXCEPTION block (it would be refused, which fails closed).
-- release_complete: checked at COMMIT for every new release row. The release
--   must hold exactly row_count price rows, have exactly one PUBLISHED audit
--   event, and be the release of a stage marked PUBLISHED. A release record
--   inserted on its own therefore cannot commit.
CREATE FUNCTION price_sealed() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM refdata.release r WHERE r.release_id = NEW.release_id AND r.xmin = pg_current_xact_id()::xid) THEN
    RAISE EXCEPTION 'refdata.price is sealed: release % was not created in this transaction', NEW.release_id
      USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER price_sealed BEFORE INSERT ON price FOR EACH ROW EXECUTE FUNCTION price_sealed();

CREATE FUNCTION release_complete() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE v_prices bigint; v_events bigint; v_stage bigint;
BEGIN
  SELECT count(*) INTO v_prices FROM refdata.price p WHERE p.release_id = NEW.release_id;
  SELECT count(*) INTO v_events FROM refdata.audit a WHERE a.release_id = NEW.release_id AND a.event = 'PUBLISHED';
  SELECT count(*) INTO v_stage FROM refdata.stage s WHERE s.stage_id = NEW.stage_id AND s.status = 'PUBLISHED' AND s.release_id = NEW.release_id;
  IF v_prices <> NEW.row_count OR v_events <> 1 OR v_stage <> 1 THEN
    RAISE EXCEPTION 'refdata.release % is incomplete at commit: % price rows for row_count %, % PUBLISHED audit events, % published stage',
      NEW.release_key, v_prices, NEW.row_count, v_events, v_stage USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER release_complete AFTER INSERT ON release DEFERRABLE INITIALLY DEFERRED
  FOR EACH ROW EXECUTE FUNCTION release_complete();

-- ---------------------------------------------------------------- privileges
REVOKE ALL ON SCHEMA refdata FROM PUBLIC;
GRANT USAGE ON SCHEMA refdata TO cyph_prd_runtime;
GRANT SELECT ON ALL TABLES IN SCHEMA refdata TO cyph_prd_runtime;
-- release and price: SELECT only. No INSERT, UPDATE, DELETE or TRUNCATE (RW-1).
GRANT INSERT ON audit, update_check TO cyph_prd_runtime;                     -- no UPDATE, DELETE or TRUNCATE
GRANT INSERT, UPDATE ON stage TO cyph_prd_runtime;
GRANT INSERT ON stage_row, stage_reason TO cyph_prd_runtime;
