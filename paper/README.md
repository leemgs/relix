# Manuscript

`main.tex` builds the submission for *Journal of Network and Systems Management*
(Springer). The journal choice, the zero-cost evidence and the format-compliance
table are in [`JOURNAL_FIT.md`](JOURNAL_FIT.md); the reference audit is in
[`REFERENCE_CHECK.md`](REFERENCE_CHECK.md).

## Build

```bash
make paper                  # from the repository root
# or, by hand:
cd paper
pdflatex -interaction=nonstopmode main.tex && bibtex main \
  && pdflatex -interaction=nonstopmode main.tex \
  && pdflatex -interaction=nonstopmode main.tex
```

Requirements: `pdflatex` + `bibtex` (TinyTeX is enough). The Springer Nature
class (`sn-jnl.cls`) and the numeric bibliography style
(`sn-mathphys-num.bst`) are vendored here, so no extra TeX package is needed.
`graphicx`, `amsmath`, `booktabs`, `algorithm`, `algpseudocode` and `tabularx`
must be present (all are in a standard TeX Live).

## Verify

```bash
python tools/check_layout.py        # 0 overfull boxes, 0 margin violations (PyMuPDF)
python tools/verify_refs.py         # every reference against Crossref / DataCite
python tools/verify_refs.py --fix   # rewrite the .bib from publisher metadata
```

`check_layout.py` exits non-zero if any page has a block outside the text area or
if the log contains an `Overfull \hbox`, so it can gate a commit.

## Files

| File | Content |
|---|---|
| `main.tex` | preamble, document skeleton, declarations |
| `001_title.tex` | title |
| `005_author.tex` | author, affiliation, corresponding e-mail |
| `010_abstract.tex` | abstract (248 words) and keywords (6) |
| `020_introduction.tex` | motivation, contributions, journal fit |
| `030_related.tex` | related work and positioning |
| `040_model.tex` | system model, three questions, assumptions |
| `050_design.tex` | pipeline, health model, localiser + algorithm, predictor, artifact |
| `060_evaluation.tex` | protocol, detection, error analysis, localisation, sensitivity, ablations, overhead, threats |
| `070_discussion.tex` | interpretation, negative results, limitations, implications |
| `080_conclusion.tex` | conclusion |
| `reference-data.bib` | 21 references, all Crossref/DataCite-verified |
| `tools/check_layout.py` | PDF margin and overfull verification |
| `tools/verify_refs.py` | Crossref reference audit and .bib rewrite |

## Provenance of the numbers

No number in the manuscript is typed by hand. Each table cites the result file it
is read from (`results/*.json`, `results/*.csv`), and those files are produced by
`scripts/experiments/*.py` under the protocol in `docs/REPRODUCE.md`. The
figures are drawn from the same files by `scripts/experiments/make_figures.py`.
