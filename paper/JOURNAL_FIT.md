# Journal selection: evidence and fit

Selected target: **Journal of Network and Systems Management (JNSM)**, Springer,
print ISSN 1064-7570, e-ISSN 1573-7705.

Every claim below was read on the publisher's own page on 2026-12-18. Third-party
indexing sites were used only to cross-check, never as the source of a number.

## 1. Cost to publish: zero on the subscription route

Source: <https://link.springer.com/journal/10922/submission-guidelines>
(section *Instructions for Authors → Editorial procedure → Article Charges*),
verbatim:

> "Article Charges: The journal does not charge a submission fee or publication
> fee. If your article is accepted for publication, it will be published without
> incurring any cost to the authors. However, authors are offered the option to
> publish your accepted article as Open Access. ... Please note color art is free
> of charge for the online publication."

Consequences for a no-funding author:

* Subscription (non-OA) route: **0** submission fee, **0** publication fee,
  **0** colour-figure charge online.
* Open Choice is an *option* the author may decline; nothing in the route forces
  an APC.
* The same page states no page charges anywhere, and no free-page ceiling that
  could be exceeded. There is therefore no overlength fee to budget for — unlike
  IEEE/ACM transactions where pages beyond a free allowance are billed per page.
  This is why the paper reports a page count (25 pages incl. figures and
  references) without a length constraint to respect.

Cross-checks (not used as evidence): Springer's journal home page marks the
publishing model as *Hybrid*, which is consistent with "subscription by default,
OA optional".

## 2. Indexing and standing

Source: <https://link.springer.com/journal/10922> (Journal metrics and Journal
information panels):

* Indexed in **Science Citation Index Expanded (SCIE)** — listed explicitly in
  the journal's abstracting and indexing list, together with Scopus, DBLP,
  EI Compendex, INSPEC.
* Journal Impact Factor **3.6 (2025)**; 5-year JIF 3.6 (2025).
* Median submission-to-first-decision: **31 days**.
* Editor-in-Chief: Rémi Badonnel. Publishing model: Hybrid.

## 3. Scope fit

Source: <https://link.springer.com/journal/10922/aims-and-scope>, verbatim
excerpt:

> "The Journal of Network and Systems Management features peer-reviewed original
> research and case studies in the fields of network and systems management. ...
> The journal also covers emerging management paradigms (e.g. network function
> virtualization, edge/fog computing, network slicing, and in-band network
> telemetry) and new management-enabling technologies (such as deep learning and
> big data analysis). ... We highlight that the journal focuses on network and
> systems management. Therefore, manuscripts submitted to the journal are
> expected to cover management issues and solutions. Articles without this
> emphasis are out of the scope."

Mapping to this manuscript:

| JNSM scope element | Where the paper addresses it |
|---|---|
| network and **systems** management | the managed element is a microservice system; the paper is about its health management loop (§1, §4) |
| management-enabling technologies (deep learning) | the early-warning predictor is an LSTM used as a management component, evaluated as such (§5.4–5.7) |
| management paradigms (NFV, edge, telemetry) | push-based sidecar telemetry and dependency-graph diagnosis of a cloud-native platform (§4.2–4.5) |
| "expected to cover management issues and solutions" | the three operator questions (healthy / where / about to break), the alarm-budget protocol, and the coupling between detection and diagnosis (§5.2, §5.6, §7) |

The last row is the reason this manuscript belongs here rather than in a
machine-learning venue: its unit of contribution is a management property
(alarm budget, candidate-set size, lead time), not a model architecture. The
ablation that shows logistic regression matching the LSTM on F1 (§5.7) would be
a weakness in an ML venue and is a finding in a management venue.

## 4. Submission-format requirements and how they are met

Source: the same submission-guidelines page.

| Requirement | Status |
|---|---|
| Abstract 150–250 words | 248 words (`paper/010_abstract.tex`) |
| 4–6 keywords | 6 |
| Decimal headings, max 3 levels | `\section` / `\subsection` / `\paragraph`, no deeper |
| Numbered citations in square brackets | `sn-mathphys-num` bibliography style |
| DOIs as full links in the reference list | every entry carries `doi = {10....}` |
| "Statements and Declarations" section | present (funding, competing interests, ethics, data, code, contribution, AI-tool use) |
| Data availability statement | present, points at the artifact and the seeds |
| Single-blind review | author and affiliation given, no anonymisation needed |
| LaTeX accepted; Springer Nature template recommended | `sn-jnl` class vendored in `paper/` |
| Figures ≥ 300 dpi, colour free online | figures written at 300 dpi, colour used |
| Editable source files at submission | `.tex`, `.bib`, `.png`, class and bst in `paper/` |

## 5. Why not the alternatives

* **IEEE Access** — fully open access, mandatory APC; excluded by the zero-cost
  requirement.
* **ACM journals** (e.g. TAAS, TOCS) — ACM moves to full open access on
  2026-01-01; excluded by the brief and by cost.
* **IEEE Transactions on Network and Service Management** — excellent scope fit,
  but a page allowance with overlength charges and an IEEE copyright form make
  the zero-cost path conditional on staying inside the allowance; JNSM has no
  such clause at all, which is the safer choice for an author with no funding.
* **Elsevier subscription journals (JSS, FGCS)** — the subscription route is also
  free, but their author pages could not be retrieved reliably during this pass,
  and a verified quote is a submission requirement here. JNSM's page states the
  zero-cost policy in one unambiguous sentence.

## 6. Open risk on the cost side

Springer Nature may apply an APC if the author *chooses* Open Choice, and some
Springer titles occasionally run funded-OA-only special issues. If the editor
offers a special issue, the author must confirm that the subscription route is
still available before accepting the invitation. The quoted policy is the
journal's general policy as of 2026-12-18.
