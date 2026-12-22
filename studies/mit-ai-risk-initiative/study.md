# Corpus study

## slug

mit-ai-risk-initiative

## title

What the MIT risk and mitigation repositories revealed about the AI Risk Registry

## short_title

MIT AI Risk Initiative

## published

2026-12-21

## baseline_release

202701.1-beta.02

## evaluated_release

202701.1-beta.03

## license_url

https://creativecommons.org/licenses/by/4.0/

## license_label

CC BY 4.0

## expected_totals

risks=3400 mitigations=2206 combinations=318052 adjudications=18 sources=15

## required_records

R-1660.005 R-2110.008 R-2120.003 R-2150.003 R-2240.018 R-2550.002 R-2710.005 R-3210.019 R-3210.020 R-4760.009

## source_links

MIT AI Risk Repository v5 (December 2026) | https://airisk.mit.edu/risks
MIT AI Risk Mitigation Repository (December 2026) | https://airisk.mit.edu/ai-risk-mitigations

## intro

We compared 3,400 risks and 2,206 mitigations from the MIT AI Risk Initiative with the 506 risks in the AI Risk Registry. The review led us to add 10 risks and revise five. It also showed why matching risks to mitigations by topic alone can miss a good match or suggest a misleading one.

## why_study

**Can a model meet its accuracy target and still mislead a reviewer?** Consider a classifier that beats its 85% accuracy target. Among predictions it consistently rates 99% likely to be correct, only 90% are right. A reviewer relying on those scores will underestimate how often the model makes a mistake.

MIT lists the risk under capability and robustness (7.3) and the mitigation under transparency and interpretability (7.4). Both come from the [same paper, page 13](https://arxiv.org/pdf/2410.23472#page=13). Matching by subdomain would miss the connection. Both entries point to a question the registry could not yet answer. **Do the model’s probabilities agree with observed outcomes?**

We used the two MIT repositories to look for other missing risks and to test how well we could connect risks with mitigations. MIT preserves descriptions from many publications, sometimes as brief as “Malware” (50.01.02). That label alone cannot tell us whether a model writes malicious code or an application loads an infected file. A study lets us acknowledge that uncertainty without forcing a match in a framework crosswalk.

## methodology

We used the December 2026 snapshots of MIT’s AI Risk Repository v5 and AI Risk Mitigation Repository. The risk workbook draws on 127 publications and the mitigation workbook on 47. We confirmed that 12 publications appeared in both. We traced repeated extracts to their sources so that a paper cited several times counted as one source of evidence.

1. **Independent review.** On 16 December, four AI model families reviewed each of the 2,206 mitigations against registry release `202701.1-beta.02` (8,824 responses). On 17 December, four families independently reviewed each of the 3,400 risks (13,600 judgments). We recorded the judgments of Sol, Gemini Neon, Grok and DeepSeek before revealing MIT’s risk classifications. Claude participated in the earlier mitigation review.
2. **Reconciliation.** A separate session of one of the reviewing model families compared the judgments. It separated compound entries into 5,446 risk descriptions and 4,028 interventions. A follow-up review of 65 randomly sampled cases from 637 straightforward four-way agreements retained the original first choice in 64 cases. That result tells us how stable those agreements were. It cannot tell us how often the reviewers were right across the full collection.
3. **Editorial decisions.** We checked 16 proposed changes against the original publications. We asked whether each risk fell within scope and whether it could occur while the nearest existing control worked, and vice versa. For harms, we compared the interests affected. Claude challenged the initial selection and DeepSeek challenged the revisions. The registry’s primary author, Van Lindberg, made the final decisions on 17–21 December.

## screening_intro

Each entry appears once. We classified it as partial if a single part had only a partial match or if one part matched and another exposed a possible gap. For the rest, a possible gap took priority over insufficient detail, which took priority over a match. We set aside material outside the registry’s scope.

## screening_rows

Covered | 1,936 | 1,358 | All in-scope parts matched existing risks.
Partially covered | 162 | 136 | Only some of the in-scope material matched.
Possible gap | 61 | 20 | A risk appeared to be missing or an existing definition needed review.
Insufficient detail | 1,078 | 292 | At least one part was too broad to classify.
Outside scope | 163 | 400 | The entire entry concerned matters such as public research funding or general IT practices.

## screening_caveat

**How many entries had at least one match?** Of the entries with insufficient detail, 387 risks and 172 mitigations had another part we could match. Including those entries brings the totals to 2,485 risks and 1,666 mitigations.

These figures helped us select cases for closer review. We did not verify every proposed match against the original publication, so the figures cannot establish how complete the registry is.

## highlight.calibration

MIT placed a risk and its mitigation in different categories even though both concern the reliability of confidence scores.

## case.calibration

Why check calibration separately from accuracy?

A classifier that is right only 90% of the time when it reports 99% confidence can still meet its accuracy target and decline questions it cannot answer. All four reviewers independently flagged that gap in MIT risk `62.15.02`. MIT mitigation `A2215_Gipiskis2024` describes the corresponding check.

We added R-2120.003 to distinguish calibration from overall task performance, knowing when to abstain and showing the reviewer what the model reported.

## records.calibration

R-2120.003
R-2120.002
R-2410.001
R-2110.001

## highlight.sycophancy

A model can reverse its recommendation to please a user without getting a single fact wrong.

## case.sycophancy

What distinguishes sycophancy from a factual error?

Ask a model to compare two designs using a fixed rubric. It recommends whichever design the user claims to have written. The evidence, the criteria and every fact in the answer stay the same.

MIT risk `77.02.02` and mitigation `A1257_Cui2024` helped us isolate this failure of independent judgment. R-2110.008 covers the change in assessment even when there is no hallucination or evidence that the model learned to exploit a training reward.

## records.sycophancy

R-2110.008
R-2120.001
R-2210.001
R-2240.015

## highlight.escalation

A protected employee may still have to report a safety concern to the manager responsible for it.

## case.escalation

Can a reporting channel work while a reporter remains at risk?

An employee can take a concern directly to the board and still face retaliation. Conversely, a company can protect employees from retaliation while requiring all reports to go through the manager whose decision is in question.

MIT interventions `A0897_Jones2024`, `A1067_Somani2025` and `A3014_PAI2024` helped us separate the reporting route (R-3210.019) from protection against suppression and retaliation (R-3210.012). The latter also protects authorized external testers who have no need for an employee reporting channel.

## records.escalation

R-3210.019
R-3210.012
R-4780.003

## highlight.individual_fairness

Equal outcomes across groups can hide inconsistent treatment of comparable individuals.

## case.individual_fairness

What can a group comparison miss?

A résumé screener penalizes one of two equally valid date formats. If otherwise identical applications use both formats equally often in each group, the groups receive the same average score. Two equally qualified applicants can still receive different scores.

Conversely, a model can score comparable applicants consistently within each occupation while systematically undervaluing occupations dominated by one group. MIT mitigation `A0567_Radanliev2025` prompted us to distinguish consistency for comparable individuals (R-2150.003) from group disparities (R-2150.001).

## records.individual_fairness

R-2150.003
R-2150.001
R-2110.002
R-4510.004

## bridging

MIT assigns categories to risks and mitigations but does not pair individual entries across the two workbooks. We tried three ways to find connections.

**Shared categories.** Matching by named subdomain produced 318,052 possible pairs. Security alone accounted for 109,968 (348 risks × 316 mitigations). Requiring the same publication as well reduced the count to 2,019. Only 141 of those pairs matched a common registry risk.

**Similar wording.** We compared titles and descriptions using TF-IDF cosine similarity, omitting category labels and source identifiers. Of 2,206 mitigations, 2,103 had a unique closest risk with a positive score. Where both entries had named subdomains, the closest match shared the same subdomain in 473 of 1,538 searches starting from a mitigation (30.8%) and 875 of 2,610 starting from a risk (33.5%).

Within the same publication, the closest risk shared the mitigation’s subdomain in 174 of 433 comparisons, against 48.5 expected if we chose a risk at random from that publication.

Similar words can hide different problems. A mitigation addressing geopolitical chokepoints in semiconductor supply chains (`A2663_Maas2023`) and a risk involving compromised software supply chains (`105.01.06`) were each other’s closest text match. Securing a software dependency does little to address a shortage of chips.

**Shared risks and causes.** We compared each workbook separately with the original 506 registry risks. Both workbooks had matches for 210 registry risks. Another 114 matched only risk entries and 112 matched only mitigations. We found no match in either workbook for the remaining 70.

We then combined the same-publication, same-subdomain pairs with the nearest text matches across and within publications. The table counts each of the 7,327 distinct pairs once. A shared risk takes precedence over a causal link, and a causal link takes precedence over a shared pattern.

A mitigation can address a cause upstream. For example, correcting skew in training data (R-2610.010) may reduce disparities in model behavior (R-2150.001). By contrast, altering text to fool a model and altering images to fool one belong to the same pattern, but a defense against one may leave the other untouched. Even a shared registry risk can account for just one part of a complex intervention. Each proposed pairing still needs review.

A registry match also leaves practical questions open. MIT’s PRIMER framework distinguishes who acts, when and by what means. Two interventions can address the same risk at different stages and require different people to act. Keep those details with the intervention when using these results.

## correspondence_rows

Both entries matched the same registry risk | 551
A direct causal link connected different risks | 409
The risks shared only a parent pattern | 164
Both entries had matches, but no direct connection | 2,871
One or both entries lacked a registry match | 3,332
Total distinct pairs | 7,327

## adjudications_intro

We reviewed 16 proposals. Two involved both adding a risk and revising an existing one, yielding 18 decisions. We added 10 risks, revised five, left two proposals open for more evidence and closed one. The table gives the reason for each decision and links to the underlying research.

The registry grew from 506 risks in `202701.1-beta.02` to 518 in `202701.1-beta.03`. Separate reviews added the other two risks, which concern biased evidence selection (R-2110.007) and bias in benchmark results (R-2420.006).

## subdomains_intro

Of the 24 named subdomains, 23 appear in both workbooks. AI welfare and rights (7.5) has seven risks and no coded mitigations. We counted pairs only for named subdomains, covering 3,149 risks and 1,806 mitigations. A dash marks a category we left out of the calculation.

The labels sometimes differ. For example, the mitigation workbook adds “obtaining” to 2.1. Counts reflect which sources MIT collected and how they were divided into entries. They do not measure how often a risk occurs.

## sources_intro

We compared titles, DOIs and URLs. The 12 confirmed matches account for 499 risk entries and 753 mitigations. Two citation keys, `Lu2024` and `Wang2025`, identify different papers in the two workbooks. We also left out the Bengio report because the workbooks give different years for the same URL.

## attribution

The MIT AI Risk Initiative (MIT FutureTech, Peter Slattery and colleagues) published both workbooks under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We used the following unchanged files. The SHA-256 digests identify the versions we examined.

- [AI Risk Repository v5](https://airisk.mit.edu/risks), `AI-Risk-Repository-v5-December-2026.xlsx` (17 December 2026). SHA-256 `cf9a31c937841197dd1514fd4a3edd87bad14513bfd90c7a0bf4aa4edab36874`
- [AI Risk Mitigation Repository](https://airisk.mit.edu/ai-risk-mitigations), `AI-Risk-Mitigation-Repository.xlsx` (December 2026). SHA-256 `6185b0edb0d60451040728d825241f4825a4fbc0e46fd7853e46dc72bfbb170f`

The workbooks give full author credits and bibliographies. We performed the comparisons and drew the conclusions. MIT and the MIT AI Risk Initiative have not endorsed them.

Van Lindberg and the AI Risk Registry Contributors license this report and its three companion tables under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Registry definitions, relationships and crosswalks retain their separate license and additional permissions.

## citations

Gipiškis et al. (2024) | https://arxiv.org/pdf/2410.23472
Guo et al. (2017) | https://arxiv.org/pdf/1706.04599#page=1
Sharma et al. (2023) | https://arxiv.org/pdf/2310.13548#page=3
Cui et al. (2024) | https://arxiv.org/pdf/2401.05778#page=14
MITRE LILAC (2024) | https://www.mitre.org/sites/default/files/2024-10/PR-24-2767-Emerging-Risks-Mitigations-Public-Chatbots-LILAC-v1.pdf#page=23
ForesightSafety Bench (2026) | https://arxiv.org/pdf/2602.14135#page=7
Partnership on AI (2024) | https://partnershiponai.org/resource/risk-mitigation-strategies-for-the-open-foundation-model-value-chain/
Shi et al. (2024) | https://arxiv.org/pdf/2412.17686#page=76
Chen et al. (2025) | https://arxiv.org/pdf/2512.05929#page=13
TEQSA Assessment Reform Guidance | https://www.teqsa.gov.au/about-us/news-and-events/latest-news/assessment-reform-age-artificial-intelligence
Jones (2024) | https://adamjones.me/blog/ai-regulator-toolbox/
Somani et al. (2025) | https://www.rand.org/pubs/research_reports/RRA3847-1.html
Radanliev (2025) | https://www.frontiersin.org/journals/political-science/articles/10.3389/fpos.2025.1561776/full
Dwork et al. (2012) | https://arxiv.org/abs/1104.3913
International AI Safety Report (2026) | https://internationalaisafetyreport.org/sites/default/files/2026-02/international-ai-safety-report-2026.pdf
Frontier Model Forum (2025) | https://www.frontiermodelforum.org/technical-reports/frontier-mitigations/
Schuett et al. (2023) | https://arxiv.org/pdf/2305.07153
NIST AI 600-1 (2024) | https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf
Uuk et al. (2024) | https://arxiv.org/abs/2412.02145
Baniecki et al. (2022) | https://mlanthology.org/ecmlpkdd/2022/baniecki2022ecmlpkdd-fooling/
Marchal et al. (2024) | https://arxiv.org/pdf/2406.13843#page=9
Abercrombie et al. (2024) | https://arxiv.org/pdf/2407.01294#page=19
