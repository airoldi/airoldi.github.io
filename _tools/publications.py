#!/usr/bin/env python3
"""Keeps the publication pages of airoldi.github.io in step with Google Scholar and the CV.

Run from the top folder of the repository:

  python3 _tools/publications.py check  profile.txt
  python3 _tools/publications.py update profile.txt "57,315 29,303" "60 47" "114 84" 2021 "December 25, 2026"
  python3 _tools/publications.py files
  python3 _tools/publications.py arxiv
  python3 _tools/publications.py cv EM-Airoldi_CV.docx
  python3 _tools/publications.py research EM-Airoldi_CV.docx

profile.txt has one line for each record on the Google Scholar profile, with five fields:
  citations|year|title|numbers|venue
"numbers" are the ones after "cites=" in the link on the citation count: several are separated by commas, and a record
with 0 citations has none. They may be written in groups, as in 14509_19185. "venue" is the line under the authors.

The CV can be the Word file, or its text (a .txt, or the .json that the Dropbox connector saves).

check     lists what differs between the profile and _data/publications.yml; changes nothing
update    writes the new counts, the totals (All, Since) and the date; prints what changed
files     lists missing files, files that no entry uses, and files above the 5 MB that Google Scholar accepts
arxiv     lists the pre-prints with the arXiv version that the PDF on the site is
cv        lists what differs between the CV, _data/publications.yml and /research/; changes nothing
research  writes _data/research.yml, the list behind /research/, from the CV

Add  --skip titles.txt  to check or update to leave out records by their title on the profile, one title per line.
"""
import difflib, html, json, os, re, subprocess, sys, unicodedata, zipfile
from xml.etree import ElementTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "_data", "publications.yml")
TOTALS = os.path.join(ROOT, "_data", "scholar.yml")
RESEARCH = os.path.join(ROOT, "_data", "research.yml")
SKIP = None
FIELDS = ["title", "authors", "venue", "details", "year", "cites", "scholar", "link", "pdf", "appendix", "code"]
KEEP = ("title", "authors", "venue", "details", "year", "cites", "scholar")
LIMIT = 5_000_000


def norm(t):
    t = unicodedata.normalize("NFKD", html.unescape(t).replace("’", "'").replace("‐", "-"))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", t.lower())


def read_data():
    head, items = [], []
    for line in open(DATA, encoding="utf-8"):
        line = line.rstrip("\n")
        m = re.match(r"^(- |  )(\w+): (.*)$", line)
        if m:
            if m.group(1) == "- ":
                items.append({})
            v = m.group(3)
            items[-1][m.group(2)] = json.loads(v) if v.startswith('"') else int(v)
        elif not items and line.strip():
            head.append(line)
    return head, items


def write_data(head, items):
    out = head + [""]
    for e in items:
        first = True
        for k in FIELDS:
            if k in KEEP or e.get(k):
                v = e.get(k, "")
                v = str(v) if isinstance(v, int) else json.dumps(v, ensure_ascii=False)
                out.append(("- " if first else "  ") + k + ": " + v)
                first = False
        out.append("")
    open(DATA, "w", encoding="utf-8").write("\n".join(out))


def read_profile(path):
    rows = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        p = line.rstrip("\n").split("|")
        if len(p) < 4:
            sys.exit(f"{path}, line {n}: expected citations|year|title|numbers")
        k = next((i for i in range(3, len(p)) if re.fullmatch(r"[\d_,\s]*", p[i])), None)
        if k is None:
            sys.exit(f"{path}, line {n}: the fourth field should hold the numbers after cites=, or nothing")
        rows.append({"cites": int(p[0].replace(",", "") or 0), "year": p[1].strip(), "title": "|".join(p[2:k]).strip(),
                     "ids": [x for x in re.split(r"[,\s]+", p[k].replace("_", "")) if x], "venue": "|".join(p[k + 1:]).strip(), "used": None})
    return rows


def match(items, rows):
    """Pairs entries with records: same title first, then the same Scholar number, then a close title of the same year."""
    pairs = {}
    def take(i, r):
        pairs[i] = r
        r["used"] = i
    for test in (lambda e, r: norm(e["title"]) == norm(r["title"]) and str(e["year"]) == r["year"],
                 lambda e, r: norm(e["title"]) == norm(r["title"]),
                 lambda e, r: e.get("scholar") and e["scholar"] in r["ids"],
                 lambda e, r: str(e["year"]) == r["year"] and difflib.SequenceMatcher(None, norm(e["title"]), norm(r["title"])).ratio() > 0.9):
        for i, e in enumerate(items):
            if i in pairs:
                continue
            for r in rows:
                if r["used"] is None and test(e, r):
                    take(i, r)
                    break
    return pairs


def same(page, profile):
    a, b = norm(page), norm(profile)
    return a == b or (profile.rstrip().endswith(("…", "...")) and len(b) > 40 and a.startswith(b))


def report(items, rows, pairs):
    known = {norm(l) for l in open(SKIP, encoding="utf-8") if l.strip()} if SKIP else set()
    new = [r for r in rows if r["used"] is None and norm(r["title"]) not in known]
    print(f"\nRecords on the profile: {len(rows)}. Entries on the page: {len(items)}. Matched: {len(pairs)}.")
    print(f"\nOn the profile, not on the page ({len(new)}):")
    for r in new:
        near = max(items, key=lambda e: difflib.SequenceMatcher(None, norm(e["title"]), norm(r["title"])).ratio())
        s = difflib.SequenceMatcher(None, norm(near["title"]), norm(r["title"])).ratio()
        print(f"  {r['cites']:>6}  {r['year'] or '----'}  {r['title']}" + (f"\n          close to: {near['title']} ({near['year']})" if s > 0.6 else ""))
    gone = [e for i, e in enumerate(items) if i not in pairs]
    print(f"\nOn the page, not on the profile ({len(gone)}):")
    for e in gone:
        print(f"          {e['year']}  {e['title']}")
    diff = [(e["title"], pairs[i]["title"]) for i, e in enumerate(items) if i in pairs and not same(e["title"], pairs[i]["title"]) and norm(pairs[i]["title"]) not in known]
    print(f"\nTitles that differ ({len(diff)}):")
    for a, b in diff:
        print(f"  page:    {a}\n  profile: {b}")
    dup = []
    for a in range(len(rows)):
        for b in range(a + 1, len(rows)):
            x, y = norm(rows[a]["title"]), norm(rows[b]["title"])
            if x in known and y in known:
                continue
            if x == y or (min(len(x), len(y)) > 25 and difflib.SequenceMatcher(None, x, y).quick_ratio() > 0.92 and difflib.SequenceMatcher(None, x, y).ratio() > 0.92) or set(rows[a]["ids"]) & set(rows[b]["ids"]):
                dup.append((rows[a], rows[b]))
    print(f"\nRecords that look like the same work ({len(dup)}):")
    for a, b in dup:
        print(f"  {a['title']} ({a['year']}, {a['cites']})\n  {b['title']} ({b['year']}, {b['cites']})")


def cmd_check(path):
    _, items = read_data()
    rows = read_profile(path)
    pairs = match(items, rows)
    ch = [(pairs[i]["cites"] - e["cites"], e, pairs[i]) for i, e in enumerate(items) if i in pairs and pairs[i]["cites"] != e["cites"]]
    print(f"Counts that would change: {len(ch)}. Sum over the records: {sum(r['cites'] for r in rows):,}.")
    odd = [(d, e, r) for d, e, r in ch if (d >= 50 and d > 0.25 * e["cites"]) or d <= -20]
    print(f"\nCounts that jumped or fell since the last update ({len(odd)}); a jump can mean that a record has taken in someone else's paper:")
    for d, e, r in odd:
        print(f"  {e['cites']} -> {r['cites']}  {e['title']}")
    out = [(e, pairs[i]) for i, e in enumerate(items) if i in pairs and e["venue"] == "arXiv preprint" and pairs[i]["venue"] and not re.search(r"arxiv|preprint|ssrn|research square", pairs[i]["venue"], re.I)]
    print(f"\nPre-prints on the page that the profile now lists elsewhere ({len(out)}):")
    for e, r in out:
        print(f"  {e['title']}\n          profile: {r['venue']} ({r['year']})")
    report(items, rows, pairs)


def cmd_update(path, citations, h, i10, since, date):
    head, items = read_data()
    rows = read_profile(path)
    pairs = match(items, rows)
    changes = []
    for i, r in pairs.items():
        e = items[i]
        if r["cites"] != e["cites"]:
            changes.append((abs(r["cites"] - e["cites"]), e["cites"], r["cites"], e["title"]))
            e["cites"] = r["cites"]
        if r["ids"] and e.get("scholar") not in r["ids"]:
            e["scholar"] = r["ids"][0]
    write_data(head, items)
    pair = lambda s: json.dumps(s.split())
    top = [l for l in open(TOTALS, encoding="utf-8").read().split("\n") if l.startswith("#")]
    open(TOTALS, "w", encoding="utf-8").write("\n".join(top + [f'updated: "{date}"', f"since: {int(since)}", f"citations: {pair(citations)}", f"h_index: {pair(h)}", f"i10_index: {pair(i10)}", ""]))
    print(f"Counts changed: {len(changes)}. The largest:")
    for _, a, b, t in sorted(changes, reverse=True)[:10]:
        print(f"  {a} -> {b}  {t}")
    total = sum(r["cites"] for r in rows)
    print(f"Sum over the records: {total:,}. Total on the profile: {citations.split()[0]}." + ("" if f"{total:,}" == citations.split()[0] else "  These two should be equal: look for a record that was missed or mistyped."))
    report(items, rows, pairs)


def path_of(v, folder="/files/pubs/"):
    return v if v.startswith("/") else folder + v


def cmd_files():
    _, items = read_data()
    used, missing = set(), []
    for e in items:
        for k in ("pdf", "appendix"):
            v = e.get(k)
            if v and not v.startswith("http"):
                p = path_of(v).lstrip("/")
                used.add(p)
                if not os.path.isfile(os.path.join(ROOT, p)):
                    missing.append(f"{p}  ({e['title']})")
    print("Missing files:", *(missing or ["none"]), sep="\n  ")
    have = [os.path.join(d, f) for d in ("files/pubs", "files/appendices") for f in sorted(os.listdir(os.path.join(ROOT, d)))]
    print("\nFiles that no entry uses:", *([f for f in have if f not in used] or ["none"]), sep="\n  ")
    big = [f"{f}  {os.path.getsize(os.path.join(ROOT, f)) / 1e6:.1f} MB" for f in have if f.startswith("files/pubs") and f in used and os.path.getsize(os.path.join(ROOT, f)) > LIMIT]
    print("\nPapers above 5 MB, which Google Scholar skips:", *(big or ["none"]), sep="\n  ")
    print("\nEntries without a PDF:", *([f"{e['year']}  {e['title']}" for e in items if not e.get("pdf")] or ["none"]), sep="\n  ")


def cmd_arxiv():
    _, items = read_data()
    for e in items:
        m = re.search(r"\b(\d{4}\.\d{4,5})\b", e["details"]) if e["venue"] == "arXiv preprint" else None
        if m:
            v = "no PDF"
            if e.get("pdf"):
                f = os.path.join(ROOT, path_of(e["pdf"]).lstrip("/"))
                t = subprocess.run(["pdftotext", "-l", "1", f, "-"], capture_output=True).stdout.decode("utf-8", "replace") if os.path.exists(f) else ""
                x = re.search(re.escape(m.group(1)) + r"(v\d+)", t)
                v = x.group(1) if x else "version not printed on the PDF"
            print(f"{m.group(1)}  {v}  {e['title']}")


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SECTIONS = [("Pre-prints and working papers", "Pre-prints"), ("EDITED BOOKS AND MONOGRAPHS", "Books and Book-Length Articles"),
            ("Published articles", "Selected Refereed Publications"), ("OTHER SCHOLARLY WRITINGS", "Other Scholarly Writings"),
            ("PATENTS", "Patents"), ("OPEN-SOURCE SOFTWARE", "Open-Source Software")]
INSIDE = ("Discussions", "Technical reports", "Dissertations")
OFF_PAGE = re.compile(r"\s*Expected completion in [^.]*\.")  # sentences of the CV that stay off /research/


def cv_sections(path):
    """The CV's paragraphs by section. In the Word file, tracked changes are taken as accepted."""
    out, now = {}, None
    if not path.lower().endswith(".docx"):
        raw = open(path, encoding="utf-8").read()
        try:
            raw = json.loads(raw)["text"]
        except (ValueError, KeyError, TypeError):
            pass
        paragraphs = raw.split("\n")
    else:
        paragraphs = ElementTree.fromstring(zipfile.ZipFile(path).read("word/document.xml")).find(W + "body").iter(W + "p")
    for p in paragraphs:
        parts = []
        def walk(node):
            for c in node:
                if c.tag == W + "del" or c.tag == W + "moveFrom":
                    continue
                if c.tag == W + "r":
                    pr = c.find(W + "rPr")
                    it = pr is not None and pr.find(W + "i") is not None and pr.find(W + "i").get(W + "val") not in ("0", "false")
                    va = pr.find(W + "vertAlign") if pr is not None else None
                    sup = va is not None and va.get(W + "val") == "superscript"
                    t = "".join((x.text or "") if x.tag == W + "t" else "\t" if x.tag == W + "tab" else " " if x.tag == W + "br" else "" for x in c)
                    if t:
                        parts.append((t, it, sup))
                elif c.tag in (W + "ins", W + "hyperlink", W + "moveTo", W + "smartTag"):
                    walk(c)
        if isinstance(p, str):
            parts = [(p, False, False)]
        else:
            walk(p)
        text = re.sub(r"\s+", " ", "".join(x[0] for x in parts).replace("\xa0", " ")).strip()
        if not text:
            continue
        hit = [s for s, _ in SECTIONS if text.lower().startswith(s.lower()) and len(text) < len(s) + 4]
        if hit:
            now = hit[0]
            out[now] = []
        elif text.startswith("SELECTED PUBLICATIONS") or (text.isupper() and len(text) > 6 and not re.match(r"^\d", text)):
            now = None
        elif now and text not in INSIDE:
            out[now].append((text, parts))
    return out


def italics():
    """What the present _data/research.yml sets in italics: used when the CV comes as plain text."""
    if not os.path.exists(RESEARCH):
        return []
    s = set(re.findall(r"<i>([^<]{4,})</i>", open(RESEARCH, encoding="utf-8").read().replace('\\"', '"')))
    return sorted(s, key=len, reverse=True)


def markup(parts, names=()):
    s = ""
    for t, it, sup in parts:
        t = html.escape(t.replace("\xa0", " "), quote=False)
        t = re.sub(r"\s+", " ", t)
        if sup and t.strip():
            t = f"<sup>{t}</sup>"
        elif it and t.strip():
            a, b = t[:len(t) - len(t.lstrip())], t[len(t.rstrip()):]
            t = f"{a}<i>{t.strip()}</i>{b}"
        s += t
    if len(parts) == 1 and "<i>" not in s:
        s = s.replace("✝", "<sup>✝</sup>")
        done = []
        for n in names:
            for m in re.finditer(r"(?:(?<=[.,?)”] )|(?<= at )|(?<= to )|(?<= for ))" + re.escape(n) + r"(?![\w<])", s):
                if not any(a < m.end() and m.start() < b for a, b in done):
                    done.append((m.start(), m.end()))
        for a, b in sorted(done, reverse=True):
            s = s[:a] + "<i>" + s[a:b] + "</i>" + s[b:]
    s = s.replace("</i><i>", "").replace("</i> <i>", " ").replace("</sup><sup>", "")
    s = re.sub(r"<i>([^<]*?)([.,;)]+)</i>", r"<i>\1</i>\2", re.sub(r"<i>([.,;]\s*)", r"\1<i>", s)).replace("<i></i>", "")
    s = re.sub(r"^\s*(\d+)\.\s*", "", re.sub(r"\s+", " ", s)).strip()
    return re.sub(r"arXiv no\. (\d{4}\.\d{4,5})", r'<a href="https://arxiv.org/abs/\1">arXiv no. \1</a>', s)


def works_for(cv, items):
    """Pairs the CV's lines with entries of publications.yml. A conference version never gets the link of the journal version."""
    found, used = {}, set()
    lines = [(name, k, t) for name, l in cv.items() for k, (t, _) in enumerate(l)]
    def has(e, flat):
        q = re.match(r'^Discussion of "(.+)" by ', e["title"])
        t = norm(q.group(1)) if q else norm(e["title"])
        return len(t) > 12 and t in flat and (not q or "discussion" in flat)
    for strict in (True, False):
        for name, k, text in lines:
            if (name, k) in found or name == "OPEN-SOURCE SOFTWARE":
                continue
            flat, line, best = norm(text), text.replace("–", "-"), None
            for n, e in enumerate(items):
                if n in used or not has(e, flat):
                    continue
                keys = [x.strip(",.") for x in re.findall(r"[A-Za-z]{0,2}\d[\d,.]*\d", re.sub(r"\([^)]*\)", "", e["details"]).replace("–", "-"))]
                keys = [x for x in keys if len(x) > 2 and x != str(e["year"])]
                years = re.findall(r"\b(?:19|20)\d\d\b", text)
                ok = any(x in line for x in keys) if strict else (str(e["year"]) in years or not years or not keys)
                if ok and (best is None or len(e["title"]) > len(items[best]["title"])):
                    best = n
            if best is not None:
                found[(name, k)] = items[best]
                used.add(best)
    return found


def cmd_research(path):
    _, items = read_data()
    cv = cv_sections(path)
    found = works_for(cv, items)
    names = italics()
    out = ["# The list behind /research/, written from the CV by _tools/publications.py. Edit the CV, not this file.",
           "# work: the title of the same work in publications.yml, where the links to its PDF and web appendix are."]
    for name, heading in SECTIONS:
        lines = cv.get(name) or sys.exit(f"The CV has no section “{name}”.")
        out += ["", "- heading: " + json.dumps(heading, ensure_ascii=False), "  items:"]
        linked = 0
        for k, (text, parts) in enumerate(lines):
            out.append("  - text: " + json.dumps(OFF_PAGE.sub("", markup(parts, names)), ensure_ascii=False))
            w = found.get((name, k))
            if w:
                out.append("    work: " + json.dumps(w["title"], ensure_ascii=False))
                linked += 1
        print(f"{heading}: {len(lines)} lines, {linked} matched to publications.yml")
        for k, (text, _) in enumerate(lines):
            if (name, k) not in found and name != "OPEN-SOURCE SOFTWARE":
                print("    no match: " + text[:140])
    open(RESEARCH, "w", encoding="utf-8").write("\n".join(out) + "\n")


def cmd_cv(path):
    _, items = read_data()
    cv = cv_sections(path)
    found = works_for(cv, items)
    left = [e for e in items if e not in found.values()]
    for name, heading in SECTIONS[:5]:
        for k, (text, _) in enumerate(cv.get(name, [])):
            if (name, k) in found:
                e = found[(name, k)]
                if name == "Published articles" and str(e["year"]) not in text and e["venue"] != "arXiv preprint":
                    print(f"YEAR   {text[:150]}\n       page: {e['venue']}, {e['details']}\n")
                continue
            m = re.match(r"^(?:\d+\.\s*)?(.*)$", text).group(1)
            near = max(left, key=lambda e: max((difflib.SequenceMatcher(None, norm(e["title"]), norm(s)).ratio() for s in re.split(r"[.?!]\s", m)), default=0))
            s = max(difflib.SequenceMatcher(None, norm(near["title"]), norm(x)).ratio() for x in re.split(r"[.?!]\s", m))
            if s > 0.7:
                print(f"TITLE  {text[:170]}\n       page: {near['title']} ({near['venue']}, {near['details']})\n")
    text = " ".join(t for l in cv.values() for t, _ in l)
    flat = norm(text)
    new = [e for e in items if norm(e["title"]) not in flat and e["year"] >= max(x["year"] for x in items) - 2]
    print(f"Works of the last three years that the CV does not list ({len(new)}):", *([f"{e['year']}  {e['title']} ({e['venue']})" for e in new] or ["none"]), sep="\n  ")
    if os.path.exists(RESEARCH):
        page = [json.loads(x) for x in re.findall(r"^  - text: (.*)$", open(RESEARCH, encoding="utf-8").read(), re.M)]
        bare = lambda t: norm(re.sub(r"<[^>]+>", "", html.unescape(t)))
        here, there = {bare(t) for t in page}, {}
        for name, _ in SECTIONS:
            for t, _ in cv.get(name, []):
                t = OFF_PAGE.sub("", re.sub(r"^\d+\.\s*", "", t))
                there[bare(t)] = t
        a = [t for k, t in there.items() if k not in here]
        b = [re.sub(r"<[^>]+>", "", t) for t in page if bare(t) not in there]
        print(f"\nLines in the CV that /research/ does not have ({len(a)}):", *(a or ["none"]), sep="\n  ")
        print(f"\nLines on /research/ that the CV does not have ({len(b)}):", *(b or ["none"]), sep="\n  ")


if __name__ == "__main__":
    cmds = {"check": (cmd_check, 1), "update": (cmd_update, 6), "files": (cmd_files, 0), "arxiv": (cmd_arxiv, 0), "cv": (cmd_cv, 1), "research": (cmd_research, 1)}
    if "--skip" in sys.argv[:-1]:
        n = sys.argv.index("--skip")
        SKIP = sys.argv[n + 1]
        del sys.argv[n:n + 2]
    if len(sys.argv) < 2 or sys.argv[1] not in cmds or len(sys.argv) - 2 != cmds[sys.argv[1]][1]:
        sys.exit(__doc__)
    cmds[sys.argv[1]][0](*sys.argv[2:])
