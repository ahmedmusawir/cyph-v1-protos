#!/bin/sh
# Expected results of the isolation and privilege checks, written BEFORE they run.
# Shell only. One line per check: check id, expected result.
#   42501  the database refuses for lack of privilege
#   P0001  an import function refuses (the PLBnn code follows)
#   rows=N a read returns exactly N rows
# Own-store row counts are taken from the expected state after stage 48.
set -eu
LC_ALL=C; export LC_ALL
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=${1:-"$ROOT/expected"}
E="$OUT/stage_48"
n() { echo $(( $(wc -l < "$E/$1") - 1 )); }
{
  echo "check,expected"
  for me in A B; do
    [ "$me" = A ] && other=B || other=A
    r=$(echo "$me" | tr AB ab)
    # reads: own rows all visible, the other store's rows not at all (L-16)
    echo "read.$r.claim.count_all,rows=$(n $me.claims.csv)"
    echo "read.$r.claim_history.count_all,rows=$(n $me.history.csv)"
    echo "read.$r.import_run.count_all,rows=$(n $me.runs.csv)"
    echo "read.$r.rejected_row.count_all,rows=$(n $me.rejected.csv)"
    for t in claim claim_history import_run rejected_row; do
      echo "read.$r.$t.list_other_store,rows=0"
      echo "read.$r.$t.count_other_store,rows=0"
      echo "read.$r.$t.other_store_by_identifier,rows=0"
    done
    echo "read.$r.claim.shared_identifier_returns_own_row_only,rows=1"
    for t in store sim_clock; do echo "read.$r.$t.select,42501"; done
    # writes by a reader: every action on every table (L-16, L-17)
    for t in store sim_clock import_run claim claim_history rejected_row; do
      for a in insert update delete truncate; do echo "write.$r.$t.$a,42501"; done
    done
    for t in claim claim_history import_run rejected_row; do
      echo "write.$r.$t.insert_as_other_store,42501"
      echo "write.$r.$t.update_other_store,42501"
      echo "write.$r.$t.delete_other_store,42501"
    done
    echo "escape.$r.set_role_to_other_reader,42501"
    echo "escape.$r.set_role_to_owner,42501"
    echo "escape.$r.set_session_authorization,42501"
    echo "escape.$r.call_open_run,42501"
    echo "escape.$r.call_store_page,42501"
    echo "escape.$r.call_tick,42501"
  done
  # the importer: no table access of any kind (Addendum 01 Q4.3)
  for t in store sim_clock import_run claim claim_history rejected_row; do
    for a in select insert update delete truncate; do echo "write.importer.$t.$a,42501"; done
  done
  echo "escape.importer.call_my_store,42501"
  echo "escape.importer.call_tick,42501"
  echo "escape.importer.set_role_to_owner,42501"
  # the import functions: opening a run (Addendum 01 Q4.1)
  for c in key_A_with_npi_B key_B_with_npi_A unknown_key unknown_npi empty_pair; do echo "open.$c,P0001 PLB01"; done
  echo "open.no_run_record_added_by_refused_attempts,rows=0"
  # inside and around a run (Addendum 01 Q4.2 to Q4.4)
  for me in A B; do
    echo "run.$me.second_run_in_same_session,P0001 PLB03"
    echo "run.$me.store_page_from_another_session,P0001 PLB02"
    echo "run.$me.record_progress_from_another_session,P0001 PLB02"
    echo "run.$me.close_run_from_another_session,P0001 PLB02"
    echo "run.$me.progress_for_a_page_not_stored,P0001 PLB06"
    echo "run.$me.page_out_of_order,P0001 PLB04"
    echo "run.$me.store_page_on_other_stores_finished_run,P0001 PLB02"
    echo "run.$me.direct_update_of_run_store,42501"
    echo "run.$me.unknown_end_reason,P0001 PLB07"
    echo "run.$me.store_page_after_close,P0001 PLB02"
    echo "run.$me.store_page_on_a_refused_run,P0001 PLB02"
  done
} > "$OUT/isolation.csv"
echo "isolation expectations written: $(( $(wc -l < "$OUT/isolation.csv") - 1 )) checks"
