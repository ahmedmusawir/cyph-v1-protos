#!/usr/bin/env bash
# PROTO-REFDATA pipeline commands. Every command runs the connection guard
# (endpoint, then server identity) before any database work, as the RUNTIME role.
#
#   pipeline.sh load SOURCE CALC_PERIOD FILE [--synthetic]
#   pipeline.sh check-updates SOURCE HTTP_STATUS BODY_FILE      (simulated response; no network)
#   pipeline.sh publish SOURCE CALC_PERIOD
#   pipeline.sh lookup SOURCE NDC DATE LAG_DAYS
#   pipeline.sh status
# SOURCE is FUL, AAC or WAC. AAC and WAC exist only as SYNTHETIC fixtures here
# and are refused without --synthetic.
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/guard.sh"
prd_guard runtime
HERE="$PRD_ROOT/scripts"
CMD="${1:-}"; shift || true
kv() { grep -E "^$1=" "$2" | head -1 | cut -d= -f2-; }
need_source() { case "$1" in FUL|AAC|WAC) ;; *) echo "unknown source '$1'" >&2; exit 2 ;; esac; }

case "$CMD" in
load)
  SOURCE="${1:?source}"; PERIOD="${2:?calc period}"; FILE="${3:?file}"; SYN=false
  [ "${4:-}" = "--synthetic" ] && SYN=true
  need_source "$SOURCE"
  PROFILE="$SOURCE"
  if [ "$SOURCE" != FUL ]; then
    [ "$SYN" = true ] || { echo "REFUSED: $SOURCE exists only as synthetic fixtures in this prototype; pass --synthetic" >&2; exit 2; }
    PROFILE="${SOURCE}_SYNTHETIC"
  fi
  [ -f "$FILE" ] || { echo "no such file $FILE" >&2; exit 2; }
  WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
  python3 -I "$HERE/validate_release.py" "$PROFILE" "$FILE" "$WORK" > "$WORK/summary"
  VALID="$(kv valid "$WORK/summary")"
  cd "$WORK"
  "${PRD_PSQL[@]}" -At -F'|' \
    -v source="$SOURCE" -v period="$PERIOD" -v syn="$SYN" -v fname="$(basename "$FILE")" \
    -v rsha="$(kv retrieval_sha256 "$WORK/summary")" -v csha="$(kv content_sha256 "$WORK/summary")" \
    -v bytes="$(kv byte_count "$WORK/summary")" -v nrows="$(kv row_count "$WORK/summary")" -v valid="$VALID" > "$WORK/out" <<'SQL'
BEGIN;
SELECT coalesce(stage_id::text, '') AS stage_id, decision FROM refdata.stage_open(:'source', :'period', :'syn'::boolean, :'fname', :'rsha',
       nullif(:'csha', ''), :'bytes'::bigint, nullif(:'nrows', '0')::integer, :'valid'::boolean) \gset
SELECT (:'decision' = 'STAGE_NEW') AS is_new, (:'decision' = 'REJECTED') AS is_rejected \gset
\if :is_new
  CREATE TEMP TABLE t_rows (line_no integer, ndc_raw text, ndc11 text, rate_raw text, unit text) ON COMMIT DROP;
  \copy t_rows from 'stage_rows.csv' csv
  INSERT INTO refdata.stage_row SELECT :'stage_id'::bigint, line_no, ndc_raw, ndc11, rate_raw, rate_raw::numeric, unit FROM t_rows;
\endif
\if :is_rejected
  CREATE TEMP TABLE t_reasons (level text, line_no integer, code text, detail text) ON COMMIT DROP;
  \copy t_reasons from 'reasons.csv' csv
  INSERT INTO refdata.stage_reason SELECT :'stage_id'::bigint, level, line_no, code, detail FROM t_reasons;
\endif
COMMIT;
SELECT 'decision=' || :'decision';
SELECT 'stage_id=' || :'stage_id';
SQL
  echo "LOAD source=$SOURCE calc_period=$PERIOD file=$(basename "$FILE") $(kv decision "$WORK/out" | sed 's/^/decision=/') stage_id=$(kv stage_id "$WORK/out") rows=$(kv row_count "$WORK/summary") retrieval_sha256=$(kv retrieval_sha256 "$WORK/summary") reasons=[$(kv reason_codes "$WORK/summary")]"
  ;;
check-updates)
  SOURCE="${1:?source}"; STATUS="${2:?http status}"; BODY="${3:?body file}"; need_source "$SOURCE"
  WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT
  python3 -I "$HERE/listing_check.py" "$SOURCE" "$STATUS" "$BODY" > "$WORK/summary"
  "${PRD_PSQL[@]}" -At -F'|' -v source="$SOURCE" -v status="$STATUS" -v readable="$(kv readable "$WORK/summary")" \
    -v lsha="$(kv listing_sha256 "$WORK/summary")" -v periods="$(kv periods "$WORK/summary")" -v dates="$(kv dates "$WORK/summary")" <<'SQL' | sed "s/^/CHECK source=$SOURCE http_status=$STATUS /"
SELECT 'outcome=' || outcome || ' message="' || message || '"'
  FROM refdata.process_update_check(:'source', :'status'::integer, :'readable'::boolean, :'lsha',
       CASE WHEN :'periods' = '' THEN '{}'::text[] ELSE string_to_array(:'periods', ',') END,
       CASE WHEN :'dates' = '' THEN '{}'::date[] ELSE string_to_array(:'dates', ',')::date[] END);
SQL
  ;;
publish)
  SOURCE="${1:?source}"; PERIOD="${2:?calc period}"; need_source "$SOURCE"
  "${PRD_PSQL[@]}" -At -v source="$SOURCE" -v period="$PERIOD" <<'SQL' | sed "s/^/PUBLISH source=$SOURCE calc_period=$PERIOD /"
SELECT count(*) = 1 AS has_stage, coalesce(max(stage_id), 0) AS sid FROM refdata.stage
 WHERE source_code = :'source' AND calc_period = :'period' AND status = 'STAGED' \gset
\if :has_stage
  BEGIN;
  SELECT coalesce(refdata.publish_release(:sid)::text, '') AS rid \gset
  COMMIT;
  SELECT CASE WHEN :'rid' = '' THEN 'result=STAYS_STAGED message="' || status_reason || '"'
              ELSE 'result=PUBLISHED release_id=' || :'rid' END FROM refdata.stage WHERE stage_id = :sid;
\else
  SELECT 'result=NOTHING_STAGED message="no staged release for this identity"';
\endif
SQL
  ;;
lookup)
  SOURCE="${1:-}"; NDC="${2:-}"; ON="${3:-}"; LAG="${4:-}"
  if ! [[ "$LAG" =~ ^-?[0-9]+$ ]]; then echo 'REJECTED,"lag rejected: implementation lag must be 0 to 30 whole days"'; exit 5; fi
  if ! [[ "$ON" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then echo 'REJECTED,"date rejected: use YYYY-MM-DD"'; exit 5; fi
  if OUT="$("${PRD_PSQL[@]}" --csv -t -v s="$SOURCE" -v n="$NDC" -v d="$ON" -v l="$LAG" 2>&1 <<'SQL'
SELECT outcome, message, marker, release_key, calc_period, publication_date, effective_date, retrieval_sha256,
       ndc11, ndc_raw, rate_raw, rate_dec, unit FROM refdata.lookup(:'s', :'n', :'d'::date, :'l'::integer);
SQL
  )"; then echo "$OUT"; else echo "REJECTED,\"$(echo "$OUT" | sed -n 's/.*ERROR:  //p' | head -1 | sed 's/"/""/g')\""; exit 5; fi
  ;;
status)
  "${PRD_PSQL[@]}" -P pager=off <<'SQL'
\echo published releases
SELECT release_id, release_key, CASE WHEN synthetic THEN 'SYNTHETIC' ELSE '' END AS marker, publication_date, effective_date,
       row_count, left(retrieval_sha256, 12) AS retrieval, (SELECT release_key FROM refdata.release p WHERE p.release_id = r.content_identical_to) AS identical_to
  FROM refdata.release r ORDER BY source_code, effective_date;
\echo staging
SELECT stage_id, source_code || ':' || calc_period AS identity, status, status_reason, publication_date FROM refdata.stage ORDER BY stage_id;
SQL
  ;;
*) sed -n '2,12p' "${BASH_SOURCE[0]}" >&2; exit 2 ;;
esac
