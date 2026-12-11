-- PLANTED DEFECT (control 2). Not part of the product path.
-- Removes duplicate checking from the ledger: the three uniqueness constraints
-- go, and the lookup "is there already a record for this key?" always answers
-- no. Applied by scripts/control_planted_defects.py to a freshly installed
-- schema in the dedicated database; the next schema reset removes it.
\set ON_ERROR_STOP on
ALTER TABLE email.send DROP CONSTRAINT send_pair_key, DROP CONSTRAINT send_idem_key, DROP CONSTRAINT send_provider_message_key;
CREATE OR REPLACE FUNCTION email._find_send(p_report text, p_content_sha256 text, p_recipient_norm text) RETURNS bigint
LANGUAGE sql STABLE SET search_path = pg_catalog, pg_temp AS $$ SELECT NULL::bigint $$;
