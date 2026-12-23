#!/usr/bin/env python3
"""Scan the team Claude folders for teaching material that is not on the hub yet.

  python scan.py                      scan the allow-listed teaching folders
  python scan.py --team Avner         one team only
  python scan.py --all --team Avner   whole team folder (more noise, still skips sensitive names)
  python scan.py --mark "Avner/AI Training/x.pptx" --status skipped --reason "duplicate"
  python scan.py --mark "Avner/AI Training/x.pptx" --status on-hub --video my-video-id
  python scan.py --github             GitHub repos only (from config.json "github")
  python scan.py --no-github          Drive folders only
  python scan.py --github --repo owner/repo   one repo
  python scan.py --mark "github:owner/repo/README.md" --status on-hub --video my-video-id
  python scan.py --baseline        save today's version of every on-hub file that has none yet

When a file is marked on-hub, its version is saved (GitHub: file sha, Drive: changed date and size).
If the file changes later, the scan lists it as NEEDS UPDATE: the video may teach the old way.
Mark it on-hub again after the video is fixed, or if the change does not matter.

GitHub scanning uses the gh command (must be logged in). It only reads repos
that have owner_ok true in config.json, only looks at workflow docs (README,
SKILL.md, agents, commands, docs), and marks a file SKIPPED if it looks like it
holds a key, token or password.

Reads only. It never opens client folders unless you pass --all, and it skips
files whose names look sensitive (see skip_name_pattern in config.json).
"""
import argparse, csv, fnmatch, json, os, re, subprocess, sys, time, urllib.parse, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
_ALL = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
_LOCAL = HERE / "config.local.json"   # private: repo list and ideas page, never pushed
if _LOCAL.exists():
    _loc = json.loads(_LOCAL.read_text(encoding="utf-8"))
    for _k, _v in _loc.items():
        if _k.startswith("_"):
            continue
        if isinstance(_v, dict) and isinstance(_ALL.get(_k), dict):
            _ALL[_k] = {**_ALL[_k], **_v}
        else:
            _ALL[_k] = _v
CFG = _ALL["scan"]
GH = _ALL.get("github", {})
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

LEDGER_LOCAL = HERE / "ledger.local.json"  # GitHub entries: repo names stay off the public repo

def _read(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

def load_ledger():
    return {**_read(LEDGER), **_read(LEDGER_LOCAL)}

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
        print(f"(Drive scan skipped: {root} not found. Open Google Drive for desktop, or change scan.root in config.json)", file=sys.stderr)
        return []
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
            if status == "ON HUB" and drive_changed(led, st):
                status = "NEEDS UPDATE"
                note = f"changed {time.strftime('%Y-%m-%d', time.localtime(st.st_mtime))}. Video {led.get('video', '?')} was checked against it on {led.get('marked', '?')}"
            elif status == "ON HUB" and "mtime" not in led:
                note += " (no saved version yet, run --baseline)"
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
    return out

def drive_changed(led, st):
    """True if a Drive file changed after it was marked on-hub."""
    if "mtime" not in led:
        return False
    return int(st.st_mtime) > led["mtime"] + 2 or st.st_size != led.get("size", st.st_size)

def sort_rows(rows):
    order = {"NEEDS UPDATE": 0, "NEW": 1, "MAYBE ON HUB": 2, "ASK OWNER": 3, "ON HUB": 4, "SKIPPED": 5}
    rows.sort(key=lambda r: (order[r["status"]], r["rel"].lower()))
    return rows

# ---------- GitHub ----------
def gh(args, raw=False):
    cmd = ["gh", "api"] + (["-H", "Accept: application/vnd.github.raw"] if raw else []) + args
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:200])
    return r.stdout if raw else json.loads(r.stdout)

def gh_doc_match(path):
    parts = path.split("/")
    skip = {d.lower() for d in GH.get("skip_dir_names", [])}
    if any(p.lower() in skip for p in parts[:-1]):
        return False
    for pat in GH.get("doc_patterns", []):
        if pat.startswith("**/"):
            if fnmatch.fnmatch(parts[-1], pat[3:]):
                return True
        elif fnmatch.fnmatch(path, pat) and path.count("/") == pat.count("/"):
            return True
    return False

def gh_preview(path, text):
    if path.lower().endswith(".html"):
        text = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", text)
        title = re.search(r"(?is)<title>(.*?)</title>", text)
        words = re.sub(r"<[^>]+>", " ", text).split()
        return "html", f"{len(words)} words. {title.group(1).strip()[:120] if title else ''}"
    body = re.sub(r"(?s)^---\n.*?\n---\n", "", text)
    desc = re.search(r"(?m)^description:\s*(.+)$", text)
    lines = [l.strip("# ").strip() for l in body.splitlines() if l.strip()]
    first = desc.group(1).strip('"') if desc else " / ".join(lines[:2])
    return "text", f"{len(text.split())} words. {first[:140]}"

def gh_last_change(full, path):
    """Date and first line of the last commit that touched a file."""
    try:
        c = gh([f"repos/{full}/commits?path={urllib.parse.quote(path)}&per_page=1"])[0]["commit"]
        return c["committer"]["date"][:10], c["message"].splitlines()[0][:60]
    except (RuntimeError, IndexError, KeyError):
        return "?", "could not read the change"

def version_of(rel):
    """The file's current version: GitHub sha, or Drive changed time and size. None if it cannot be read."""
    if rel.startswith("github:"):
        owner, repo, path = rel[len("github:"):].split("/", 2)
        try:
            return {"sha": gh([f"repos/{owner}/{repo}/contents/{urllib.parse.quote(path)}"])["sha"]}
        except (RuntimeError, KeyError, TypeError):
            return None
    f = Path(CFG["root"]) / rel
    if not f.exists():
        return None
    st = f.stat()
    return {"mtime": int(st.st_mtime), "size": st.st_size}

def scan_github(only_repos, hub):
    ledger = load_ledger()
    skip_re = re.compile(GH.get("skip_name_pattern", "$^"), re.I)
    secret_res = [re.compile(x) for x in GH.get("secret_patterns", [])]
    repos = dict(GH.get("repos", {}))
    for org in GH.get("orgs", []):
        try:
            for r in gh([f"orgs/{org}/repos?per_page=100"]):
                repos.setdefault(r["full_name"], {"team": CFG.get("default_hub_team", "ai"), "owner_ok": False})
        except RuntimeError as ex:
            print(f"(cannot list org {org}: {ex})", file=sys.stderr)
    out = []
    for full, info in repos.items():
        if only_repos and full not in only_repos:
            continue
        if not info.get("owner_ok"):
            out.append(dict(rel=f"github:{full}", status="ASK OWNER", note="set owner_ok true in config.json once the owner says yes", kind="repo", size=0, mtime=0))
            continue
        try:
            meta = gh([f"repos/{full}"])
            branch = meta["default_branch"]
            tree = gh([f"repos/{full}/git/trees/{branch}?recursive=1"])["tree"]
        except RuntimeError as ex:
            out.append(dict(rel=f"github:{full}", status="SKIPPED", note=f"cannot read repo: {ex}", kind="repo", size=0, mtime=0))
            continue
        vis = "private repo" if meta.get("private") else "public repo"
        pushed = time.mktime(time.strptime(meta["pushed_at"], "%Y-%m-%dT%H:%M:%SZ"))
        for item in tree:
            if item["type"] != "blob" or not gh_doc_match(item["path"]):
                continue
            path, size = item["path"], item.get("size", 0)
            rel = f"github:{full}/{path}"
            base = dict(rel=rel, kind="", size=size, mtime=pushed)
            if skip_re.search(path):
                out.append({**base, "status": "SKIPPED", "note": "sensitive-looking name"}); continue
            led = ledger.get(rel)
            if led:
                st = "ON HUB" if led["status"] == "on-hub" else "SKIPPED"
                note = led.get("video") or led.get("reason", "")
                if st == "ON HUB" and led.get("sha") and led["sha"] != item["sha"]:
                    st = "NEEDS UPDATE"
                    when, msg = gh_last_change(full, path)
                    note = f"changed {when} ({msg}). Video {led.get('video', '?')} was checked against it on {led.get('marked', '?')}"
                elif st == "ON HUB" and not led.get("sha"):
                    note += " (no saved version yet, run --baseline)"
                out.append({**base, "status": st, "note": note}); continue
            try:
                text = gh([f"repos/{full}/contents/{urllib.parse.quote(path)}?ref={branch}"], raw=True)
            except RuntimeError as ex:
                out.append({**base, "status": "SKIPPED", "note": f"cannot read file: {ex}"}); continue
            hits = [rx.pattern[:20] for rx in secret_res if rx.search(text)]
            if hits:
                out.append({**base, "status": "SKIPPED", "note": "may hold a key or token, check by hand before using"}); continue
            kind, note = gh_preview(path, text)
            note = f"{vis}. {note}"
            tk = tokens(Path(path).stem) | tokens(full.split("/")[1])
            best = (0, None)
            for t, f, ht in hub:
                if tk and ht:
                    j = len(tk & ht) / len(tk | ht)
                    if j > best[0]:
                        best = (j, t)
            if best[0] >= 0.5:
                out.append({**base, "kind": kind, "status": "MAYBE ON HUB", "note": f"looks like: {best[1]}"})
            else:
                out.append({**base, "kind": kind, "status": "NEW", "note": note})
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
    target = LEDGER_LOCAL if rel.startswith("github:") else LEDGER
    led = _read(target)
    old = led.get(rel, {})
    led[rel] = {"status": status}
    reason = reason or (old.get("reason", "") if old.get("status") == status else "")
    video = video or (old.get("video", "") if status == "on-hub" else "")
    if reason:
        led[rel]["reason"] = reason
    if video:
        led[rel]["video"] = video
    if status == "on-hub":
        v = version_of(rel)
        if v:
            led[rel].update(v)
            led[rel]["marked"] = time.strftime("%Y-%m-%d")
        else:
            print(f"(could not read {rel} to save its version; NEEDS UPDATE will not work for it)", file=sys.stderr)
    target.write_text(json.dumps(led, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"ledger: {rel} -> {status}")

def baseline():
    """Save today's version for every on-hub file that has none yet."""
    n = 0
    for target in (LEDGER, LEDGER_LOCAL):
        led = _read(target)
        for rel, e in led.items():
            if rel.startswith("_") or e.get("status") != "on-hub" or "sha" in e or "mtime" in e:
                continue
            v = version_of(rel)
            if v:
                e.update(v)
                e.setdefault("marked", time.strftime("%Y-%m-%d"))
                n += 1
            else:
                print(f"(could not read {rel})", file=sys.stderr)
        if led:
            target.write_text(json.dumps(led, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"baseline: saved the version of {n} file(s)")

if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", action="append", help="team folder name, can repeat (default: all allow-listed teams)")
    ap.add_argument("--all", action="store_true", help="scan the whole team folder, not only the teaching folders")
    ap.add_argument("--mark")
    ap.add_argument("--status", choices=["on-hub", "skipped"])
    ap.add_argument("--reason", default="")
    ap.add_argument("--video", default="")
    ap.add_argument("--github", action="store_true", help="scan GitHub repos only")
    ap.add_argument("--no-github", action="store_true", help="scan Drive folders only")
    ap.add_argument("--repo", action="append", help="one GitHub repo (owner/name), can repeat")
    ap.add_argument("--baseline", action="store_true", help="save today's version of on-hub files that have none yet")
    a = ap.parse_args()
    if a.baseline:
        baseline()
    elif a.mark:
        if not a.status:
            raise SystemExit("--mark needs --status on-hub or skipped")
        mark(a.mark, a.status, a.reason, a.video)
    else:
        rows = []
        if not a.github:
            rows += scan(a.team or list(CFG["teaching_folders"].keys()), a.all)
        if not a.no_github and GH:
            hub = [(t, f, tokens(t) | tokens(Path(f).stem)) for t, f in hub_items()]
            rows += scan_github(a.repo, hub)
        report(sort_rows(rows))
