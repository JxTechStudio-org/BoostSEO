# COMPLIANCE.md: Saudi Regulatory Compliance Guide

**JX Tech Studio** · Version 1.0 · October 2026

This file goes in the root of every project. It gathers what developers and AI agents need from the Saudi Personal Data Protection Law (PDPL), its regulations, and the guidelines of the Saudi Data & AI Authority (SDAIA) and the National Data Management Office (NDMO), and turns it into numbered rules that can be applied in code.

> This is a practical summary, not legal advice. When in doubt, or before an irreversible decision, check the original text (Section 9) or consult a specialist.

---

## 0. How to Use This File

### For developers
1. Answer the **triage questions (Section 1)** to find which tags apply to your project or feature.
2. Apply every rule in **Section 3** that carries one of your tags. Rules tagged `[PD]` apply to any project that handles personal data.
3. Cite the rule ID in code or in the pull request (PR) description when you apply it, e.g. `// COMPLIANCE: CON-03`.
4. Before launch: go through the **checklist (Section 8)**.

### For AI agents (Claude Code and others)
Follow these instructions for any task in this repository:

1. **Before any change that touches personal data** (a field, table, API, log, vendor integration, or prompt): identify the applicable tags and apply their rules.
2. **Cite the rule ID** in a short comment next to the relevant code, and in the PR description or commit message.
3. **Update `docs/compliance/data-map.yaml`** whenever you add or change a field, table, purpose, vendor, or retention period (rule DOC-01).
4. **Stop and ask the user before proceeding** if the change:
   - adds sensitive data `[SENS]`
   - sends personal data to a new vendor or outside the Kingdom `[XFER]`
   - makes a decision that affects a person fully automated `[AI]`
   - uses existing data for a new purpose, such as training or analytics
   - deletes data, or changes the deletion mechanism, in a way that cannot be undone
5. **Never use real personal data** in tests, seed data, logs, or examples. Use synthetic data.
6. **If a request conflicts with a MUST or MUST NOT rule**: flag it, cite the rule, and propose an alternative. Do not ignore it silently.
7. If the project has no `data-map.yaml`, create one from the template in Section 6.

### Snippet to add to `CLAUDE.md` in every project
```markdown
## Compliance
This project must comply with Saudi PDPL and SDAIA rules. Before any change that touches
personal data, AI features, vendors, logging, or data retention, read COMPLIANCE.md and
apply the rules whose tags match. Cite rule IDs (e.g. CON-03) in code comments and PRs.
Keep docs/compliance/data-map.yaml up to date. Ask before adding sensitive data, new
vendors, cross-border transfers, fully automated decisions, or new uses of existing data.
```

### Obligation levels
| Level | Meaning |
|---|---|
| **MUST** | Required by law or regulation; a violation can bring a fine of up to SAR 5 million (PDPL Art. 36) |
| **MUST NOT** | Prohibited |
| **SHOULD** | Recommended practice from SDAIA guidelines; deviate only with a documented justification |

---

## 1. Triage

Answer each question. Every "yes" activates a tag.

| Question | If yes → tag |
|---|---|
| Does the project collect, store, or process any data that identifies a person (name, email, mobile number, ID, IP address linked to an account, photo, voice, a document containing someone's data)? | `[PD]` |
| Does it handle sensitive or credit data (see Section 2)? | `[SENS]` |
| Does it have an AI feature: a large language model (LLM), classification, extraction, recommendation, scoring, or content generation? | `[AI]` |
| Is data sent, stored, backed up, or accessed from outside the Kingdom, including external LLM APIs? | `[XFER]` |
| Does it send marketing or promotional messages? | `[MKT]` |
| Could it be used by people under 18 or people lacking legal capacity? | `[MINOR]` |
| Does it generate or alter images, audio, or video of real people? | `[MEDIA]` |
| Is the client a government entity, or does the project use government data or open data? | `[GOV]` |

**Determine your role first (ROLE-01):**
- **Controller**: we decide the purpose and means of processing, as in JX's own products.
- **Processor**: we build or operate on behalf of a client who decides the purpose. In that case the client is the controller. We process only on the client's written instructions, and need their prior approval before adding any sub-processor (VEN-03). We are still bound by the security, breach, and documentation rules.

Record the role and tags at the top of `data-map.yaml`.

---

## 2. Short Definitions

- **Personal Data**: any data that identifies a specific individual, or makes it possible to identify them directly or indirectly. Examples: name, ID number, addresses, contact numbers, photos, bank accounts.
- **Sensitive Data**: ethnic or tribal origin; religious, intellectual, or political belief; security and criminal data; biometric data used for identification; genetic data; health data; and data indicating that one or both of a person's parents are unknown.
  - The **AI Ethics Principles** add: **credit data, location data, and membership in civil associations**. Treat these as sensitive in any `[AI]` feature.
- **Credit Data**: any data relating to a request for, or receipt of, financing, or to the ability to repay.
- **Processing**: any operation on data, including collection, storage, modification, display, analysis, transmission, and deletion.
- **Disclosure**: enabling any entity or person outside the controller to access the data. This includes exports, sharing with a partner, and showing one user's data to another user.
- **Cross-border Transfer**: sending data abroad, storing or backing it up there, **or granting remote access to it** from abroad.
- **Anonymization**: an irreversible transformation that prevents identifying the person. Truly anonymized data falls outside the law's scope.
- **Pseudonymisation**: replacing identifiers with codes while a linking key is kept separately. **It remains personal data** subject to the law.
- **Fully Automated Decision**: a decision affecting a person that the system makes without meaningful human review.

---

## 3. Rules

**Rule format:** `ID` · level · `[tag]`, then the rule text, then a line starting with → describing how to implement it, then the source in parentheses (codes in Section 9).

### 3.1 Role and Data Scope (DATA)

- **ROLE-01** · MUST · `[PD]` — Determine whether we are the controller or a processor for each project, and document it.
  → `role` field in `data-map.yaml`. *(PDPL Art. 1; IR Art. 17)*
- **DATA-01** · MUST · `[PD]` — Collect only what is actually needed **now** for a specific purpose. **MUST NOT** collect a field "just in case", for a possible future need, or because it is "convenient".
  → Every new field needs a line with a `purpose` in `data-map.yaml`. *(PDPL Art. 11; Data Minimization Guideline)*
- **DATA-02** · MUST · `[PD]` — Record every field or table containing personal data in the data map, with: purpose, legal basis, retention period, classification, and storage location.
  → `docs/compliance/data-map.yaml`. *(IR Art. 19; IR Art. 33; RoPA Guideline)*
- **DATA-03** · MUST · `[PD]` — Classify every dataset as `public`, `restricted`, `secret`, or `top_secret`.
  - **Any personal data = `restricted` at minimum.**
  - Unclassified data is treated as `restricted`.
  - A mixed dataset takes the highest classification it contains.
  → `classification` field. *(Classification Policy)*
- **DATA-04** · MUST · `[SENS]` — Mark sensitive and credit data with `sensitive: true`. Such data triggers: CON-04 (explicit consent), DOC-02 (impact assessment), SEC-02 (encryption), and the additional restrictions in XFER-04.
  → *(PDPL Art. 1; IR Art. 25)*
- **DATA-05** · MUST NOT · `[PD]` — Photograph, copy, or store images of official documents (national ID, passport, residence permit), unless requested by a public entity or required by law.
  → In document upload and extraction products: reject or destroy images of official documents, and extract only the necessary fields when there is a legal basis to do so. *(PDPL Art. 28; IR Art. 31)*
- **DATA-06** · MUST · `[PD]` — Real production data must not be used in development, testing, or demos.
  → Use synthetic or anonymized data. *(SCCs Appendix 3)*
- **DATA-07** · MUST · `[PD]` — Combining two or more datasets from different sources or collected for different purposes requires an impact assessment (DOC-02) and a test confirming that the combination does not re-identify anyone or reveal sensitive data.
  → *(IR Art. 25; AI Ethics Principles, Principle 2; Open Data Policy)*
- **DATA-08** · MUST · `[PD]` — Using existing data for a new purpose, such as analytics, model training, or product improvement, requires a legal basis for that purpose. **The safest basis is a separate consent.** It also requires documentation, minimization, and pseudonymisation.
  → Update `purposes` in `data-map.yaml`. *(PDPL Art. 10; Secondary Use Rules)*

### 3.2 Legal Basis and Consent (CON)

- **CON-01** · MUST · `[PD]` — Every purpose has at least one documented legal basis:
  - consent
  - a contract to which the data subject is a party
  - legal obligation
  - vital interest
  - public interest
  - legitimate interest
  → `legal_basis` field for each purpose. *(PDPL Arts. 5–6; Privacy Policy Guideline)*
- **CON-02** · MUST · `[PD]` — Consent must be freely given, not misleading, **and separate for each purpose**. A single checkbox bundling terms, marketing, and analytics is prohibited. The service must not be made conditional on consent to something the service does not need.
  → Separate checkboxes, none of them **pre-ticked**. *(IR Art. 11; PDPL Art. 7)*
- **CON-03** · MUST · `[PD]` — Every consent is recorded and provable: user, purpose, version of the text or policy shown, timestamp, method, and withdrawal date.
  → `consents` table (Section 5.1). *(IR Art. 11)*
- **CON-04** · MUST · `[SENS]` `[AI]` — **Explicit consent** before processing sensitive or credit data, or before making a **fully automated decision**. Explicit consent means a separate affirmative action and clear text naming the type of data and the purpose.
  → *(IR Art. 11(2))*
- **CON-05** · MUST · `[PD]` — Consent can be withdrawn at any time, **as easily as it was given or more easily**. On withdrawal: processing stops immediately, anyone the data was disclosed to is notified, and the data is destroyed if consent was its only legal basis (RET-03).
  → A withdraw button in settings next to each consent. *(IR Art. 12; Destruction Guideline)*
- **CON-06** · MUST · `[PD]` — Relying on **legitimate interest** requires four things:
  - no sensitive data
  - processing within the user's reasonable expectations
  - a written balancing test against the user's rights
  - **a documented assessment before starting**, covering purpose, necessity, potential harm, and safeguards
  This basis is not available to public entities. Examples from the guideline: fraud detection and network security.
  → `docs/compliance/legitimate-interest.md`. *(IR Art. 16; Disclosure Guideline)*
- **CON-07** · MUST · `[MINOR]` — A person lacking legal capacity needs their guardian's consent, with verification that the guardianship is valid. If the product is not aimed at minors, state this in the terms and block sign-up when a lower age is disclosed.
  → *(IR Art. 13)*

### 3.3 Transparency and Privacy Policy (NOT)

- **NOT-01** · MUST · `[PD]` — A privacy policy is published and available **before collection**, with a visible link at every collection point and in the site or app footer.
  → *(PDPL Art. 12; NDMO PDP.4.1)*
- **NOT-02** · MUST · `[PD]` — The policy covers the ten sections defined by SDAIA (template in Section 7). In particular it states: **server location and country**, **a retention period for each data type**, recipients inside and outside the Kingdom, rights and response time, and the complaint process with escalation to SDAIA.
  → In clear language suited to the audience, in Arabic and then English if needed. *(Privacy Policy Guideline)*
- **NOT-03** · MUST · `[PD]` — A short **just-in-time** notice at the point of collection stating: who is collecting, the purpose, the legal basis, what is mandatory and what is optional, the retention period, the recipients, and **whether the data is transferred or processed outside the Kingdom**.
  → Short text under the form with a link to the policy. *(IR Art. 4; PDPL Art. 13)*
- **NOT-04** · MUST · `[AI]` — If the system uses AI or makes automated decisions: state in the policy and the interface **whether decisions are fully automated**, how sensitive data is processed, and what safeguards are in place.
  → *(IR Art. 4(5))*
- **NOT-05** · MUST · `[PD]` — Data collected from a third party: inform the data subject within **30 days**.
  → *(IR Art. 4(3))*
- **NOT-06** · MUST · `[PD]` — The policy shows its last-updated date and a change log, and is reviewed periodically. Users are notified of every material change.
  → *(Privacy Policy Guideline)*

### 3.4 Data Subject Rights (RGT)

- **RGT-01** · MUST · `[PD]` — Provide a channel for rights requests, in the app or via a dedicated email address, supporting:
  - the right to be informed
  - access
  - **a copy in a common electronic format** (JSON, CSV, or PDF)
  - correction
  - destruction
  - withdrawal of consent
  → An export endpoint `GET /me/export` and a delete endpoint `DELETE /me`, or equivalents. *(PDPL Art. 4; Privacy Policy Guideline)*
- **RGT-02** · MUST · `[PD]` — Respond within **30 days**, extendable by **30 days** with a reasoned notice. Exercising rights is free of charge.
  → *(IR Art. 3)*
- **RGT-03** · MUST · `[PD]` — Verify the requester's identity before acting. Weak verification counts as a vulnerability.
  → Re-authentication, or a one-time code (OTP) to the registered email or mobile. *(IR Art. 3; Transfer Risk Guideline)*
- **RGT-04** · MUST · `[PD]` — Log every request, its status, and the response date, including verbal requests.
  → `data_subject_requests` table. *(IR Art. 3)*
- **RGT-05** · MUST · `[PD]` — Restrict processing of data whose accuracy is disputed until it is verified.
  → `restricted_until` field. *(IR Art. 7)*
- **RGT-06** · SHOULD · `[PD]` (MUST for `[GOV]`) — Also support the rights to object, to restrict processing, and to data portability.
  → *(NDMO PDP.4.2)*

### 3.5 Retention and Destruction (RET)

- **RET-01** · MUST · `[PD]` — A defined retention period **for each data category**, tied to the purpose or a legal requirement, reviewed annually.
  → `retention` field in `data-map.yaml`. *(PDPL Art. 18; Classification Policy)*
- **RET-02** · MUST · `[PD]` — Deletion at the end of the retention period is automated.
  → A scheduled job (cron/job) that deletes expired data or strips what identifies the person, and logs the operation. *(Data Minimization Guideline; Destruction Guideline)*
- **RET-03** · MUST · `[PD]` — Destruction is mandatory in 4 cases: the data subject requests it, the purpose has ended, consent that was the only legal basis is withdrawn, or unlawful processing is discovered.
  → *(Destruction Guideline)*
- **RET-04** · MUST · `[PD]` — Destruction covers **every copy**: the database, **backups**, archives, caches, logs, uploaded files, and copies held by processors, with notification to anyone the data was disclosed to. **Soft delete and archiving are not destruction.**
  → For backups: a short documented expiry, or crypto-shredding with a per-user or per-tenant key. *(IR Art. 8; Destruction Guideline)*
- **RET-05** · MUST · `[PD]` — A log entry for every destruction or anonymization: what was destroyed (the category, not the content), when, the technique used, and the reason. Available to SDAIA on request.
  → `deletion_log` table. *(Destruction Guideline; Classification Policy)*
- **RET-06** · MUST · `[PD]` — Do not treat pseudonymisation as anonymization. The linking key is stored separately under access controls. Anonymization must be irreversible, with an assessment of re-identification risk.
  → Techniques: generalization (age bands), aggregation, masking, deletion. *(IR Art. 9; Destruction Guideline)*

### 3.6 Security (SEC)

- **SEC-01** · MUST · `[PD]` — Apply the controls of the National Cybersecurity Authority (NCA) or a recognized standard such as ISO 27001.
  → *(IR Art. 23)*
- **SEC-02** · MUST · `[PD]` — Encrypt in transit (TLS 1.2+) and at rest for all `restricted` data and above. **Keys and secrets stay out of the code** and away from the data.
  → A secrets manager or KMS, and `.env` files kept out of the repository. *(Destruction Guideline; Classification Policy)*
- **SEC-03** · MUST · `[PD]` — Least privilege and need-to-know, with role-based access control (RBAC). **Revoke any team member's access immediately when they leave**, including interns.
  → *(Classification Policy; Data Minimization Guideline)*
- **SEC-04** · MUST · `[PD]` — A tamper-proof audit log of every access to, modification of, or deletion of personal data: who, when, and what.
  → *(SCCs Appendix 3; NDMO)*
- **SEC-05** · MUST · `[PD]` — Logical separation between customers' or tenants' data (multi-tenancy) enforced in every query, and separate development, test, and production environments.
  → Row-level security or equivalent. *(SCCs Appendix 3)*
- **SEC-06** · MUST · `[PD]` — No plaintext personal data in logs, error-tracking tools, analytics, or stored prompts.
  → A central redaction layer in the logger. *(PDPL Art. 19; AI Ethics Principles, Principle 2)*
- **SEC-07** · MUST · `[PD]` — Encrypted backups, a disaster recovery plan, and tested restores.
  → *(SCCs Appendix 3; Classification Policy)*

### 3.7 Vendors and Processors (VEN)

- **VEN-01** · MUST · `[PD]` — Record every vendor that receives personal data in `data-map.yaml`: cloud, LLM API, email, SMS, analytics, automation (such as n8n), or payments. For each vendor state: what it receives, the country, whether it retains or trains on the data, and its sub-processors.
  → *(IR Art. 17; RoPA Guideline)*
- **VEN-02** · MUST · `[PD]` — A processing contract or data processing agreement (DPA) with every vendor, covering: purpose, data categories, duration, the obligation to report breaches, whether the vendor is subject to other countries' laws, and sub-processors.
  → *(IR Art. 17)*
- **VEN-03** · MUST · `[PD]` — **No sub-processor without the controller's prior approval.** When we are a processor for a client, we need the client's written approval before adding any vendor.
  → *(IR Art. 17; SCCs)*
- **VEN-04** · SHOULD · `[PD]` — Check whether the vendor has a data protection officer (DPO) where one is required for them.
  → *(DPO Rules Art. 9)*
- **VEN-05** · MUST · `[AI]` — Documented due diligence on a model provider before adopting it: how long it retains inputs, whether it trains on them, the processing region, its security certifications, and whether zero-retention can be enabled.
  → `vendors` section of `data-map.yaml`. *(AI Ethics Principles, Principle 6)*

### 3.8 Cross-border Transfer (XFER)

- **XFER-01** · MUST · `[XFER]` — Any sending, storage, backup, or **remote access** from outside the Kingdom counts as a transfer. Record the country for every vendor and every cloud region.
  → *(Transfer Regulation Art. 1; Transfer Risk Guideline)*
- **XFER-02** · SHOULD · `[PD]` — Host personal data inside the Kingdom (a Saudi cloud region) whenever possible. Doing so removes most of the rules in this section.
- **XFER-03** · MUST · `[XFER]` — No transfer except by one of two routes:
  - **(a)** the country is on **SDAIA's list of countries with an adequate level of protection**. Check it on the SDAIA website, because it is updated.
  - **(b)** an appropriate safeguard: the **Standard Contractual Clauses (SCCs)** with their text unmodified (the closest template for cloud and LLM providers is "Controller → Processor"); **Binding Common Rules (BCR)** for multinational groups; or an **accreditation certificate** for the recipient from an entity licensed by SDAIA.
  → *(PDPL Art. 29; Transfer Regulation Arts. 3–4; SCCs)*
- **XFER-04** · MUST NOT · `[XFER]` `[SENS]` — Transfer sensitive data under the exemptions that rely on an accreditation certificate alone, namely providing a service to the data subject and scientific research. Those exemptions apply to non-sensitive data only.
  → *(Transfer Regulation Art. 4)*
- **XFER-05** · MUST · `[XFER]` — **A documented transfer risk assessment before transferring** in two cases: any transfer under route (b), and any continuous or large-scale transfer of sensitive data.
  → SDAIA's tool on its platform, and `docs/compliance/transfer-risk.md`. *(Transfer Regulation Art. 7; Transfer Risk Guideline)*
- **XFER-06** · MUST · `[XFER]` `[AI]` — Before sending any content to an external large language model (LLM):
  1. Send **only the minimum**.
  2. **Remove or pseudonymise identifiers** that the task does not need: name, national ID, mobile number, email, IBAN, address.
  3. Enable zero-retention and no-training where available.
  4. Do not send full official documents (DATA-05).
  → A single central function for model calls that passes through the redaction layer (Section 5.4). *(PDPL Art. 29; Transfer Risk Guideline; SCCs)*
- **XFER-07** · MUST · `[XFER]` — Onward transfer: a vendor abroad must not pass the data to another party except under the same safeguards.
  → A clause in the contract. *(Transfer Regulation Art. 5)*

### 3.9 Disclosure and Sharing (DIS)

- **DIS-01** · MUST · `[PD]` — No disclosure except in one of six cases:
  1. consent of the data subject
  2. a lawfully public source
  3. a request from a public entity for public interest, security, judicial purposes, or to implement another law
  4. protecting public health or safety, or the life of individuals
  5. further processing that does not reveal identity
  6. legitimate interest, for non-sensitive data only (CON-06)
  → *(PDPL Art. 15; Disclosure Guideline)*
- **DIS-02** · MUST · `[PD]` — When disclosing data that concerns people other than the requester, anonymize or pseudonymise them where possible. Example: exporting a document that contains other parties' names.
  → *(Disclosure Guideline; Destruction Guideline)*
- **DIS-03** · MUST · `[PD]` — Log every disclosure: recipient, date, method, and purpose.
  → *(Disclosure Guideline; RoPA Guideline)*
- **DIS-04** · MUST NOT · `[PD]` — Disclose if doing so endangers a person's safety, violates another person's privacy, or harms the interest of a person lacking legal capacity. (This prohibition does not apply to lawful requests from public entities or to cases of protecting life.)
  → *(PDPL Art. 16; Disclosure Guideline)*

### 3.10 Breach Incidents (BRE)

- **BRE-01** · MUST · `[PD]` — Register the entity on the **National Data Governance Platform** (dgp.sdaia.gov.sa) before launch. Breach notifications can only be submitted through it.
  → *(Breach Guide; National Register Rules)*
- **BRE-02** · MUST · `[PD]` — Notify SDAIA within **72 hours** of becoming aware of a breach that harms the data or the data subjects. The notification includes:
  1. a description: time, date, how it happened, and when it was discovered
  2. categories of affected people, their number, and the type of data
  3. the risks, the actions taken, and future measures
  4. whether data subjects have been notified
  5. contact details, or those of the data protection officer
  → *(IR Art. 24; Breach Guide)*
- **BRE-03** · MUST · `[PD]` — Notify affected people without delay if harm is likely, such as fraud, identity theft, or physical harm. The notice is in plain language and explains: what happened, the risks, what we have done, how to contact us, and **practical advice on how they can protect themselves**.
  → *(IR Art. 24; Breach Guide)*
- **BRE-04** · MUST · `[PD]` — A written response plan (runbook) before launch covering: containment, **changing whatever can be changed** (passwords, tokens, API keys), identifying affected people, notification, documentation, and lessons learned.
  → `docs/compliance/breach-runbook.md`. *(Breach Guide)*
- **BRE-05** · MUST · `[PD]` — Vendor contracts require vendors to notify us of a breach immediately. Under the Standard Contractual Clauses (SCCs) the deadline is **24 hours**, after which our deadline to notify SDAIA is **48 hours**.
  → *(SCCs, Controller → Processor template)*
- **BRE-06** · MUST · `[PD]` — Keep copies of notifications and corrective actions.
  → *(Breach Guide)*

### 3.11 Artificial Intelligence (AI)

- **AI-01** · MUST · `[AI]` — Classify every AI feature by risk:
  - `minimal`: no restrictions.
  - `limited`: the AI Ethics Principles apply.
  - `high` (affects fundamental rights, such as employment, finance, health, or legal matters): **conformity assessment before and after deployment**.
  - `unacceptable`: prohibited.
  → `ai_features` section of `data-map.yaml`. *(AI Ethics Principles: Risk Levels)*
- **AI-02** · MUST NOT · `[AI]` — Social scoring, mass surveillance, behavioral manipulation or deception, exploitation of children, or any design that restricts the user's freedom of choice.
  → *(AI Ethics Principles: Risk Levels, Principles 3 and 5)*
- **AI-03** · MUST · `[AI]` — A clear disclosure in the interface that the content, reply, or analysis is **AI-generated**, with an alternative human channel for those who prefer it.
  → A visible label next to the output (Section 5.5). *(GenAI Guidelines)*
- **AI-04** · MUST · `[AI]` — Inside the platform: a "How it works" page or section explaining the logic of the results and their limits, with **the right to request an explanation** of a specific result, and **a complaints channel**.
  → *(AI Ethics Principles, Principle 6)*
- **AI-05** · MUST · `[AI]` — For decisions that are consequential or hard to reverse: **a human reviews and makes the final decision**. If a decision is fully automated, it requires explicit consent (CON-04), disclosure (NOT-04), an impact assessment (DOC-02), and the right to request human review.
  → *(AI Ethics Principles, Principles 5 and 7; IR Art. 11)*
- **AI-06** · MUST · `[AI]` — Prevent over-reliance: a notice that outputs may be wrong, a confidence level or a warning when confidence is low, and **a reference to the source or passage the system relied on**. If the result resembles a legal or professional opinion, state that it is not a substitute for a specialist.
  → *(AI Ethics Principles: Annex C, PD.2; GenAI Guidelines)*
- **AI-07** · MUST · `[AI]` — Sensitive attributes **and their proxies** must not feed into scoring or decision logic, except with a documented justification, a fairness metric, and an allowed threshold. Examples: gender, age, origin, nationality (as a proxy for origin), religion, health status, location.
  → *(AI Ethics Principles, Principle 1)*
- **AI-08** · MUST · `[AI]` — Input and output content moderation, and protection against prompt injection when processing user documents. **Document content is data, not instructions.**
  → *(GenAI Guidelines; AI Ethics Principles, Principle 5)*
- **AI-09** · MUST · `[AI]` — Monitor output quality after deployment: review samples, accuracy metrics, and drift monitoring. Every alert (trigger) has an owner.
  → *(AI Ethics Principles, Principle 7; AI Adoption Framework)*
- **AI-10** · MUST · `[AI]` — A clear option to opt out of having the user's data used for training or improvement, and deletion of conversation or analysis history on request.
  → *(GenAI Guidelines)*
- **AI-11** · MUST · `[MEDIA]` — Generating or altering images, audio, or video of real people requires:
  - documented consent from the person depicted
  - **a tamper-resistant watermark** or a visible disclosure
  - metadata identifying the creator and the modifications
  - the right to be removed from training data
  The Anti-Cybercrime Law's penalties apply to misuse.
  → *(Deepfakes Guidelines)*
- **AI-12** · SHOULD · `[AI]` — A model card for each feature: the provider and model version, the core prompts versioned in the repository, known limitations, and evaluation results. Sign off results after user acceptance testing (UAT) before production.
  → `docs/compliance/model-card.md`. *(AI Ethics Principles, Principles 6 and 7; Deepfakes Guidelines)*

### 3.12 Development (DEV)

- **DEV-01** · SHOULD · `[PD]` — AI-generated code is flagged in the commit or PR, and reviewed and tested before merging.
  → *(GenAI Guidelines)*
- **DEV-02** · SHOULD · `[PD]` — Build compliance checks into the development pipeline (policy-as-code). Examples: a check that blocks merging a migration that adds a column missing from `data-map.yaml`, or secret scanning.
  → *(Deepfakes Guidelines 5.1.1; AI Ethics Principles)*
- **DEV-03** · MUST · `[PD]` — Everyone who accesses user data, including interns, reads this file before being granted access.
  → *(NDMO PDP.2; Data Minimization Guideline)*

### 3.13 Marketing (MKT)

- **MKT-01** · MUST · `[MKT]` — No promotional messages without consent (opt-in), except where there is a prior relationship. Every message must clearly identify the sender and offer **a free, immediate unsubscribe that is as easy as subscribing**, and proof of consent must be kept.
  → *(IR Arts. 28–29)*
- **MKT-02** · MUST NOT · `[MKT]` `[SENS]` — Use sensitive data for marketing.
  → *(PDPL Art. 26)*

### 3.14 Documentation and Registration (DOC)

- **DOC-01** · MUST · `[PD]` — A record of processing activities (RoPA). For us this is `data-map.yaml`. It is updated with every change, kept in writing **for the duration of processing and for 5 years after it ends**, and made available to SDAIA on request.
  → Template in Section 6. *(PDPL Art. 31; IR Art. 33; RoPA Guideline)*
- **DOC-02** · MUST · `[PD]` — A **Data Protection Impact Assessment (DPIA)** before launch if any of the following apply:
  - sensitive data `[SENS]`
  - combining data from different sources
  - large-scale processing of people lacking legal capacity
  - continuous monitoring
  - **emerging technology or AI** `[AI]`
  - **automated decisions**
  - a product that could seriously harm privacy
  The assessment covers: purpose and legal basis; the nature, sources, and recipients of the data; geographic scope; necessity and proportionality; the impact (psychological, social, physical, financial) and its likelihood; and the safeguards.
  → `docs/compliance/dpia.md`, or the privacy impact assessment tool on the National Data Governance Platform. *(IR Art. 25)*
- **DOC-03** · MUST · `[PD]` — **Register in the National Register of Controllers** (on the National Data Governance Platform) if the main activity is processing personal data, if sensitive data is processed, if the entity is public, or if an individual processes data for purposes beyond personal use. **Most JX products fall into this.** The registration certificate is valid for 5 years and the public can verify it.
  → *(National Register Rules)*
- **DOC-04** · MUST · `[SENS]` — **A Data Protection Officer (DPO)** in three cases: the core activity is based on sensitive data, or on **regular and systematic monitoring**, or the entity is a public entity operating at large scale. Examples of systematic monitoring in the rules: tracking, cookies, and behavioral analytics for risk assessment.
  - The DPO may be an employee, an external contractor, or the entity's own representative.
  - The DPO is registered on the platform, and their contact details appear in the privacy policy.
  - Appointing one voluntarily is recommended in other cases.
  → *(IR Art. 32; DPO Rules)*
- **DOC-05** · MUST · `[PD]` — Keep compliance files in `docs/compliance/` in the repository (Section 6) and update them with every significant release.

### 3.15 Government and Open Data (GOV)

- **GOV-01** · MUST · `[GOV]` — When working for a government entity or with its data: apply the relevant **NDMO standards**, classify data under the Classification Policy, and document the classification with the entity. The Personal Data Protection domain of the standards (PDP.1–PDP.5) adds: an initial assessment, training for the whole team, **an annual risk assessment for each system**, and a compliance register kept for **at least 24 months**.
  → *(NDMO Standards; Classification Policy)*
- **GOV-02** · MUST · `[GOV]` — Obtaining government data requires **a data sharing agreement** or **a usage license**. Secondary use by a private entity must be **for research, development, and innovation, not for profit**, and automated sharing via an API requires NDMO approval. The data is destroyed once the purpose ends.
  → *(Data Sharing Policy; Secondary Use Rules)*
- **GOV-03** · MUST · `[GOV]` — Monetizing government data is limited to **data products and services**, not raw data. The product is registered in the national register, and licensed data must not be shared with others.
  → *(Data Monetization Policy)*
- **GOV-04** · MUST · `[GOV]` — Open data: comply with the terms of **the Kingdom's open data license**, attribute the source, keep a copy and the source of every dataset used (traceability), and verify that combining it with other data does not re-identify individuals (DATA-07).
  → *(Open Data Policy)*
- **GOV-05** · MUST · `[GOV]` — Building an information request system for a government entity, i.e. Freedom of Information (FOI), requires: verifying the requester's identity, the deadlines in Section 4, and logging every request and decision.
  → *(Freedom of Information Policy)*

---

## 4. Deadlines

| Event | Deadline | Source |
|---|---|---|
| Notify SDAIA of a breach | **72 hours** from becoming aware | IR Art. 24 |
| Vendor notifies us of a breach (SCCs) | **24 hours** | SCCs |
| We notify SDAIA after the vendor's report (SCCs) | **48 hours** | SCCs |
| Vendor forwards a user's rights request to us (SCCs) | **48 hours** | SCCs |
| Respond to a data subject rights request | **30 days** (+30 with a reasoned notice) | IR Art. 3 |
| Inform a data subject whose data came from a third party | **30 days** | IR Art. 4(3) |
| Data subject's complaint to SDAIA | within **90 days** | IR Art. 37 |
| Retain the record of processing activities | duration of processing + **5 years** | IR Art. 33 |
| Compliance register for government entities | at least **24 months** | NDMO PDP.5.1 |
| National register certificate validity | **5 years** maximum | National Register Rules |
| Review the retention schedule | **annually** | Classification Policy |
| Government information request (FOI): decision / delivery after payment / extension / rejection notice / appeal | 30 days / 10 days / +30 days / 15 days / 10 working days | Freedom of Information Policy |

---

## 5. Technical Implementation Patterns

### 5.1 Consents table (CON-02, CON-03, CON-05)
```sql
CREATE TABLE consents (
  id              UUID PRIMARY KEY,
  user_id         UUID NOT NULL REFERENCES users(id),
  purpose         TEXT NOT NULL,        -- 'service', 'marketing', 'analytics', 'ai_training', ...
  explicit        BOOLEAN NOT NULL,     -- true for sensitive/credit/automated decisions (CON-04)
  text_version    TEXT NOT NULL,        -- version of the consent text / privacy policy shown
  method          TEXT NOT NULL,        -- 'web_checkbox', 'mobile_toggle', 'api', ...
  granted_at      TIMESTAMPTZ NOT NULL,
  withdrawn_at    TIMESTAMPTZ,          -- set on withdrawal; processing for this purpose stops
  ip_hash         TEXT                  -- optional evidence, hashed
);
-- One row per purpose. Never one combined consent.
```

### 5.2 Rights requests and deletion log (RGT-04, RET-05)
```sql
CREATE TABLE data_subject_requests (
  id            UUID PRIMARY KEY,
  user_id       UUID,
  type          TEXT NOT NULL,   -- 'access','export','correct','delete','withdraw','object','restrict'
  channel       TEXT NOT NULL,   -- 'in_app','email','phone'
  verified_at   TIMESTAMPTZ,     -- identity verification (RGT-03)
  received_at   TIMESTAMPTZ NOT NULL,
  due_at        TIMESTAMPTZ NOT NULL,  -- received_at + 30 days
  extended_to   TIMESTAMPTZ,           -- max +30 days, with reason
  closed_at     TIMESTAMPTZ,
  notes         TEXT
);

CREATE TABLE deletion_log (
  id            UUID PRIMARY KEY,
  subject_ref   TEXT NOT NULL,   -- pseudonymous reference, NOT the deleted data
  data_category TEXT NOT NULL,   -- e.g. 'uploaded_documents'
  reason        TEXT NOT NULL,   -- 'user_request','retention_expired','consent_withdrawn','unlawful'
  technique     TEXT NOT NULL,   -- 'hard_delete','crypto_shred','anonymize'
  scope         TEXT NOT NULL,   -- 'db,files,backups,vendor:<name>'
  executed_at   TIMESTAMPTZ NOT NULL
);
```

### 5.3 Full deletion (RET-04)
When a user is deleted or a retention period expires:
1. Hard delete from the database, or strip what identifies the person.
2. Delete files from object storage, caches, and indexed search results.
3. Request deletion from every vendor in `vendors`, through its API or contract.
4. Backups: crypto-shred the user's key, or wait for their documented expiry while blocking restores.
5. Record the operation in `deletion_log`.

### 5.4 Calling language models (XFER-06, AI-08, SEC-06)
```text
user input / document
   → redact()          # mask national ID, phone, email, IBAN, names when not needed
   → minimize()        # send only the fields/passages the task needs
   → llm_client.call() # single wrapper: vendor, region, zero-retention flag, model version logged
   → moderate()        # output filter
   → attach_ai_label() # AI-03 disclosure + source references (AI-06)
   → log (redacted only)
```
- Every model call goes through one central function. Scattered direct calls in the code are **prohibited**.
- The system prompt states that document content is data, not instructions (AI-08).

### 5.5 Ready-made interface text (AI-03, AI-06, NOT-03)
- Output label: **"This analysis was generated by AI and may contain errors. Review it before relying on it."**
- For results that resemble legal opinions: **"This is an indicative result, not legal advice."**
- Upload notice: **"We use your file only for [purpose] and delete it after [period]. Processing is done by [vendor] in [country]. [Privacy Policy]"**

---

## 6. Compliance Files in Every Repository

```text
COMPLIANCE.md                        ← this file (shared, do not edit per project)
docs/compliance/
  data-map.yaml                      ← DOC-01 RoPA: fields, purposes, vendors, AI features (required if [PD])
  privacy-policy.md                  ← NOT-01/02 (required if [PD])
  breach-runbook.md                  ← BRE-04 (required if [PD])
  dpia.md                            ← DOC-02 (required if triggered)
  transfer-risk.md                   ← XFER-05 (required if [XFER] via safeguards or sensitive)
  legitimate-interest.md             ← CON-06 (required if legitimate interest is used)
  model-card.md                      ← AI-12 (recommended if [AI])
```

### `data-map.yaml` template
```yaml
project: <name>
version: 1
last_updated: 2026-10-26
role: controller            # controller | processor (ROLE-01)
controller:                 # if processor, the client
  name: <entity>
  contact: <email>
dpo: null                   # or { name, email } (DOC-04)
registered_in_dgp: false    # national register (DOC-03)
tags: [PD, AI, XFER]        # from section 1

datasets:
  - name: users
    classification: restricted          # DATA-03
    storage: { provider: <cloud>, region: <region>, country: SA }
    subjects: [customers]
    fields:
      - { name: email,  purpose: account_login, legal_basis: contract, sensitive: false, required: true }
      - { name: phone,  purpose: otp_verification, legal_basis: contract, sensitive: false, required: true }
    retention: "account lifetime + 30 days"             # RET-01
    deletion: "hard delete + crypto-shred backups"      # RET-04

purposes:
  - id: account_login
    description: <...>
    legal_basis: contract               # CON-01
    consent_required: false

vendors:                                 # VEN-01
  - name: <llm-provider>
    service: llm_api
    receives: ["document text (redacted)"]
    country: <US/EU/...>
    transfer_basis: scc                  # adequacy | scc | bcr | certificate | none (in-KSA)
    retains_data: false
    trains_on_data: false
    dpa_signed: true
    sub_processors: []

disclosures: []                          # DIS-03: { recipient, purpose, method, frequency }

ai_features:                             # AI-01
  - name: <feature>
    risk_level: limited                  # minimal | limited | high | unacceptable
    automated_decision: false            # if true → CON-04, NOT-04, DOC-02
    human_review: true                   # AI-05
    uses_sensitive_attributes: false     # AI-07
    model: { vendor: <...>, version: <...> }

dpia_required: true                      # DOC-02
dpia_ref: docs/compliance/dpia.md
security_measures: [tls, encryption_at_rest, rbac, audit_log, tenant_isolation]
```

---

## 7. Privacy Policy Structure (NOT-02)

Write the policy in these ten sections, which follow the structure of SDAIA's Privacy Policy Guideline:

1. **Who we are**: official name as in the commercial register, activity, services, and target audience.
2. **Contact and update history**: phone, email, address, the data protection officer if any, and the last-updated date with a change log.
3. **Data we collect**, by category: account data, payment data, data from other parties, cookies, and location. State what is mandatory and what is optional.
4. **How and why we collect it**: directly (forms) or indirectly (cookies, analytics, integration with another entity), with **the purpose and legal basis for each category**.
5. **How we use it**, across the stages of the data lifecycle: collection, storage, use, sharing, and destruction. A table works well here.
6. **Who we share it with**: recipients inside and outside the Kingdom, the purpose, and whether sharing is one-time or recurring.
7. **Where we store it and how long we keep it**: server location and country, **the retention period for each type**, the destruction method, and the security measures.
8. **Your rights**: to be informed, access, obtain a copy, correction, destruction, withdrawal of consent, complaint to SDAIA, and compensation. Include the channels for submitting requests and **the response time in days**, and state that exercising rights is free.
9. **Complaints**: the internal team responsible and its handling time, then escalation to SDAIA (sdaia.gov.sa) and the National Data Governance Platform (dgp.sdaia.gov.sa).
10. **Artificial intelligence** (if `[AI]`): what the system analyzes, whether decisions are fully automated, the limits of its accuracy, and how to request human review (NOT-04, AI-04).

---

## 8. Pre-launch Checklist

**Baseline `[PD]`**
- [ ] Role is set, and `data-map.yaml` is complete and current — ROLE-01, DATA-02, DOC-01
- [ ] No field without a current purpose, and no images of official documents — DATA-01, DATA-05
- [ ] Every dataset is classified, and personal data is `restricted` — DATA-03
- [ ] Every purpose has a legal basis; consents are separate, logged, and easy to withdraw — CON-01, CON-02, CON-03, CON-05
- [ ] Privacy policy with the ten sections, and a notice at collection — NOT-01, NOT-02, NOT-03
- [ ] Data export and deletion, with request tracking within 30 days and identity verification — RGT-01 to RGT-04
- [ ] Retention periods, and automated deletion covering backups and vendors, with a deletion log — RET-01 to RET-05
- [ ] Encryption, least-privilege access, audit log, tenant isolation, and no personal data in logs — SEC-02 to SEC-06
- [ ] Every vendor recorded, with a signed contract — VEN-01, VEN-02
- [ ] Registered on the National Data Governance Platform, with a breach response plan — BRE-01, BRE-04, DOC-03
- [ ] The team has read this file, and leavers' access is revoked — DEV-03, SEC-03

**If `[SENS]`**
- [ ] Explicit consent, an impact assessment, and an assessment of whether a DPO is needed — CON-04, DOC-02, DOC-04

**If `[XFER]`**
- [ ] Adequate country, SCCs, or a certificate; a documented transfer risk assessment; data minimized and redacted before sending — XFER-03, XFER-05, XFER-06

**If `[AI]`**
- [ ] Risk classification, and no prohibited use — AI-01, AI-02
- [ ] AI-generated content labeled; a "How it works" section, the right to an explanation, and a complaints channel — AI-03, AI-04
- [ ] Final human decision on consequential decisions, and a warning against over-reliance — AI-05, AI-06
- [ ] No sensitive attributes or their proxies in decision logic — AI-07
- [ ] Input and output moderation, and protection against prompt injection — AI-08
- [ ] A post-deployment quality monitoring plan, and a training opt-out — AI-09, AI-10
- [ ] Due diligence on the model provider, and an impact assessment — VEN-05, DOC-02

**If `[MKT]` / `[MINOR]` / `[MEDIA]` / `[GOV]`**
- [ ] Marketing consent and easy unsubscribe — MKT-01
- [ ] Guardian consent, or minors blocked — CON-07
- [ ] Consent, watermark, and disclosure — AI-11
- [ ] Classification agreed with the entity, an agreement or license, and compliance with NDMO standards — GOV-01 to GOV-05

---

## 9. References

| Code | Document | Version |
|---|---|---|
| PDPL | Personal Data Protection Law (Royal Decree M/19, amended by M/148) | Binding |
| IR | Implementing Regulation of the Personal Data Protection Law | Binding |
| Transfer Regulation | Regulation on Personal Data Transfer Outside the Kingdom | 2.0, August 2024 |
| Transfer Risk Guideline | Risk Assessment Guideline for Transferring Personal Data Outside the Kingdom | February 2025 |
| SCCs | Standard Contractual Clauses for Personal Data Transfer | 1.0, September 2024 |
| BCR | Guidelines for Binding Common Rules for Personal Data Transfer | 2024 |
| Privacy Policy Guideline | Guideline for Elaborating and Developing a Privacy Policy | 1.0, August 2024 |
| Destruction Guideline | Personal Data Destruction, Anonymization, and Pseudonymisation Guideline | 1.0, August 2024 |
| Breach Guide | Personal Data Breach Incidents Procedural Guide | 1.0, October 2024 |
| Data Minimization Guideline | Minimum Personal Data Determination Guideline | 1.0, August 2024 |
| RoPA Guideline | Personal Data Processing Activities Records Guideline | 1.0, August 2024 |
| Disclosure Guideline | Personal Data Disclosure Cases Guideline | 1.0, August 2024 |
| DPO Rules | Rules for Appointing a Personal Data Protection Officer | 1.0, August 2024 |
| National Register Rules | Rules Governing the National Register of Controllers Within the Kingdom | 2024 |
| AI Ethics Principles | AI Ethics Principles | 2025 |
| GenAI Guidelines | Generative AI Guidelines for the Public (SDAIA-P115E) | May 2025 |
| Deepfakes Guidelines | Deepfakes Guidelines | 2025 |
| AI Adoption Framework | Artificial Intelligence Adoption Framework | 2025 |
| NAII | National AI Index (SDAIA-P123) | May 2025 |
| NDMO Standards | Data Management and Personal Data Protection Standards | 1.5, 2021 |
| Classification Policy | Data Classification Policy (NDMO) | 1.0, 2020 |
| Data Sharing Policy | Data Sharing Policy | 2.0, 2024 |
| Secondary Use Rules | General Rules for Secondary Use of Data | 1.0, 2025 |
| Data Monetization Policy | Data Monetization Policy | 1.0, 2026 |
| Open Data Policy | Open Data Policy (NDMO) | 1.0, 2020 |
| Freedom of Information Policy | Freedom of Information Policy (NDMO) | 1.0, 2020 |

- **SDAIA**: sdaia.gov.sa, which hosts the list of countries with adequate protection and the original documents.
- **National Data Governance Platform**: dgp.sdaia.gov.sa, for registration, breach notification, privacy impact assessment, and compliance assessment.
- Detailed summary of every document: `saudi-compliance-reference.md` in the JX Tech Studio project.

---

## 10. Change Log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-10-26 | First release, based on 26 official documents from SDAIA and the National Data Management Office |
