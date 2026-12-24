# Official legal texts (verification)

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

Every `legal_basis` entry in the checklist was checked against these two official texts on 11 December 2026
(see [review.md](review.md)). A new entry starts as `verified: false`. To repeat the check, save the PDFs in this folder:

| File name to save as | Official source |
|---|---|
| `dpdp_act_2023.pdf` | https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf (also India Code: https://www.indiacode.nic.in/bitstream/123456789/22037/2/a2023-22.pdf) |
| `dpdp_rules_2025.pdf` | https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf (G.S.R. 846(E), 13 Nov 2025) |

These links were taken from the Government's PIB explainer of 17 Nov 2025. The PDFs are ignored by git;
the repository links to them instead of copying them.

## How to verify an item

1. Run `dpdp-lens checklist --unverified`.
2. For each line, find the provision in the PDF and confirm that the item's question and criteria say what the
   provision says, no more and no less.
3. Fix the provision number or wording if needed, then set `verified: true` for that entry.
4. Note anything uncertain in the item's YAML as a comment, for the legal reviewer.
