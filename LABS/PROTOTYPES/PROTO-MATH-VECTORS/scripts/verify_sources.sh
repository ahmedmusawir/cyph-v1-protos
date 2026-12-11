#!/usr/bin/env bash
# Verifies the preserved sources: bundle manifest, originals manifest (from the
# SOURCE_ORIGINALS directory), and the ledger hash fixed in CONTRACT §3.
set -euo pipefail
cd "$(dirname "$0")/../sources"
LEDGER_SHA=b3d2763f938f19cddf43d0bf4f60d3d76a420a8a6d6528afe2bfd19d02feeb19
CONTRACT_SHA=44e43dd86e61e2ce7c2cd60957f33cbe45e9674289c25ba072d46f8cf16c34be
echo "$LEDGER_SHA  PROTO-MATH-VECTORS_HANDOFF/00_INDEX_AND_DECISION_LEDGER.md" | sha256sum -c -
echo "$CONTRACT_SHA  CONTRACT_v1.0_AS_SUPPLIED.md" | sha256sum -c -
( cd PROTO-MATH-VECTORS_HANDOFF/SOURCE_ORIGINALS && sha256sum -c ../SOURCE_ORIGINALS_SHA256.txt )
( cd bundle && grep 'HANDOFF.zip' BUNDLE_SHA256.txt | sha256sum -c - )
grep -v 'HANDOFF.zip' bundle/BUNDLE_SHA256.txt | sha256sum -c -
sha256sum PROTO-MATH-VECTORS_HANDOFF/VERIFY/recompute_vectors_binary64.py
