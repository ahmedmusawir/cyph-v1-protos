# PROTO-FUL-API independent live replay

7 December 2026 · RW-1, RW-2

## RW-1 · Monthly exports

All six GETs returned HTTP 200 with content type `text/csv; charset=utf-8`. Row counts exclude the header. March through July matched the supplied Engineer SHA-256 hashes, so the matching files have the same row counts.

| Month | GET time (UTC) | Bytes | Rows | SHA-256 | Engineer comparison |
|---|---|---:|---:|---|---|
| 3 | 05:44:37 | 2,021,577 | 19,687 | `d9a9bbdb4edcb4e242b17fee04a12bdae008761483f8246ebb02d8a199189fef` | MATCH |
| 4 | 05:44:42 | 2,026,679 | 19,728 | `b0f6711f54685a45ee9e4291ba51e099bf35d739308aeef40d2ebfb9579a41c4` | MATCH |
| 5 | 05:44:50 | 1,991,257 | 19,385 | `f2f510e932c0edb3a3f54a69e570d1e53730f19a0c0e792e34f656fc570a2b8d` | MATCH |
| 6 | 05:44:57 | 1,854,869 | 18,942 | `71e7836427d102a379fd8a75a1c6120f9e016d38e2ebac339d7cac05e6962424` | MATCH |
| 7 | 05:45:01 | 1,879,005 | 19,196 | `eeee9bca186565bf75c9f585c564875799a731f604a6d295f497d7504dc36987` | MATCH |
| 8 | 05:45:06 | 1,879,236 | 19,196 | `ba66a0cefeee8687392a2800261857882ddad7d7a50d2a98f36978464d3be8c9` | QF-2 |

### QF-2 · August versus July

August has 19,196 rows. 18,406 NDCs appear in both months, 790 only in July, and 790 only in August. Among the shared NDCs, 18,369 have different ACA FUL values when compared as decimals. **August is not a copy of July.**

## RW-2 · Site terms

**NOT FOUND** within the allowed hosts. The data portal footer lists a CMS Privacy Policy on `www.cms.gov`, outside the host allowlist. No terms page was obtained for the ZIP.

Links tried

- 05:45:29 UTC, HTTP 200. [Data portal homepage](https://data.medicaid.gov/)
- 05:46:07 UTC, HTTP 403. [Medicaid.gov homepage](https://www.medicaid.gov/)
- 05:46:33 UTC, HTTP 403. [Enrollment snapshot linked in the portal metadata](https://www.medicaid.gov/medicaid-and-chip-eligibility-operations-and-enrollment-snapshot)
- 05:47:03 UTC, HTTP 403. [Medicaid.gov homepage retry](https://www.medicaid.gov/)
- 05:47:12 UTC, HTTP 404. [Canonical page URL in the portal homepage metadata](https://data.medicaid.gov/Enrollment/2019-12-Preliminary-applications-eligibility-deter/xd6e-bwuk/data)

Total public HTTPS GETs **11** (5 for RW-2). Response bodies totaled **11,679,897 bytes**.
