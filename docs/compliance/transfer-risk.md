# Transfer Risk Assessment: Hosting in Lithuania

Rules: XFER-01, XFER-02, XFER-03, XFER-05 · Last updated: 2026-12-24

## 1. What is transferred (XFER-01)

| Item | Detail |
|---|---|
| Data | Comments (name, comment text, dates, consent records), privacy request records, deletion log, backend logs, nginx logs (full IP address and audited URL), and in memory: IP addresses, submitted URLs and audit results |
| Sensitive data | None requested. Emails, phone and ID numbers are refused in comments (DIS-04) |
| People | Site visitors who comment, audit a URL or send a privacy request |
| Recipient | Hostinger International Ltd (Cyprus), hosting provider and processor |
| Where | Hostinger data center in Vilnius, Lithuania. Backups are on the same server (SEC-07) |
| How long | Until about December 2027, when the server may move. This assessment must be redone before any move |
| Volume and frequency | Continuous, small scale |
| Remote access | The team reaches the server from Saudi Arabia. Remote access from any other country is also a transfer: to_confirm |

The frontend also loads Google Analytics and Google AdSense, which send visitor data to Google directly from the browser. They are listed in [data-map.yaml](data-map.yaml) and need their own review with the frontend.

## 2. Hosting inside the Kingdom (XFER-02)

Not used today. Moving to a Saudi cloud region would remove most of this assessment. Worth checking before the December 2027 move: to_confirm.

## 3. Legal route (XFER-03)

| Route | Status |
|---|---|
| (a) Lithuania on SDAIA's list of countries with adequate protection | Not verified: the SDAIA site could not be read on 2026-12-20. Check sdaia.gov.sa directly: to_confirm |
| (b) Standard Contractual Clauses | The chosen route |

**Known gap, open (recorded 2026-12-23).** XFER-03 asks for SDAIA's Standard Contractual Clauses with their text unmodified. Hostinger's DPA, which is part of its Terms of Service, uses the **EU** SCCs (Decision 2021/914, Modules 2 and 3), not SDAIA's. So the transfer has no confirmed route under XFER-03 yet.

| | |
|---|---|
| Decision | Pending. To be made **before launch**, together with Bayanuk (بيانك), because both products run on the same Hostinger server and need the same answer |
| Options | Hostinger signs SDAIA's clauses, Lithuania is confirmed on SDAIA's adequacy list (route a), or the hosting moves (section 2) |
| Until then | Nothing changes in the code or the hosting |

## 4. Recipient safeguards (from Hostinger's official pages, read 2026-12-20)

| Topic | What Hostinger states | Source |
|---|---|---|
| Contract | DPA annexed to the Terms of Service; deemed accepted with them | [DPA](https://www.hostinger.com/legal/dpa), revised 2026-11-27 |
| Breach notice | "Without undue delay", no hour limit (DPA 7.1). Our rule BRE-05 expects 24 hours | DPA |
| Deletion | Customer data deleted 30 days after the contract ends | DPA, section 11 |
| Backups | Kept for a "limited period"; no duration given | [Privacy policy](https://www.hostinger.com/legal/privacy-policy), revised 2026-12-15 |
| Sub-processors | AWS, Google Cloud, Cloudflare, MailChannels, Proofpoint, Anthropic, spectra tech, Vonage. Countries not stated | DPA, appendix 3 |
| Onward transfer (XFER-07) | Through the EU SCCs to non-adequate countries | DPA 9.1 |
| AI training | Not stated for hosted customer content | Privacy policy |

## 5. Risks

| Risk | Likelihood | Impact | Safeguard |
|---|---|---|---|
| Access by Lithuanian or EU authorities | Low | Low: comments are already public | Data minimised: no emails, phones or IDs stored |
| Hosting provider staff or sub-processor access | Low | Medium | DPA confidentiality; database not encrypted at rest (see security.md) |
| Breach reported late | Medium | Medium | DPA has no hour limit; ask Hostinger for 24 hours: to_confirm |
| Old backups keep commenters' emails | Medium | Medium | Left to expire on their own (Jana, 2026-12-23); the last one expires 7 days after the release without emails is deployed to production |
| Contract route not valid under XFER-03 | Medium | High | Known gap: decide before launch, together with Bayanuk (section 3) |

## 6. Decision

The transfer is acceptable for the current data **only if** the section 3 gap is closed and the DPA is accepted from the company account before launch. Approval: to_confirm. Record the assessment with SDAIA's tool on the National Data Governance Platform once JX is registered (BRE-01, DOC-03).
