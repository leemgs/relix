# ReLiX reference audit — 2026-12-31 (live, 100% of references)

> **What this page gives you:** the 2026-12-31 live check of all **21 references** of the ReLiX manuscript — 21/21 real, 0 retracted, 5 entries corrected, the `verify_refs.py` defects that had let two wrong names through, and the per-reference table.

## At a glance

| Item | Value | Source |
|---|---:|---|
| Bibliography entries | **21** (11 `@article` · 10 `@inproceedings`) | §1 |
| Live-verified · fabricated · retracted | **21 / 21** ✅ · 0 · 0 | §1 |
| Entries corrected | **5** — 2 author given names · 1 name particle · 2 missing venues | §1 · §3.1 |
| DOIs added | 0 (all 21 already had a DOI; all resolve via doi.org HTTP 302) | §1 |
| Tool defects fixed in `paper/tools/verify_refs.py` | **4** (+ report header) | §3.2 |
| PDF rebuild | **25 → 25 pages** · 0 errors · 0 undefined · layout PASS | §1 |

```mermaid
pie showData
  title "21 references by DOI registry (primary source)"
  "Crossref" : 19
  "DataCite, arXiv DOI" : 2
```

OpenAlex was used as an independent second pass on all 21 entries (§2).

### The five corrections

| Bib key | Kind | Status in §4 |
|---|---|---|
| `ahmad2017unsupervised` | wrong given name | verified; author given name fixed |
| `ren2019time` | wrong given name | verified; author given name fixed |
| `basiri2016chaos` | particle "de" dropped when rendered | verified; author particle rendering fixed |
| `malhotra2016lstm` | empty venue | verified; venue added |
| `kingma2015adam` | empty venue | verified; venue added |


![Donut: 5 of 21 references corrected — 2 author given names, 1 name particle, 2 missing venues](figures/refaudit_corrections.svg)

<sub>Counts from the table above and §1.</sub>

### Why the earlier check missed two names (§3.2, §5)

```mermaid
flowchart LR
  OLD["Old verify_refs.py<br/>first-author family only"] --> PASS["'Agha, Zurkhif' and 'Zhang, Qiao'<br/>passed as match"]
  PASS --> AUD["Live audit 2026-12-31<br/>Crossref + OpenAlex + S2"]
  AUD --> FIX["Bib fixed: Zuha, Qi"]
  AUD --> TOOL["Tool fixed: every author compared<br/>--fix idempotent"]
  TOOL --> RE["Re-run: 21 entries<br/>0 not found · 0 corrected"]
```

---


**Paper**: ReLiX — "ReLiX: Reliability Forecasting in Continuous Integration Pipelines under Resource Constraints" manuscript for *Journal of Network and Systems Management* (Springer), `paper/main.tex` (project folder `paper-00-04-relix-jnsm-journal`).
**Repository**: `leemgs/relix`, branch `main` (pre-audit HEAD `d795f6ab1ce4ab85aba74813cd6e4128b95d8cba`).
**Bibliography audited**: `paper/reference-data.bib` — the only bibliography used by `paper/main.tex` (`\bibliography{reference-data}`); no `\bibitem` lists or appendix references exist in the repository.
**Audit date**: 2026-12-31 (KST), against live API and publisher records.

## 1. Audit summary

| Item | Result |
|---|---|
| Bibliography entries | **21** (11 `@article`, 10 `@inproceedings`) |
| References live-verified | **21 / 21 (100%)** |
| Real, existing, matching records | **21** |
| Fabricated / hallucinated / nonexistent / misattributed | **0** |
| Retracted (Crossref `update-to` / OpenAlex `is_retracted`) | **0** |
| Confirmed errors corrected | **5 entries** (2 wrong author given names; 1 author name particle that was dropped when rendered; 2 missing venues on `@inproceedings` entries) |
| DOIs / official URLs added | **0** — all 21 entries already carried a DOI; every DOI was re-resolved live (`https://doi.org/<doi>` → HTTP 302 to the publisher / arXiv record) |
| Formatting normalised (no rendered-text change) | All 21 titles: redundant brace layers `{{{{Title}}}}` → standard case-protecting `{{Title}}` |
| Tooling fixed | `paper/tools/verify_refs.py` (see Section 3.2) |
| `\cite`–bibliography sync | 22 `\cite` commands → 21 unique keys ↔ 21 entries; 0 undefined, 0 uncited, 0 duplicate keys/titles/DOIs |
| PDF rebuilt | Yes — **25 pages**, 705,113 bytes, SHA-256 `1716d599f70328acf7274b97fd6b11a997363b88de97a5540ec3554d238171f5` |
| Build checks | 0 LaTeX errors · 0 undefined citations/references · 0 `??` / `[?]` in text · 0 Overfull hbox · `paper/tools/check_layout.py` → PASS (worst margin overflow 0.0 pt) · page count unchanged (25 → 25) |
| Prose / numbers touched | None — word-level diff of the old and new PDF shows only the reference-list changes of Section 3 (plus line-break differences from the TeX engine, see Section 5) |

## 2. Method and sources

For every entry the fields **title, authors (family and given names, in order), year, venue/booktitle/journal, volume/issue, pages, DOI/URL** were compared with the entry's official record; duplicate titles/DOIs and retraction markers were scanned. Working files (not committed): `/workspace/scratch/ref_audit_relix/` (`fetch_all.py`, `compare.py`, `summarize.py`, `raw_meta.json`, `cache/`).

| Verification source | Entries | Details compared |
|---|---:|---|
| Crossref REST — `https://api.crossref.org/works/<doi>` | 19 | title/subtitle, every author given/family name and order, container-title, volume, issue, page, print/online year, DOI, `update-to`/retraction relations |
| DataCite — `https://api.datacite.org/dois/<doi>` (arXiv DOIs) | 2 (`malhotra2016lstm`, `kingma2015adam`) | title, all creators, publication year, resource type (Preprint), landing URL |
| OpenAlex — `https://api.openalex.org/works/https://doi.org/<doi>` (independent second pass) | 21 | display title, all authors, year, venue, biblio (volume/issue/first-last page), `is_retracted = false` for all 21, OpenAlex work ID recorded in the table |
| `https://doi.org/<doi>` HEAD redirect | 21 | every DOI resolves with HTTP 302 to the publisher (IEEE Xplore, ACM DL, ScienceDirect/Elsevier, OUP, MIT Press, T&F) or arXiv |
| arXiv API — `https://export.arxiv.org/api/query?id_list=...` | 2 | title, author list, submission/update dates, `journal_ref`, author `comment` (v2) |
| Semantic Scholar Graph API — `https://api.semanticscholar.org/graph/v1/paper/DOI:<doi>` | 4 (author-name cross-check) | author list for the entries flagged by the Crossref author comparison |
| Web search / publisher pages | 4 | ScienceDirect + Mendeley/author list for `ahmad2017unsupervised`; ACM DL full text + KDD 2019 program for `ren2019time`; IEEE Xplore landing page for `wu2020microrca`; ICML 2016 Anomaly Detection Workshop accepted-papers page for `malhotra2016lstm`; UvA DARE record + arXiv cover page ("Published as a conference paper at ICLR 2015") for `kingma2015adam` |
| Repo tooling — `python paper/tools/verify_refs.py` (strengthened, Section 3.2) | 21 | re-run after the fixes: 21 entries, 0 not found, 0 corrected; regenerated `paper/REFERENCE_CHECK.md` |

Notes on sources: ACM DL landing pages and full text were read through web-search excerpts (the site blocks scripted fetches); `dblp.org` answered scripted requests with a bot-check page, so DBLP was not used. Crossref metadata is publisher-deposited for all 19 Crossref DOIs, and every entry was independently confirmed by OpenAlex (title + authors + biblio match for all 21).

## 3. Corrections applied (before → after)

### 3.1 Bibliography entries

| Bib key | Field | Before | After | Evidence |
|---|---|---|---|---|
| `ahmad2017unsupervised` | `author` | `… and Agha, Zurkhif` | `… and Agha, Zuha` | Crossref `10.1016/j.neucom.2017.04.070` → `Agha, Zuha`; OpenAlex W2620661538 → "Zuha Agha"; Semantic Scholar DOI lookup → "Zuha Agha"; ScienceDirect author list (via search excerpt) → "Zuha Agha (University of Pittsburgh)". `Zurkhif` is not an author of this paper |
| `ren2019time` | `author` | `… and Zhang, Qiao` | `… and Zhang, Qi` | Crossref `10.1145/3292500.3330680` → `Zhang, Qi`; OpenAlex W2948517885 → "Qi Zhang"; Semantic Scholar → "Qi Zhang"; ACM DL author list (KDD '19 full text: e-mail `qizhang@microsoft.com`) → "Qi Zhang" |
| `basiri2016chaos` | `author` | `… and de Rooij, Ruud and …` | `… and {de Rooij}, Ruud and …` | Crossref `10.1109/ms.2016.60` → `de Rooij, Ruud`; OpenAlex W2358431938 → "R.C.M. de Rooij". BibTeX split the prefix `de` into a `von` part that `sn-mathphys-num.bst` does not print, so the PDF read "Rooij, R."; brace-protecting the family name restores the published name "de Rooij, R." (PDF ref [6] after: "Basiri, A., Behnam, N., de Rooij, R., …") |
| `malhotra2016lstm` | `booktitle` | `` (empty) | `ICML 2016 Anomaly Detection Workshop` | arXiv API `1607.00148` v2 comment: "Accepted at ICML 2016 Anomaly Detection Workshop, New York, NY, USA, 2016"; workshop accepted-papers page lists "LSTM-based Encoder-Decoder for Multi-sensor Anomaly Detection — Pankaj Malhotra, Anusha Ramakrishnan, Gaurangi Anand, Lovekesh Vig, Puneet Agarwal, Gautam Shroff". The PDF previously printed "…Detection. (2016)." with no venue (ref [11]); now "In: ICML 2016 Anomaly Detection Workshop (2016)". DOI remains the arXiv DOI `10.48550/arXiv.1607.00148` (resolves to https://arxiv.org/abs/1607.00148) |
| `kingma2015adam` | `booktitle` | `` (empty) | `3rd International Conference on Learning Representations (ICLR 2015)` | arXiv API `1412.6980` v9 comment: "Published as a conference paper at the 3rd International Conference for Learning Representations, San Diego, 2015"; arXiv cover page "Published as a conference paper at ICLR 2015"; UvA DARE record: event "International Conference on Learning Representations 2015", DOI `10.48550/arXiv.1412.6980`. The PDF previously printed "…Optimization. (2015)." with no venue (ref [21]); now "In: 3rd International Conference on Learning Representations (ICLR 2015) (2015)" |

No other bibliographic field was changed: all 21 titles, all other author names, venues, years, volumes, issues, pages and DOIs already matched the publisher/Crossref/OpenAlex records (verified field by field).

### 3.2 Reference-database formatting and verification tooling

* `paper/reference-data.bib` — every `title` field carried two extra brace layers (`{{{{Title}}}}`, produced by a `verify_refs.py --fix` bug that added a layer on every run). All 21 were normalised to the standard case-protecting form `{{Title}}`. The rendered reference list is byte-identical in wording (BibTeX strips the outer delimiters and the remaining braces protect case exactly as before).
* `paper/tools/verify_refs.py` — four defects fixed, all of which had let the two wrong given names pass the previous report as "match":
  1. **Author comparison was first-author-family-only** (`sim(first author family) < 0.85` plus an author count). It now compares **every** author's combined family/given tokens (`person_match`), tolerating initials either way (`J.O.` ↔ `Jeffrey O.`) and Crossref's occasional family-name folding (`Raghav Rao, H.` ↔ `Rao, H. Raghav`) but rejecting different given names (`Zurkhif` vs `Zuha`, `Qiao` vs `Qi`).
  2. **`--fix` kept the old author string when only the first author family and author count matched**; it now keeps it only when all authors pass `person_match`.
  3. **`--fix` added a newline to every rewritten entry** (blank lines grew on every run) and **added a brace layer to every title** (4 → 5 → 6 …); both are fixed and `--fix` is now idempotent (verified: two consecutive runs produce identical bytes).
  4. **`--fix` overwrote an authored venue with an empty `booktitle`** for DOI records that have no container title (DataCite arXiv deposits); it now keeps the existing venue when the metadata has none.
  5. The generated `paper/REFERENCE_CHECK.md` header now states the compared fields (title, every author, venue, year, volume, issue, pages, DOI).
* `paper/REFERENCE_CHECK.md` — regenerated by the fixed tool: 21 entries, 0 not found, 0 corrected.

**No DOIs or URLs were added**: every entry already had a live, verified DOI and every DOI resolved to the publisher/arXiv record.

## 4. Complete verification table (all 21 references)

Every row was verified live on 2026-12-31. "verified (exact)" = title, all authors, year, venue, volume/issue/pages and DOI match the publisher record (Crossref) and the independent OpenAlex record; `is_retracted = false`; DOI resolves via `doi.org`.

<details><summary>Show all 21 rows (type, venue, verification source and ID, link, status)</summary>

| # | Bib key | Type | Venue / booktitle, vol(issue), pages (year) | Verification source & ID | Link | Status |
|---|---|---|---|---|---|---|
| 1 | `kephart2003vision` | article | Computer 36(1), 41-50 (2003) | Crossref `10.1109/mc.2003.1160055` + OpenAlex `W1990911977` | https://doi.org/10.1109/mc.2003.1160055 | verified (exact) |
| 2 | `huebscher2008survey` | article | ACM Computing Surveys 40(3), 1-28 (2008) | Crossref `10.1145/1380584.1380585` + OpenAlex `W1999392360` | https://doi.org/10.1145/1380584.1380585 | verified (exact) |
| 3 | `salehie2009self` | article | ACM Transactions on Autonomous and Adaptive Systems 4(2), 1-42 (2009) | Crossref `10.1145/1516533.1516538` + OpenAlex `W1964137226` | https://doi.org/10.1145/1516533.1516538 | verified (exact) |
| 4 | `ghosh2007selfhealing` | article | Decision Support Systems 42(4), 2164-2185 (2007) | Crossref `10.1016/j.dss.2006.06.011` + OpenAlex `W2099662505` | https://doi.org/10.1016/j.dss.2006.06.011 | verified (exact) |
| 5 | `burns2016borg` | article | Communications of the ACM 59(5), 50-57 (2016) | Crossref `10.1145/2890784` + OpenAlex `W2290712622` | https://doi.org/10.1145/2890784 | verified (exact) |
| 6 | `basiri2016chaos` | article | IEEE Software 33(3), 35-41 (2016) | Crossref `10.1109/ms.2016.60` + OpenAlex `W2358431938` | https://doi.org/10.1109/ms.2016.60 | verified; author particle rendering fixed |
| 7 | `roberts1959control` | article | Technometrics 1(3), 239-250 (1959) | Crossref `10.1080/00401706.1959.10489860` + OpenAlex `W4229980202` | https://doi.org/10.1080/00401706.1959.10489860 | verified (exact) |
| 8 | `page1954continuous` | article | Biometrika 41(1-2), 100-115 (1954) | Crossref `10.1093/biomet/41.1-2.100` + OpenAlex `W2051903196` | https://doi.org/10.1093/biomet/41.1-2.100 | verified (exact) |
| 9 | `chandola2009anomaly` | article | ACM Computing Surveys 41(3), 1-58 (2009) | Crossref `10.1145/1541880.1541882` + OpenAlex `W2122646361` | https://doi.org/10.1145/1541880.1541882 | verified (exact) |
| 10 | `hochreiter1997long` | article | Neural Computation 9(8), 1735-1780 (1997) | Crossref `10.1162/neco.1997.9.8.1735` + OpenAlex `W2064675550` | https://doi.org/10.1162/neco.1997.9.8.1735 | verified (exact) |
| 11 | `malhotra2016lstm` | inproceedings | ICML 2016 Anomaly Detection Workshop (arXiv:1607.00148) (2016) | DataCite `10.48550/arXiv.1607.00148` + arXiv API `1607.00148` + OpenAlex `W2474046725` | https://doi.org/10.48550/arXiv.1607.00148 | verified; venue added |
| 12 | `hundman2018detecting` | inproceedings | Proceedings of the 24th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining, 387-395 (2018) | Crossref `10.1145/3219819.3219845` + OpenAlex `W2786827964` | https://doi.org/10.1145/3219819.3219845 | verified (exact) |
| 13 | `du2017deeplog` | inproceedings | Proceedings of the 2017 ACM SIGSAC Conference on Computer and Communications Security, 1285-1298 (2017) | Crossref `10.1145/3133956.3134015` + OpenAlex `W2767094836` | https://doi.org/10.1145/3133956.3134015 | verified (exact) |
| 14 | `sakurada2014anomaly` | inproceedings | Proceedings of the MLSDA 2014 2nd Workshop on Machine Learning for Sensory Data Analysis, 4-11 (2014) | Crossref `10.1145/2689746.2689747` + OpenAlex `W2127979711` | https://doi.org/10.1145/2689746.2689747 | verified (exact) |
| 15 | `ahmad2017unsupervised` | article | Neurocomputing 262, 134-147 (2017) | Crossref `10.1016/j.neucom.2017.04.070` + OpenAlex `W2620661538` + Semantic Scholar | https://doi.org/10.1016/j.neucom.2017.04.070 | verified; author given name fixed |
| 16 | `ren2019time` | inproceedings | Proceedings of the 25th ACM SIGKDD International Conference on Knowledge Discovery & Data Mining, 3009-3017 (2019) | Crossref `10.1145/3292500.3330680` + OpenAlex `W2948517885` + ACM DL / Semantic Scholar | https://doi.org/10.1145/3292500.3330680 | verified; author given name fixed |
| 17 | `kandula2009detailed` | inproceedings | Proceedings of the ACM SIGCOMM 2009 conference on Data communication, 243-254 (2009) | Crossref `10.1145/1592568.1592597` + OpenAlex `W2110699951` | https://doi.org/10.1145/1592568.1592597 | verified (exact) |
| 18 | `wu2020microrca` | inproceedings | NOMS 2020 - 2020 IEEE/IFIP Network Operations and Management Symposium, 1-9 (2020) | Crossref `10.1109/noms47738.2020.9110353` + OpenAlex `W2999561215` + IEEE Xplore | https://doi.org/10.1109/noms47738.2020.9110353 | verified (exact) |
| 19 | `kingma2015adam` | inproceedings | 3rd International Conference on Learning Representations (ICLR 2015) (arXiv:1412.6980) (2015) | DataCite `10.48550/arXiv.1412.6980` + arXiv API `1412.6980` + OpenAlex `W1522301498` + UvA DARE | https://doi.org/10.48550/arXiv.1412.6980 | verified; venue added |
| 20 | `dang2019aiops` | inproceedings | 2019 IEEE/ACM 41st International Conference on Software Engineering: Companion Proceedings (ICSE-Companion), 4-5 (2019) | Crossref `10.1109/icse-companion.2019.00023` + OpenAlex `W2944703101` | https://doi.org/10.1109/icse-companion.2019.00023 | verified (exact) |
| 21 | `nedelkoski2019anomaly` | inproceedings | 2019 19th IEEE/ACM International Symposium on Cluster, Cloud and Grid Computing (CCGRID), 241-250 (2019) | Crossref `10.1109/ccgrid.2019.00038` + OpenAlex `W2955169411` | https://doi.org/10.1109/ccgrid.2019.00038 | verified (exact) |

</details>

## 5. Notes, conflicts and author-decision items

* **`kingma2015adam` year vs DOI date** — the entry is the ICLR 2015 conference paper (`year = 2015`, booktitle ICLR 2015), while its DOI `10.48550/arXiv.1412.6980` is the arXiv deposit dated 2014-12-22 (DataCite `publicationYear = 2014`; DataCite title "Adam: A Method for Stochastic Optimization", creators Kingma, Diederik P.; Ba, Jimmy). ICLR has no DOI of its own. This discrepancy was already documented in `paper/tools/verify_refs.py` (`OVERRIDES`) and `paper/REFERENCE_CHECK.md`; kept as-is (conference version + arXiv DOI), now with the venue stated explicitly.
* **`malhotra2016lstm` venue** — arXiv preprint (v1 2016-07-01, v2 2016-07-11) accepted at the ICML 2016 Anomaly Detection Workshop (not in the main ICML 2016 proceedings, PMLR v48). The entry uses the arXiv DOI plus the workshop as `booktitle`.
* **`ghosh2007selfhealing` author name** — Crossref deposits the third author as `Raghav Rao, H.`; OpenAlex as "Hejamadi Raghav Rao". The bib uses the published form `Rao, H. Raghav` (rendered "Rao, H.R."), which is the standard citation form for H. Raghav Rao; treated as equivalent, unchanged.
* **Benign publisher-index differences (not errors, unchanged)** — Crossref stores `page1954continuous` in upper case ("CONTINUOUS INSPECTION SCHEMES") and `kephart2003vision` initials only ("J.O." / "D.M."), and splits two titles into title + subtitle (`salehie2009self`, `chandola2009anomaly`, `du2017deeplog`) and `ahmad2017unsupervised` ends the author list with `Agha, Zuha`. The bib uses the published Title Case, full given names and the complete title/subtitle in every case.
* **Build engine** — this environment has no `pdflatex`/`bibtex` (the repo `Makefile` `paper` target uses them), so the PDF was rebuilt with `/workspace/.tools/tectonic` (Tectonic 0.15.0, XeTeX engine + BibTeX 0.99d + `sn-mathphys-num.bst`). Page count is unchanged (25), the bibliography numbering is unchanged (same 21 references in the same order), and the text differs only by line-break positions (XeTeX vs pdfLaTeX metrics) plus the intended reference fixes. `paper/tools/check_layout.py` reports PASS (0 overfull, 0 undefined, worst margin overflow 0.0 pt).
* **Pre-existing structural issue, not touched (out of scope)** — `main.tex` wraps each section in `\section{...}\label{...}` *and* the section files (`050_design.tex`, `060_evaluation.tex`, `070_discussion.tex`, `080_conclusion.tex`) repeat the same `\section` and `\label`, so the PDF prints those four headings twice and the log warns "Label `sec:design' multiply defined" etc. This exists in the pre-audit `main.pdf` as well; it is a prose/structure matter, not a reference matter, so it was left unchanged for the author to fix.
* **Pre-audit state** — the previous `paper/REFERENCE_CHECK.md` reported 21/21 match with 0 corrections, but its author check was first-author-family-only; that is how `Agha, Zurkhif` and `Zhang, Qiao` passed. The tool now catches both (unit-checked on the old strings).
