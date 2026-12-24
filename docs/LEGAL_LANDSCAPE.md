# DPDP Act vs global privacy laws, and existing tools

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

A short background study. It is not legal advice: foreign-law entries are simplified, and DPDP section numbers
are still being verified against the Gazette (see [CHECKLIST.md](CHECKLIST.md) for the requirements DPDP-Lens checks).

## 1. Comparison with other major laws

| Feature | India: DPDP Act 2023 | EU: GDPR (2018) | California: CCPA/CPRA | China: PIPL (2021) |
|---|---|---|---|---|
| Lawful grounds | Consent + listed legitimate uses | Six bases incl. contract, legitimate interests | Mainly notice and opt-out | Consent + other listed bases |
| Sensitive data category | **None** | Yes | Yes | Yes, separate consent |
| Child age | **Under 18**, parental consent | 16 (states may lower to 13) | Opt-in for sale/sharing under 16; parent under 13 | Under 14, parental consent |
| Access, correction, deletion | Yes | Yes | Yes | Yes |
| Data portability | **No** | Yes | Yes | Yes |
| Object / restrict processing | **No** (only withdraw consent) | Yes | Opt-out of sale/sharing; limit sensitive use | Yes |
| Automated decisions | **No specific right** | Yes | Addressed by recent CPPA regulations | Explanation and refusal |
| Nominate another person | **Yes (unique)** | No | No | Next-of-kin rights after death |
| Breach notification | Board and **every** affected person | Authority within 72 h if risky; people if high risk | Separate state breach law | Authority and people |
| DPO | Only Significant Data Fiduciaries | Required in listed cases | Not required | Above volume thresholds |
| Cross-border | Open, except restricted countries | Adequacy or safeguards | No general limit | Assessment / certification / contract |
| Maximum fine | Fixed, up to ₹250 crore | €20 m or 4% of global turnover | Per violation (about $2,500; $7,500 intentional) | RMB 50 m or 5% of turnover |
| Compensation to users | **No** | Yes, through courts | Private action for breaches | Yes |
| Consent Managers | **Yes (unique)** | No | No | No |

## 2. Rights Indian users do not have

| Missing in DPDP | Meaning | Exists in |
|---|---|---|
| Data portability | No right to a machine-readable copy to move to another service | GDPR, CCPA, PIPL |
| Object / restrict | Cannot object to "legitimate use" processing or pause it | GDPR, PIPL |
| Automated decisions | No right to human review or explanation of algorithmic decisions | GDPR, PIPL |
| Sensitive data | Health or biometric data gets no extra protection | GDPR, CCPA, PIPL |
| Compensation | The Board fines companies; users get no compensation under the Act | GDPR, PIPL; CCPA (breaches) |
| Public data | Data the person made public is outside the Act | GDPR protects it |
| Government limits | Government can exempt its own agencies | GDPR limits this |

**Where DPDP is stronger:** child age 18 with a ban on tracking and targeted ads; breach notice to every
affected person; the right to nominate; Consent Managers; notice in 22 Indian languages.

## 3. Existing tools and research

| Work | Year | Law | What it does | Quotes verified? | Indian apps? |
|---|---|---|---|---|---|
| OPP-115 corpus (Wilson et al., ACL) | 2016 | General | 115 expert-annotated policies | — | No |
| Polisis / PriBot (Harkous et al., USENIX Security) | 2018 | General | Deep-learning labels and Q&A | No | No |
| PrivacyQA (Ravichander et al., EMNLP) | 2019 | General | Q&A dataset on app policies | — | No |
| PolicyLint / PoliCheck (Andow et al., USENIX Security) | 2019–20 | General | Contradictions in policies; policy vs app data flows | Rule-based | No |
| ToS;DR | ongoing | General | Volunteer ratings | Manual | Few |
| Disclosure Divergence (PoPETs), PolicyGapper, PrivPRISM | 2026 | Play Store labels | LLMs compare policies with data-safety labels | No | No |
| PrivAudit | 2026 | CCPA | LLM audit of website privacy practices | No | No |
| **APLiance** (Dhakar, Sural, Sinha; arXiv:2604.10832) | 2026 | **DPDP s.1–7** | LLM attributes + access-control rules; 25 policies | No | Not stated |
| **DPDP-Lens** | 2026 | **DPDP Act + Rules 2025** | 23 requirements, scope check, ~150 apps, open source | **Yes, by code** | **Yes** |
