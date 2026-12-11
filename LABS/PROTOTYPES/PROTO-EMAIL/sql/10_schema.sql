-- PROTO-EMAIL — send ledger schema. Installed by scripts/reset_schema.py as
-- cyph_pem_owner into the dedicated database only.
--
-- The runtime role (cyph_pem_runtime) can read every table and can write to
-- NONE of them. Every legitimate write goes through a function in
-- 20_functions.sql. The state rules below are triggers and constraints: they
-- bind the functions and the owner role alike.
\set ON_ERROR_STOP on
CREATE SCHEMA email;
REVOKE ALL ON SCHEMA email FROM PUBLIC;
GRANT USAGE ON SCHEMA email TO cyph_pem_runtime;
SET search_path = email;

-- Prototype rule (contract v1.0): trim and lowercase.
CREATE FUNCTION normalize_recipient(a text) RETURNS text LANGUAGE sql IMMUTABLE
  AS $$ SELECT pg_catalog.lower(pg_catalog.btrim(a, E' \t\r\n')) $$;

-- Reserved test domains only (RFC 2606 / RFC 6761): example.com, example.net,
-- example.org and their subdomains, and any name under .test, .example or .invalid.
CREATE FUNCTION is_reserved_test_address(a text) RETURNS boolean LANGUAGE sql IMMUTABLE
  AS $$ SELECT a ~ '^[a-z0-9._%+-]+@(([a-z0-9-]+\.)*example\.(com|net|org)|([a-z0-9-]+\.)+(test|example|invalid))$' $$;

CREATE TABLE setting (
  name  text PRIMARY KEY,
  value bigint NOT NULL,
  note  text NOT NULL
);
INSERT INTO setting VALUES
  ('key_retention_seconds',   82800, 'How long THIS LEDGER lets a same-key retry reconcile an unresolved send: the provider window modelled by the simulator (86400 s) less a 3600 s margin'),
  ('temp_retry_bound',            3, 'Retries allowed after a confirmed temporary rejection'),
  ('temp_retry_delay_seconds',   60, 'Retry n is due n x this many seconds after the rejection'),
  ('claim_lease_seconds',       300, 'A claim older than this with no recorded outcome is an abandoned claim');

CREATE TABLE pharmacy (
  pharmacy_id  text PRIMARY KEY,
  name         text NOT NULL,
  from_address text NOT NULL CHECK (is_reserved_test_address(from_address)),
  reply_to     text NOT NULL UNIQUE CHECK (is_reserved_test_address(reply_to))
);

-- The recipients one pharmacy may send to. Two pharmacies may list the same address.
CREATE TABLE pharmacy_recipient (
  pharmacy_id    text NOT NULL REFERENCES pharmacy,
  recipient_norm text NOT NULL CHECK (recipient_norm = normalize_recipient(recipient_norm) AND is_reserved_test_address(recipient_norm)),
  PRIMARY KEY (pharmacy_id, recipient_norm)
);

CREATE TABLE report (
  report_id   text PRIMARY KEY,
  pharmacy_id text NOT NULL REFERENCES pharmacy
);

-- A report version is the SHA-256 of the report content. The content itself is never stored here.
CREATE TABLE report_version (
  report_id          text NOT NULL REFERENCES report,
  content_sha256     text NOT NULL CHECK (content_sha256 ~ '^[0-9a-f]{64}$'),
  version_no         int  NOT NULL,
  predecessor_sha256 text,
  registered_at      timestamptz NOT NULL,
  PRIMARY KEY (report_id, content_sha256),
  UNIQUE (report_id, version_no)
);

-- THE SEND LEDGER. One row per (report, report version, normalized recipient).
CREATE TABLE send (
  send_id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  pharmacy_id             text NOT NULL REFERENCES pharmacy,
  report_id               text NOT NULL,
  content_sha256          text NOT NULL,
  recipient_norm          text NOT NULL CHECK (recipient_norm = normalize_recipient(recipient_norm) AND is_reserved_test_address(recipient_norm)),
  recipient_as_requested  text NOT NULL,
  attempt_no              int  NOT NULL DEFAULT 1 CHECK (attempt_no = 1),   -- intentional resends are disabled (contract v1.0)
  predecessor_send_id     bigint REFERENCES send,
  delivery_mode           text NOT NULL CHECK (delivery_mode IN ('ATTACHMENT', 'LINK')),
  from_address            text NOT NULL,
  reply_to                text NOT NULL,
  subject                 text NOT NULL,
  rendered_sha256         text NOT NULL CHECK (rendered_sha256 ~ '^[0-9a-f]{64}$'),
  idempotency_key         text NOT NULL,
  created_at              timestamptz NOT NULL,
  state                   text NOT NULL DEFAULT 'PREPARED'
     CHECK (state IN ('PREPARED', 'CLAIMED', 'ACCEPTED', 'REJECTED', 'UNRESOLVED', 'DELIVERED', 'BOUNCED', 'COMPLAINED')),
  claimed_by              text,
  claimed_at              timestamptz,
  provider_calls          int NOT NULL DEFAULT 0,      -- provider calls this ledger knows it started
  key_first_used_at       timestamptz,
  temp_retry_count        int NOT NULL DEFAULT 0,
  next_retry_at           timestamptz,
  -- acceptance by the provider: its own fields, its own word
  acceptance_basis        text CHECK (acceptance_basis IN ('PROVIDER_RESPONSE', 'SAME_KEY_RETRY', 'STATUS_QUERY', 'HUMAN_DECISION')),
  acceptance_recorded_at  timestamptz,
  provider_message_id     text,
  reject_kind             text CHECK (reject_kind IN ('PERMANENT', 'TEMPORARY')),
  reject_reason           text,
  unresolved_reason       text,
  -- what the provider later reported about delivery: separate fields
  delivery_status         text CHECK (delivery_status IN ('DELIVERED', 'BOUNCED', 'COMPLAINED')),
  delivery_reported_at    timestamptz,
  FOREIGN KEY (report_id, content_sha256) REFERENCES report_version,
  CONSTRAINT send_pair_key UNIQUE (report_id, content_sha256, recipient_norm),
  CONSTRAINT send_idem_key UNIQUE (idempotency_key),
  CONSTRAINT send_provider_message_key UNIQUE (provider_message_id),
  CONSTRAINT send_accepted_fields CHECK (
    (state IN ('ACCEPTED', 'DELIVERED', 'BOUNCED', 'COMPLAINED'))
      = (acceptance_basis IS NOT NULL AND acceptance_recorded_at IS NOT NULL)
    AND (acceptance_basis IS NULL OR acceptance_basis = 'HUMAN_DECISION' OR provider_message_id IS NOT NULL)
    AND (acceptance_basis IS NOT NULL OR provider_message_id IS NULL)),
  CONSTRAINT send_rejected_fields CHECK ((state = 'REJECTED') = (reject_kind IS NOT NULL AND reject_reason IS NOT NULL AND reject_reason <> '')),
  CONSTRAINT send_unresolved_fields CHECK ((state = 'UNRESOLVED') = (unresolved_reason IS NOT NULL)),
  -- delivery needs provider evidence: a provider message identifier. A human decision has none.
  CONSTRAINT send_delivery_fields CHECK (
    (state IN ('DELIVERED', 'BOUNCED', 'COMPLAINED')) = (delivery_status IS NOT NULL)
    AND (delivery_status IS NULL OR (delivery_status = state AND delivery_reported_at IS NOT NULL AND provider_message_id IS NOT NULL)))
);

-- Outcome history. Append-only.
CREATE TABLE send_history (
  history_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  send_id    bigint NOT NULL REFERENCES send,
  seq        int NOT NULL,
  op         text NOT NULL,
  from_state text,
  to_state   text NOT NULL,
  actor      text NOT NULL,
  detail     text NOT NULL DEFAULT '',
  at         timestamptz NOT NULL,
  UNIQUE (send_id, seq)
);

-- Every delivery report received, including duplicates and reports for unknown messages. Append-only.
CREATE TABLE provider_event (
  event_seq           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  provider_event_id   text NOT NULL,
  provider_message_id text NOT NULL,
  event_type          text NOT NULL,
  occurred_at         timestamptz NOT NULL,
  received_at         timestamptz NOT NULL,
  disposition         text NOT NULL,   -- APPLIED | NOT_APPLIED:<why> | DUPLICATE | PENDING_LINK | LINKED_APPLIED | LINKED_NOT_APPLIED:<why>
  send_id             bigint REFERENCES send
);
CREATE INDEX provider_event_id_idx ON provider_event (provider_event_id);

-- ---------------------------------------------------------------------------
-- The transition matrix (contract v1.0, "State and recovery"). Every move not
-- listed is refused here, in the database.
CREATE FUNCTION send_guard() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
DECLARE
  fixed text[] := ARRAY['send_id', 'pharmacy_id', 'report_id', 'content_sha256', 'recipient_norm', 'recipient_as_requested',
                        'attempt_no', 'predecessor_send_id', 'delivery_mode', 'from_address', 'reply_to', 'subject',
                        'rendered_sha256', 'idempotency_key', 'created_at'];
  k text;
  allowed boolean;
BEGIN
  IF TG_OP = 'DELETE' THEN
    RAISE EXCEPTION 'LEDGER_APPEND_ONLY: a send record is never deleted' USING ERRCODE = 'restrict_violation';
  END IF;
  FOREACH k IN ARRAY fixed LOOP
    IF (to_jsonb(NEW) -> k) IS DISTINCT FROM (to_jsonb(OLD) -> k) THEN
      RAISE EXCEPTION 'IMMUTABLE_FIELD: % of a send record cannot change', k USING ERRCODE = 'restrict_violation';
    END IF;
  END LOOP;
  IF NEW.state = OLD.state THEN
    -- No move. Only the call counter and the first-use time of the key may change.
    IF (to_jsonb(NEW) - 'provider_calls' - 'key_first_used_at') IS DISTINCT FROM (to_jsonb(OLD) - 'provider_calls' - 'key_first_used_at')
       OR NEW.provider_calls < OLD.provider_calls
       OR (OLD.key_first_used_at IS NOT NULL AND NEW.key_first_used_at IS DISTINCT FROM OLD.key_first_used_at) THEN
      RAISE EXCEPTION 'FORBIDDEN_UPDATE: an outcome field cannot change without an allowed state move (state %)', OLD.state
        USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN NEW;
  END IF;
  allowed := CASE OLD.state
    WHEN 'PREPARED'   THEN NEW.state = 'CLAIMED'
    WHEN 'CLAIMED'    THEN NEW.state IN ('ACCEPTED', 'REJECTED', 'UNRESOLVED')
    WHEN 'REJECTED'   THEN NEW.state = 'CLAIMED'
    WHEN 'UNRESOLVED' THEN NEW.state IN ('ACCEPTED', 'REJECTED')
    WHEN 'ACCEPTED'   THEN NEW.state IN ('DELIVERED', 'BOUNCED', 'COMPLAINED')
    WHEN 'DELIVERED'  THEN NEW.state = 'COMPLAINED'
    ELSE false END;
  IF NOT allowed THEN
    RAISE EXCEPTION 'FORBIDDEN_TRANSITION: % -> % is not an allowed move', OLD.state, NEW.state USING ERRCODE = 'restrict_violation';
  END IF;
  IF OLD.state = 'REJECTED' THEN   -- REJECTED -> CLAIMED: confirmed temporary rejection, within the bound, original key
    IF OLD.reject_kind <> 'TEMPORARY' THEN
      RAISE EXCEPTION 'PERMANENT_REJECTION_FINAL: a permanent rejection is final' USING ERRCODE = 'restrict_violation';
    END IF;
    IF OLD.temp_retry_count >= (SELECT value FROM email.setting WHERE name = 'temp_retry_bound') THEN
      RAISE EXCEPTION 'RETRY_BOUND_REACHED: no retry is left for this send' USING ERRCODE = 'restrict_violation';
    END IF;
    IF NEW.temp_retry_count <> OLD.temp_retry_count + 1 THEN
      RAISE EXCEPTION 'RETRY_NOT_COUNTED: a retry must be counted' USING ERRCODE = 'restrict_violation';
    END IF;
  ELSIF NEW.temp_retry_count <> OLD.temp_retry_count THEN
    RAISE EXCEPTION 'FORBIDDEN_UPDATE: the retry count changes only on a retry' USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER send_guard BEFORE UPDATE OR DELETE ON send FOR EACH ROW EXECUTE FUNCTION send_guard();

CREATE FUNCTION append_only() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, pg_temp AS $$
BEGIN
  RAISE EXCEPTION 'LEDGER_APPEND_ONLY: % on email.% is refused', TG_OP, TG_TABLE_NAME USING ERRCODE = 'restrict_violation';
END $$;
CREATE TRIGGER send_history_append_only   BEFORE UPDATE OR DELETE ON send_history   FOR EACH ROW EXECUTE FUNCTION append_only();
CREATE TRIGGER provider_event_append_only BEFORE UPDATE OR DELETE ON provider_event FOR EACH ROW EXECUTE FUNCTION append_only();
CREATE TRIGGER send_no_truncate           BEFORE TRUNCATE ON send           FOR EACH STATEMENT EXECUTE FUNCTION append_only();
CREATE TRIGGER send_history_no_truncate   BEFORE TRUNCATE ON send_history   FOR EACH STATEMENT EXECUTE FUNCTION append_only();
CREATE TRIGGER provider_event_no_truncate BEFORE TRUNCATE ON provider_event FOR EACH STATEMENT EXECUTE FUNCTION append_only();

-- The runtime role reads. It writes nothing directly.
GRANT SELECT ON ALL TABLES IN SCHEMA email TO cyph_pem_runtime;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA email FROM PUBLIC;
