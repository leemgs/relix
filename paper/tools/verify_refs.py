"""Verify every reference in paper/reference-data.bib against Crossref.

For each BibTeX entry the script
  1. resolves the DOI directly (``api.crossref.org/works/{doi}``) or, when the
     DOI is absent or unknown to Crossref (arXiv DOIs live at DataCite),
     searches Crossref by title + first author,
  2. compares title, authors, venue, year, volume, issue and pages with the
     entry,
  3. with ``--fix``, rewrites the entry from the publisher metadata and writes a
     fresh ``reference-data.bib``,
  4. writes ``REFERENCE_CHECK.md`` listing every entry, its DOI, the verdict and
     any field that had to be corrected.

Exit status is non-zero when an entry cannot be matched at all, so that a
missing reference cannot pass unnoticed.

    python paper/tools/verify_refs.py --fix
"""

import argparse
import difflib
import html
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

BIB = Path(__file__).resolve().parents[1] / "reference-data.bib"
REPORT = Path(__file__).resolve().parents[1] / "REFERENCE_CHECK.md"
UA = "ReLiX-reference-check/1.0 (mailto:leemgs@gmail.com)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def latex_safe(text):
    """Undo XML/HTML escaping and escape LaTeX-special characters.

    Crossref returns container titles such as ``Knowledge Discovery &amp; Data
    Mining``; writing that into a .bib file makes BibTeX emit a stray alignment
    character, so entities are decoded and ampersands escaped here.
    """
    text = html.unescape(text or "")
    text = text.replace("\\&", "&")          # normalise already-escaped input
    return text.replace("&", r"\&")


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def norm_name(text):
    """Lower-case ASCII name text with LaTeX accents and braces removed."""
    text = re.sub(r'\\["\'`^~=.]\{?([A-Za-z])\}?', r"\1", text or "")
    text = text.replace("\\&", "&")
    text = "".join(c for c in text if c not in "{}\\")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z]+", " ", text.lower()).strip()


def tokens_match(a, b):
    """Two name tokens agree when equal, or one is the initial of the other."""
    if a == b:
        return True
    if len(a) == 1 and b.startswith(a):
        return True
    if len(b) == 1 and a.startswith(b):
        return True
    return False


def person_match(bib_author, meta_author):
    """Compare one author given as ``Family, Given`` with ``(family, given)``.

    Either side may abbreviate given names to initials (Crossref often does),
    and Crossref occasionally folds a given name into the family name
    (``Raghav Rao, H.`` for ``Rao, H. Raghav``), so the comparison runs over
    the combined token set of family and given names: every token on either
    side must have a matching token (equal or initial) on the other side.
    """
    family, meta_given = meta_author
    b_tokens = norm_name(bib_author).split()
    m_tokens = norm_name(f"{family} {meta_given}").split()
    if not b_tokens or not m_tokens:
        return False
    if not all(any(tokens_match(t, u) for u in m_tokens) for t in b_tokens):
        return False
    if not all(any(tokens_match(u, t) for t in b_tokens) for u in m_tokens):
        return False
    return True


def split_bib_authors(field):
    return [a.strip() for a in (field or "").split(" and ") if a.strip()]


def brace_balanced(text):
    """True when ``text`` has no unbalanced braces (for stripping title braces)."""
    depth = 0
    for ch in text:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def sim(a, b):
    return difflib.SequenceMatcher(None, norm(a), norm(b)).ratio()


def parse_bib(text):
    entries = []
    for m in re.finditer(r"@(\w+)\{([^,]+),(.*?)\n\}", text, flags=re.S):
        kind, key, body = m.group(1), m.group(2).strip(), m.group(3)
        fields = {}
        for fm in re.finditer(r"(\w+)\s*=\s*\{(.*?)\}\s*,?\s*\n", body + "\n", flags=re.S):
            fields[fm.group(1).lower()] = re.sub(r"\s+", " ", fm.group(2)).strip()
        entries.append({"kind": kind, "key": key, "fields": fields,
                        "span": (m.start(), m.end())})
    return entries


def crossref_by_doi(doi):
    try:
        return fetch("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
    except Exception:
        return None


def crossref_search(title, author=None):
    """Find a work by title (and optional first author).

    Two query modes are tried because the bibliographic endpoint occasionally
    returns nothing for titles that the title endpoint resolves immediately.
    """
    queries = [title if not author else f"{title} {author}"]
    for q, param in [(q, "query.bibliographic") for q in queries] + [(title, "query.title")]:
        url = ("https://api.crossref.org/works?rows=5&select=DOI,title,subtitle,author,"
               "container-title,issued,volume,issue,page,type&" + param + "=" + urllib.parse.quote(q))
        for attempt in range(3):
            try:
                items = fetch(url)["message"]["items"]
                break
            except Exception:
                items = []
                time.sleep(1.5 * (attempt + 1))
        best, best_score = None, 0.0
        for it in items:
            t = (it.get("title") or [""])[0]
            sub = (it.get("subtitle") or [""])[0] if it.get("subtitle") else ""
            full = f"{t}: {sub}" if sub and sub.lower() not in t.lower() else t
            score = sim(title, full)
            if score > best_score:
                best, best_score = it, score
        if best is not None and best_score >= 0.82:
            return best
    return None


def datacite_by_doi(doi):
    try:
        msg = fetch("https://api.datacite.org/dois/" + urllib.parse.quote(doi))["data"]["attributes"]
    except Exception:
        return None
    return {
        "DOI": doi,
        "title": msg.get("titles", [{}])[0].get("title", ""),
        "author": [{"given": c.get("givenName", c.get("given", "")),
                    "family": c.get("familyName", c.get("family", "")),
                    "name": c.get("name", "")}
                   for c in msg.get("creators", [])],
        "container-title": [(msg.get("container") or {}).get("title", "")],
        "issued": {"date-parts": [[int(str(msg.get("publicationYear", 0))[:4])]]},
        "type": msg.get("types", {}).get("resourceTypeGeneral", ""),
        "publisher": msg.get("publisher", ""),
    }


# Works whose cited version differs from the record behind the DOI.  Each entry
# is stated explicitly so that the difference is auditable instead of silent.
OVERRIDES = {
    # ICLR 2015 has no DOI of its own; the DOI below is the arXiv deposit (2014).
    "kingma2015adam": {"year": "2015",
                       "note": "conference version (ICLR 2015); DOI resolves to the arXiv deposit of 2014"},
}


def crossref_meta(item):
    """Normalise a Crossref/DataCite record into the fields the report needs."""
    authors = []
    for a in item.get("author", []) or []:
        family = a.get("family", "")
        given = a.get("given", "")
        if not family and a.get("name"):
            name = a["name"]
            family, _, given = name.partition(", ")
            if not given:
                family, _, given = name.rpartition(" ")
        authors.append((family, given))
    parts = (item.get("issued", {}).get("date-parts") or [[None]])[0]
    title = item.get("title", "")
    if isinstance(title, list):
        title = title[0] if title else ""
    subtitle = item.get("subtitle", "")
    if isinstance(subtitle, list):
        subtitle = subtitle[0] if subtitle else ""
    if subtitle and subtitle.lower() not in title.lower():
        title = f"{title}: {subtitle}"
    return {
        "doi": item.get("DOI", ""),
        "title": title,
        "authors": authors,
        "venue": (item.get("container-title") or [""])[0] if item.get("container-title") else "",
        "year": str(parts[0]) if parts and parts[0] else "",
        "volume": item.get("volume", "") or "",
        "issue": item.get("issue", "") or "",
        "pages": item.get("page", "") or "",
        "type": item.get("type", ""),
    }


def bib_from_meta(key, meta, kind_hint, existing=None):
    """Rebuild an entry from publisher metadata.

    Titles and author strings already present in the entry are kept when they
    agree with the publisher record (case-insensitive, >= 0.95 similarity):
    Crossref stores some legacy records in upper case or with initials only,
    and there is no reason to degrade a readable citation to match that.  All
    factual fields (year, volume, issue, pages, DOI, venue) come from the
    publisher record.
    """
    existing = existing or {}
    kind = "article" if meta["type"] in ("journal-article", "article") else kind_hint
    authors = " and ".join(
        f"{family}, {given}" if given else family for family, given in meta["authors"])
    bib_authors = split_bib_authors(existing.get("author", ""))
    old = existing.get("author", "")
    if old and authors:
        if len(bib_authors) == len(meta["authors"]) and all(
                person_match(b, m) for b, m in zip(bib_authors, meta["authors"])):
            authors = old
    old_title = existing.get("title", "").strip()
    while old_title.startswith("{") and old_title.endswith("}") and brace_balanced(old_title[1:-1]):
        old_title = old_title[1:-1].strip()
    title = latex_safe(meta["title"])
    if old_title and sim(old_title, meta["title"]) >= 0.95:
        title = old_title
    lines = [f"@{kind}{{{key},"]
    if authors:
        lines.append(f"  author    = {{{authors}}},")
    lines.append(f"  title     = {{{{{title}}}}},")
    # arXiv / DataCite deposits carry no container title; keep the venue that
    # is already in the entry (e.g. the workshop or conference the preprint
    # was accepted at) instead of overwriting it with an empty booktitle.
    venue = latex_safe(meta["venue"])
    if not venue:
        venue = existing.get("journal" if kind == "article" else "booktitle", "")
    if kind == "article":
        lines.append(f"  journal   = {{{venue}}},")
    else:
        lines.append(f"  booktitle = {{{venue}}},")
    for label, field in (("volume", "volume"), ("number", "issue"), ("pages", "pages")):
        if meta[field]:
            pages = meta[field].replace("–", "-")
            lines.append(f"  {label:9s} = {{{pages}}},")
    lines.append(f"  year      = {{{meta['year']}}},")
    lines.append(f"  doi       = {{{meta['doi']}}}")
    lines.append("}")
    return "\n".join(lines)


def compare(entry, meta):
    f = entry["fields"]
    diffs = []
    if "title" in f and sim(f["title"], meta["title"]) < 0.95:
        diffs.append(("title", f["title"], meta["title"]))
    bib_authors = split_bib_authors(f.get("author", ""))
    if meta["authors"]:
        if len(bib_authors) != len(meta["authors"]):
            diffs.append(("author count", str(len(bib_authors)), str(len(meta["authors"]))))
        for i, (b, m) in enumerate(zip(bib_authors, meta["authors"])):
            if not person_match(b, m):
                diffs.append((f"author[{i + 1}]", b, f"{m[0]}, {m[1]}" if m[1] else m[0]))
    venue_field = "journal" if entry["kind"] == "article" else "booktitle"
    if f.get(venue_field) and meta["venue"] and sim(f[venue_field], meta["venue"]) < 0.85:
        diffs.append(("venue", f[venue_field], meta["venue"]))
    if f.get("year") and meta["year"] and f["year"] != meta["year"]:
        diffs.append(("year", f["year"], meta["year"]))
    for bib_field, meta_field in (("volume", "volume"), ("number", "issue"), ("pages", "pages")):
        b, m = f.get(bib_field, ""), meta[meta_field]
        if b and m and norm(b) != norm(m):
            diffs.append((bib_field, b, m))
    return diffs


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fix", action="store_true", help="rewrite the .bib from publisher metadata")
    args = ap.parse_args()

    text = BIB.read_text()
    entries = parse_bib(text)
    print(f"{len(entries)} entries")

    rows, failures, fixes = [], [], {}
    for entry in entries:
        f = entry["fields"]
        meta, source = None, ""
        if f.get("doi"):
            item = crossref_by_doi(f["doi"])
            if item:
                meta, source = crossref_meta(item), "Crossref (DOI)"
            else:
                item = datacite_by_doi(f["doi"])
                if item:
                    meta, source = crossref_meta(item), "DataCite (DOI)"
        if meta is None:
            item = crossref_search(f.get("title", ""),
                                   f.get("author", "").split(",")[0] if f.get("author") else None)
            if item:
                meta, source = crossref_meta(item), "Crossref (title search)"
        if meta is None:
            failures.append(entry["key"])
            rows.append((entry["key"], f.get("doi", "-"), "**NOT FOUND**", "-"))
            print("MISSING", entry["key"])
            continue
        over = OVERRIDES.get(entry["key"], {})
        for field, value in over.items():
            if field != "note":
                meta[field] = value
        diffs = compare(entry, meta)
        if args.fix:
            fixes[entry["key"]] = bib_from_meta(entry["key"], meta, entry["kind"], f)
        verdict = "match" if not diffs else "corrected: " + "; ".join(d[0] for d in diffs)
        if over.get("note"):
            verdict += f" ({over['note']})"
        rows.append((entry["key"], meta["doi"], verdict,
                     f"{meta['authors'][0][0] if meta['authors'] else ''} ({meta['year']}) {meta['venue']}"))
        if diffs:
            print("FIX", entry["key"], diffs)
        time.sleep(0.2)

    if args.fix and fixes:
        out, last = [], 0
        for entry in entries:
            if entry["key"] in fixes:
                out.append(text[last:entry["span"][0]])
                out.append(fixes[entry["key"]])
                last = entry["span"][1]
        out.append(text[last:])
        BIB.write_text("".join(out))
        print(f"rewrote {len(fixes)} entries in {BIB}")

    lines = ["# Reference verification report", "",
             f"- entries in `reference-data.bib`: **{len(entries)}**",
             f"- compared fields: title, every author (given and family name, in order), "
             f"venue, year, volume, issue, pages, DOI",
             f"- checked against: Crossref REST API (DOI lookup, then title search); "
             f"DataCite for arXiv DOIs",
             f"- not found: **{len(failures)}**",
             f"- entries with corrected fields: **{sum(1 for r in rows if r[2].startswith('corrected'))}**",
             "", "| # | key | DOI | verdict | publisher record |", "|---|-----|-----|---------|------------------|"]
    for i, (key, doi, verdict, rec) in enumerate(rows, 1):
        lines.append(f"| {i} | `{key}` | {doi} | {verdict} | {rec} |")
    if failures:
        lines += ["", "## Not matched", ""] + [f"- `{k}`" for k in failures]
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"report -> {REPORT}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
