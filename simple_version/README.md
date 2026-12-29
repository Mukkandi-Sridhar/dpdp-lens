# Simple version

The main idea of DPDP-Lens in one small file. It needs only Python: no API key, no internet, no installation.

```bash
python3 simple_version/simple_check.py
```

| Step | Function | What it does |
|---|---|---|
| 1 | `split_policy` | Cuts the policy into paragraphs |
| 2 | `search` | Finds the best paragraph for a question |
| 3 | `SAMPLE_ANSWERS` | Stands in for the AI. **These answers are samples written by us** |
| 4 | `check_proof` | Checks that the quote is in the policy and is about the right topic |

## What the complete program adds

| Here | Complete program ([`src/dpdp_lens`](../src/dpdp_lens)) |
|---|---|
| 3 questions | 23 requirements, with the section of the law |
| Counts words | BM25 and embeddings, joined with Reciprocal Rank Fusion |
| Sample answers | Real answers from GPT-4o-mini |
| Quote must be the same | Small typing slips allowed, but never in numbers or words like "not" |
| 2 checks | 3 checks; the third finds rights given only to people in other countries |
| A test policy | Real policies from the web, saved with a SHA-256 fingerprint |
