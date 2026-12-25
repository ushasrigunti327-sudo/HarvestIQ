# HarvestIQ – Identity Data Quality Note

## 1. Audit Overview

The identity audit covers 2,476 transaction records across 12 monthly source files from December 2025 to November 2026.

The audit examines farmer and buyer party codes, party names, missing codes and identity inconsistencies.

## 2. Missing Party Codes

| Party Type | Total Transactions | Missing Party Codes |
|---|---:|---:|
| Farmer | 1,966 | 80 |
| Buyer | 510 | 21 |
| **Total** | **2,476** | **101** |

All 101 records with missing party codes have been identified for review. No party codes have been invented.

## 3. Identity Conflicts

| Party Type | Existing Codes | Distinct Names | Codes Linked to Multiple Names | Names Linked to Multiple Codes |
|---|---:|---:|---:|---:|
| Farmer | 415 | 111 | 15 | 101 |
| Buyer | 5 | 8 | 5 | 8 |

The detailed transaction-level conflict records are maintained in the private audit files.

## 4. Audit Files

The following detailed audit files are maintained under `data/private/`:

- `code_name_conflicts.csv`
- `name_code_conflicts.csv`
- `missing_party_codes.csv`
- `identity_conflict_summary.csv`
- `party_identity_audit_summary.csv`

These files contain confidential identity information and must not be shared publicly or committed to GitHub.

## 5. Resolution Status

As instructed by the client:

- Party codes associated with different names must remain separate.
- Conflicting identities must not be merged without verification.
- No artificial farmer or buyer master list will be created.
- Missing party codes will remain flagged for review.
- Provisional anonymised IDs must not be treated as verified identities.

## 6. Pending Confirmation

The client is checking with Muthu R (Godown In-charge) whether an official farmer or buyer register is maintained at the godown.

Identity conflicts and missing codes will remain unresolved until the client confirms whether an official register is available and provides further instructions.

## 7. Conclusion

The identity audit has identified 101 transactions with missing party codes and multiple code-name inconsistencies.

All identified issues are documented for review. No conflicting identities have been merged, and no missing party codes have been fabricated.

**Status: Identity verification pending client confirmation.**