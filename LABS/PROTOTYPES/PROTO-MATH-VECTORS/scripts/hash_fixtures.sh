#!/usr/bin/env bash
# Writes fixtures/FIXTURES_SHA256.txt. Run only when the fixture set is changed on
# purpose; every run verifies against this manifest and refuses a mismatch.
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum fixtures/cases.csv fixtures/expect.csv fixtures/half_even_controls.csv fixtures/pbm_probe_ref.csv > fixtures/FIXTURES_SHA256.txt
cat fixtures/FIXTURES_SHA256.txt
