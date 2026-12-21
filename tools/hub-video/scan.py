#!/usr/bin/env python3
"""Scan the team Claude folders for teaching material that is not on the hub yet.

  python scan.py                      scan the allow-listed teaching folders
  python scan.py --team Avner         one team only
  python scan.py --all --team Avner   whole team folder (more noise, still skips sensitive names)
  python scan.py --mark "Avner/AI Training/x.pptx" --status skipped --reason "duplicate"
  python scan.py --mark "Avner/AI Training/x.pptx" --status on-hub --video my-video-id

Reads only. It never opens client folders unless you pass --all, and it skips
files whose names look sensitive (see skip_name_pattern in config.json).
"""
import argparse, csv, json, os, re, sys, time, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))["scan"]
LEDGER = HERE / "ledger.json"
OUT = HERE / ".local"
STOP = set("the a an and of to for in on with how is are your you our from this that part lesson video training".split())

def tokens(s):
    return {t for t in re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", s).lower()) if len(t) > 2 and t not in STOP}

def hub_items():
    s = (REPO / "index.html").read_text(encoding="utf-8")
    items = []
    for m in re.finditer(r'title:"((?:[^"\\]|\\.)*)"[^{}]*?file:"([^"]*)"', s):
        items.append((m.group(1), m.group(2)))
    return items

def load_ledger():
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}

def walk(base, max_depth, skip_dirs, skip_contains):
    stack = [(base, 0)]
    while stack:
        d, depth = stack.pop()
        try:
            with os.scandir(d) as it:
                entries = list(it)
        except OSError as e:
            print(f"  (cannot read {d}: {e.strerror})", file=sys.stderr)
            continue
        for e in entries:
            try:
                if e.is_dir(follow_symlinks=False):
                    n = e.name
                    if n.startswith('.') or n in skip_dirs or any(x in n for x in skip_contains):
                        continue
                    if depth < max_depth:
                        stack.append((e.path, depth + 1))
                elif e.is_file(follow_symlinks=False):
                    yield e
            except OSError:
                continue

def preview(path, ext, size):
    """Return (kind, short text). Never reads big files."""
    try:
        if ext == ".md":
            txt = Path(path).read_text(encoding="utf-8", errors="ignore")
            lines = [l.strip("# ").strip() for l in txt.splitlines() if l.strip()]
            return "text", f"{len(txt.split())} words. {' / '.join(lines[:2])[:140]}"
        if ext in (".pptx", ".docx"):
            if size > 30e6:
                return "big", "file is large, open it in the Drive viewer"
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                parts = [n for n in names if (n.startswith("ppt/slides/slide") if ext == ".pptx" else n == "word/document.xml") and n.endswith(".xml")]
                text = " ".join(re.findall(r"<[aw]:t[^>]*>([^<]*)</[aw]:t>", " ".join(z.read(n).decode("utf8", "ignore") for n in parts)))
                if ext == ".pptx":
                    if len(text.split()) < 25:
                        return "image-deck", f"{len(parts)} slides, almost no text. Slides are pictures: read them in the Drive viewer"
                    return "text", f"{len(parts)} slides, {len(text.split())} words of text"
                return "text", f"{len(text.split())} words"
        if ext == ".pdf":
            return "pdf", "read the pages (Drive read_file_content, or open it)"
        if ext == ".gdoc":
            return "gdoc", "Google Doc: read it with the Drive connector"
        if ext in (".mp4", ".mov", ".m4a"):
            return "media", "needs a transcript: try Drive read_file_content, or listen and take notes"
    except Exception as ex:
        return "error", f"could not preview ({type(ex).__name__})"
    return "other", ""

def scan(teams, whole):
    root = Path(CFG["root"])
    if not root.exists():
        raise SystemExit(f"Scan root not found: {root}\nOpen Google Drive for desktop, or change scan.root in config.json")
    ledger = load_ledger()
    hub = [(t, f, tokens(t) | tokens(Path(f).stem)) for t, f in hub_items()]
    skip_re = re.compile(CFG["skip_name_pattern"], re.I)
    rows = []
    for team in teams:
        tdir = root / team
        if not tdir.exists():
            print(f"(no folder for {team})", file=sys.stderr)
            continue
        bases = []
        if whole:
            bases.append((tdir, CFG["max_depth"]))
        else:
            for sub in CFG["teaching_folders"].get(team, []):
                if (tdir / sub).exists():
                    bases.append((tdir / sub, CFG["max_depth"]))
        seen = set()
        for base, depth in bases:
            for e in walk(base, depth, set(CFG["skip_dirs"]), CFG["skip_dir_contains"]):
                seen.add(e.path)
                rows.append(e)
        if CFG.get("include_setup_docs"):
            for e in walk(tdir, 0, set(), []):
                if CFG["setup_doc_pattern"].lower() in e.name.lower() and e.path not in seen:
                    rows.append(e)
    out = []
    for e in rows:
        p = Path(e.path)
        ext = p.suffix.lower()
        if ext not in CFG["teaching_ext"]:
            continue
        rel = p.relative_to(root).as_posix()
        if skip_re.search(rel):
            out.append(dict(rel=rel, status="SKIPPED", note="sensitive-looking name", kind="", size=0, mtime=0))
            continue
        st = e.stat()
        led = ledger.get(rel)
        if led:
            status = "ON HUB" if led["status"] == "on-hub" else "SKIPPED"
            note = led.get("video") or led.get("reason", "")
            out.append(dict(rel=rel, status=status, note=note, kind="", size=st.st_size, mtime=st.st_mtime))
            continue
        tk = tokens(p.stem)
        best = (0, None)
        for t, f, ht in hub:
            if tk and ht:
                j = len(tk & ht) / len(tk | ht)
                if j > best[0]:
                    best = (j, t)
        kind, note = preview(e.path, ext, st.st_size)
        if best[0] >= 0.5:
            out.append(dict(rel=rel, status="MAYBE ON HUB", note=f"looks like: {best[1]}", kind=kind, size=st.st_size, mtime=st.st_mtime))
        else:
            out.append(dict(rel=rel, status="NEW", note=note, kind=kind, size=st.st_size, mtime=st.st_mtime))
    order = {"NEW": 0, "MAYBE ON HUB": 1, "ON HUB": 2, "SKIPPED": 3}
    out.sort(key=lambda r: (order[r["status"]], r["rel"].lower()))
    return out

def report(rows):
    OUT.mkdir(exist_ok=True)
    day = time.strftime("%Y-%m-%d")
    lines = [f"# Hub video candidates ({day})", "", "| Status | File | Type | Size | Changed | Notes |", "|---|---|---|---|---|---|"]
    for r in rows:
        ch = time.strftime("%Y-%m-%d", time.localtime(r["mtime"])) if r["mtime"] else ""
        lines.append(f"| {r['status']} | {r['rel']} | {r['kind']} | {r['size'] / 1e6:.1f} MB | {ch} | {r['note']} |")
    (OUT / "candidates.md").write_text("\n".join(lines), encoding="utf-8")
    with open(OUT / "candidates.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["status", "file", "type", "size_mb", "note"])
        for r in rows:
            w.writerow([r["status"], r["rel"], r["kind"], round(r["size"] / 1e6, 1), r["note"]])
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("\n".join(lines))
    print("\nTotals:", ", ".join(f"{k} {v}" for k, v in counts.items()) or "nothing found")
    print(f"Saved: {OUT / 'candidates.md'}")

def mark(rel, status, reason, video):
    led = load_ledger()
    led[rel] = {"status": status}
    if reason:
        led[rel]["reason"] = reason
    if video:
        led[rel]["video"] = video
    LEDGER.write_text(json.dumps(led, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"ledger: {rel} -> {status}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", action="append", help="team folder name, can repeat (default: all allow-listed teams)")
    ap.add_argument("--all", action="store_true", help="scan the whole team folder, not only the teaching folders")
    ap.add_argument("--mark")
    ap.add_argument("--status", choices=["on-hub", "skipped"])
    ap.add_argument("--reason", default="")
    ap.add_argument("--video", default="")
    a = ap.parse_args()
    if a.mark:
        if not a.status:
            raise SystemExit("--mark needs --status on-hub or skipped")
        mark(a.mark, a.status, a.reason, a.video)
    else:
        report(scan(a.team or list(CFG["teaching_folders"].keys()), a.all))
