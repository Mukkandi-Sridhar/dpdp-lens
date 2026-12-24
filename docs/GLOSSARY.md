# Glossary

> **Project:** DPDP-Lens: Evidence-Verified LLM Auditing of Privacy Policies under India's DPDP Act, 2023

## Law terms

| Term | Meaning |
|---|---|
| **DPDP Act** | Digital Personal Data Protection Act, 2023: India's law on personal data, passed 11 Aug 2023 |
| **DPDP Rules** | Digital Personal Data Protection Rules, 2025 (G.S.R. 846(E)), notified Nov 2025; most duties apply from about 13 May 2027 |
| **Gazette** | The Gazette of India, the official publication of laws. The legally correct text is there |
| **Personal data** | Any data about a person who can be identified by it (name, phone, location, Aadhaar, photos…) |
| **Data Principal** | The person the data is about, i.e. the user. For a child, includes the parent or guardian |
| **Data Fiduciary** | The company or body that decides why and how personal data is processed (the app) |
| **Data Processor** | A company that processes data on behalf of a Data Fiduciary (e.g. a cloud provider) |
| **Significant Data Fiduciary** | A large or high-risk Data Fiduciary named by the government; has extra duties (DPO, audits) |
| **Consent Manager** | A registered platform through which users give, manage and withdraw consent |
| **Data Protection Board of India** | The body that hears complaints and imposes penalties under the Act |
| **DPO** | Data Protection Officer: the person responsible for data protection questions |
| **Grievance officer** | The person a user can complain to inside the company |
| **Notice** | What the company must tell users before or when it asks for consent |
| **Child** | Under the DPDP Act, a person under **18** years |
| **Verifiable parental consent** | Consent from a parent that the company has checked really comes from an adult parent |
| **Eighth Schedule languages** | The 22 Indian languages listed in the Constitution (Hindi, Telugu, Tamil…) |
| **GDPR** | The European Union's data protection law |
| **CCPA / CPRA** | California's consumer privacy laws |
| **EEA** | European Economic Area: the EU countries plus Iceland, Liechtenstein and Norway |
| **SPDI Rules** | India's older 2011 rules on sensitive personal data under the IT Act, 2000 |

## Project terms

| Term | Meaning |
|---|---|
| **Requirement / item** | One check in the checklist, e.g. R3 "Right to erase data" |
| **Statutory item** | A requirement that comes from the Act or Rules |
| **Derived item** | A measurement this project adds (e.g. T1: updated after the Act) |
| **Verdict** | present / partial / absent / not_applicable / unclear |
| **Evidence / proof / quote** | The exact sentence from the policy that supports a verdict |
| **Quote check** | Code that confirms each quote really exists in the policy |
| **Scope / jurisdiction** | Which users a paragraph applies to: global, India, EU/UK, US state, other |
| **Foreign-only** | A paragraph that applies only to residents of another country or state |
| **`foreign_scope_only`** | Flag: a right was found, but only for foreign residents, so it does not count for India |
| **Readiness score** | (present + ½ partial) ÷ applicable statutory items |
| **Snapshot** | The saved copy of the policy page, named by its SHA-256 fingerprint |
| **Rendering** | Running a page's JavaScript in headless Chrome to get its text |
| **Segment / paragraph** | One piece of the policy after splitting, with its heading path |
| **Heading path** | The chain of section titles above a paragraph, e.g. Your Rights > EEA Residents |

## AI and research terms

| Term | Meaning |
|---|---|
| **LLM** | Large language model, e.g. GPT-4o |
| **RAG** | Retrieval-augmented generation: find relevant text first, then let the model answer from it |
| **BM25** | A keyword search ranking method |
| **Embedding** | A list of numbers representing a text's meaning; similar texts have similar embeddings |
| **RRF** | Reciprocal Rank Fusion: combines several rankings by adding 1/(60 + rank) for each item |
| **Hallucination** | When an AI states something that is not true or not in its source |
| **Baseline** | A simpler method we compare against (B0 keyword, B1 plain LLM, B2 no checks) |
| **Ablation** | Turning off one part of the system to measure how much it helps |
| **Answer key / gold labels** | Verdicts decided carefully by a human, used to measure the tool's accuracy |
| **Blind labelling** | Labelling without seeing the tool's answer, so it cannot influence the label |
| **False compliance rate** | How often the tool says ✅ when the true answer is ❌. Our main error metric |
| **Precision / recall / F1** | Standard accuracy measures |
| **Cohen's kappa** | Agreement between two raters, corrected for chance (1 = perfect, 0 = chance) |
| **Fleiss' kappa** | The same for three or more raters (or runs) |
| **Bootstrap CI** | A 95% confidence interval made by resampling the policies many times |
| **McNemar's test** | A test of whether two systems' error rates on the same items really differ |
| **Temperature** | Randomness of the model's answers (0 = most repeatable) |
| **Cache** | Saved model answers, so re-running costs nothing and gives the same result |
| **TPM** | Tokens per minute: the API's speed limit |
