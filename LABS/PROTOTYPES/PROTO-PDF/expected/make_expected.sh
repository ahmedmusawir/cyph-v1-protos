#!/bin/sh
# Writes the expected results from the fixtures, BEFORE the generator runs.
#
# Method: POSIX shell, awk and sort only. No Python. It shares no code with the
# generator (Python) or with the checker (Python). Money is turned into whole
# cents by removing the decimal point from the text; no fraction is ever held.
#
# Rules applied here, from the contract:
#   difference = estimated minimum - recorded paid, in cents
#   all       every claim; a claim with no estimate is listed as NOT_PRICED
#   positive  difference > 0      negative  difference < 0
#   totals    priced claims in the selection only
#   order     fill date ascending, then claim ID ascending (byte order)
#   pages     12 rows on page 1, 22 rows on each later page; no rows = 1 page
#
# Usage: sh expected/make_expected.sh            (from the module root)
set -eu
LC_ALL=C; export LC_ALL
ROOT=$(cd "$(dirname "$0")/.." && pwd)
FIRST=12
LATER=22

for dir in "$ROOT"/fixtures/*/; do
  fx=$(basename "$dir")
  for filter in all positive negative; do
    rows="$ROOT/expected/$fx.$filter.rows.csv"
    summary="$ROOT/expected/$fx.$filter.summary.txt"
    # Step 1: cents, difference, selection. Output: date,id,paid,est,diff
    tail -n +2 "$dir/claims.csv" | awk -F, -v filter="$filter" '
      function cents(s,   t) {
        if (s !~ /^[0-9]+\.[0-9][0-9]$/) { print "BAD AMOUNT " s > "/dev/stderr"; exit 2 }
        t = s; sub(/\./, "", t); return t + 0
      }
      NF != 4 { print "BAD ROW " $0 > "/dev/stderr"; exit 2 }
      {
        paid = cents($3)
        if ($4 == "") { if (filter == "all") printf "%s,%s,%d,NOT_PRICED,NOT_PRICED\n", $2, $1, paid; next }
        est = cents($4); diff = est - paid
        if (filter == "all" || (filter == "positive" && diff > 0) || (filter == "negative" && diff < 0))
          printf "%s,%s,%d,%d,%d\n", $2, $1, paid, est, diff
      }' | sort -t, -k1,1 -k2,2 > "$rows.tmp"
    # Step 2: position and page for each row.
    awk -F, -v first="$FIRST" -v later="$LATER" '
      BEGIN { print "position,page,claim_id,fill_date,paid_cents,estimate_cents,difference_cents" }
      { page = (NR <= first) ? 1 : 2 + int((NR - first - 1) / later)
        printf "%d,%d,%s,%s,%s,%s,%s\n", NR, page, $2, $1, $3, $4, $5 }' "$rows.tmp" > "$rows"
    # Step 3: count and the three totals.
    unpriced=$(tail -n +2 "$dir/claims.csv" | awk -F, '$4 == "" { n++ } END { print n + 0 }')
    awk -F, -v fx="$fx" -v filter="$filter" -v unpriced="$unpriced" -v first="$FIRST" -v later="$LATER" '
      { n++; if ($4 != "NOT_PRICED") { priced++; paid += $3; est += $4; diff += $5 } }
      END {
        pages = (n <= first) ? 1 : 1 + int((n - first + later - 1) / later)
        printf "fixture=%s\nfilter=%s\nclaim_count=%d\npriced_in_selection=%d\n", fx, filter, n, priced
        printf "recorded_paid_cents=%d\nestimated_minimum_cents=%d\nnet_difference_cents=%d\n", paid, est, diff
        printf "unpriced_in_fixture=%d\npages=%d\n", unpriced, pages
      }' "$rows.tmp" > "$summary"
    rm -f "$rows.tmp"
  done
done
echo "expected results written for $(ls "$ROOT"/fixtures/*/claims.csv | wc -l) fixtures"
