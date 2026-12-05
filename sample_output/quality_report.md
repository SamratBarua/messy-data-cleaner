# Data quality report: service_requests_raw.csv

## Summary

| Measure | Count |
| --- | ---: |
| Rows read | 63 |
| Exact duplicate rows removed | 2 |
| Duplicate keys merged (kept latest) | 1 |
| Rows out | 60 |
| Clean rows | 53 |
| Rows flagged for review | 7 |

## Changes by column

| Column | Cells standardized | Blank before | Blank after |
| --- | ---: | ---: | ---: |
| request_id | 0 | 0 | 0 |
| requester_name | 12 | 0 | 1 |
| email | 13 | 0 | 0 |
| phone | 33 | 17 | 17 |
| request_type | 36 | 0 | 0 |
| date_opened | 41 | 0 | 0 |
| state | 33 | 0 | 0 |
| zip | 4 | 0 | 0 |
| status | 58 | 0 | 0 |
| est_cost | 48 | 12 | 12 |

## Issues needing review

| Issue | Rows |
| --- | ---: |
| email: invalid email | 1 |
| status: unknown status | 1 |
| est_cost: amount has words in it | 1 |
| date_opened: unrecognized date | 1 |
| state: unknown state | 1 |
| phone: phone does not have 10 digits | 1 |
| requester_name: missing name | 1 |

Rows with issues are kept, not deleted: see `needs_review.csv`, where the `issues` column says what to fix.
