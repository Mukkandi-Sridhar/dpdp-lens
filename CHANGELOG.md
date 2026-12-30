# Changelog

## 0.2.0 (30 December 2026)

**Added**
- Web page on your own computer: `dpdp-lens web` (check a policy, test a quote, open saved reports).
- Quick check without AI or a key: `dpdp-lens quick`.
- PDF policies, and clear messages for pages that cannot be read.
- `simple_version/`: the main idea in one small file.
- Label checker, baselines B0 to B2 and one command for the final results.

**Changed**
- One word alone is no longer accepted as proof. No saved verdict changed (0 of 2,645).

**Fixed**
- Pasted text with single line breaks lost its headings, and short lines could disappear.
- Pages in older encodings were read with broken letters.
- The command line ignored the spending limit and speed set in `.env`.

## 0.1.0 (24 December 2026)

- First public version: checklist of 23 requirements, hybrid search, three checks on every quote, report cards, and an audit
  of 115 policies.
