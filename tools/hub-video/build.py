#!/usr/bin/env python3
"""Build one Specialty Vision hub video from a lesson file.

  python build.py lessons/my-lesson.json              build the video + contact sheet
  python build.py lessons/my-lesson.json --add-to-hub also add it to index.html
  python build.py lessons/my-lesson.json --check      only run the quality checks

A lesson is a JSON file (see lessons/example-blocks.json). The video format
matches the Avner AI Training videos: 1920x1080, 30 fps, dark slides, chapter
pills, narration, burned-in captions.
"""
import argparse, asyncio, html, json, math, os, re, shutil, subprocess, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CFG = json.loads((HERE / "config.json").read_text(encoding="utf-8"))
WORK = HERE / ".work"


# ------------------------------------------------------------------ blocks
def esc(t):
    return html.escape(t, quote=False)

def b_term(label, code, **_):
    return f'<div class="term"><div class="tbar"><i></i><i></i><i></i><span>{esc(label)}</span></div><pre>{esc(code)}</pre></div>'

def b_card(title, desc, num=None, tag=None, cls="", **_):
    n = f'<div class="num">{num}</div>' if num else ""
    t = f'<div class="tag">{esc(tag)}</div>' if tag else ""
    return f'<div class="card {cls}">{n}<h3>{esc(title)}</h3><p>{desc}</p>{t}</div>'

def b_cards(items, cols=3, **_):
    return f'<div class="grid c{cols}">' + "".join(b_card(**i) for i in items) + "</div>"

def b_callout(text, kind="info", **_):
    return f'<div class="callout {kind}">{esc(text)}</div>'

def b_table(head, rows, **_):
    th = "".join(f'<th class="{"g" if i == len(head) - 1 and i > 0 else ""}">{esc(h)}</th>' for i, h in enumerate(head))
    tr = ""
    for r in rows:
        tr += "<tr>" + "".join(f'<td class="{"g" if i == len(r) - 1 and i > 0 else ""}">{esc(c)}</td>' for i, c in enumerate(r)) + "</tr>"
    return f'<table class="cmp"><tr>{th}</tr>{tr}</table>'

def b_recap(rows, **_):
    out = ['<div class="recap">']
    for i, (a, code, desc) in enumerate(rows, 1):
        out.append(f'<div class="rrow"><div class="num">{i}</div><div class="rt">{esc(a)}</div><code>{esc(code)}</code><div class="rd">{esc(desc)}</div></div>')
    return "".join(out) + "</div>"

def b_split(left, right, **_):
    return f'<div class="split"><div class="stack">{blocks(left)}</div><div class="stack">{blocks(right)}</div></div>'

def b_html(html_, **_):
    return html_

BLOCKS = dict(term=b_term, card=b_card, cards=b_cards, callout=b_callout, table=b_table, recap=b_recap, split=b_split, html=b_html)

def blocks(body):
    if isinstance(body, str):
        return body
    out = []
    for b in body:
        b = dict(b)
        kind = b.pop("type")
        out.append(BLOCKS[kind](**b))
    return "".join(out)


# ------------------------------------------------------------------ pages
def page(lesson, s):
    css = (HERE / "theme.css").read_text(encoding="utf-8")
    chapters = lesson["chapters"]
    short = esc(lesson["short"])
    if s.get("kind") == "title":
        chips = "".join(f'<div class="chip"><i>{i}</i>{esc(c)}</div>' for i, c in enumerate(chapters, 1))
        kick = f'TRAINING · {esc(lesson.get("series", "SPECIALTY VISION"))}' + (f' · PART {lesson["part"]}' if lesson.get("part") else "")
        return (f'<!doctype html><meta charset=utf-8><style>{css}</style><body><div class="topline"></div>'
                f'<div class="bar"><div class="name">{short}</div><div class="pills"></div></div>'
                f'<div class="titlewrap"><div class="kick">{kick}</div><h1>{esc(lesson["title1"])}<span>{esc(lesson["title2"])}</span></h1>'
                f'<div class="chips">{chips}</div></div></body>')
    ch = s.get("ch")
    pills = ""
    for i, c in enumerate(chapters, 1):
        cls = "on" if ch == i else ("done" if ch and i < ch else "")
        pills += f'<div class="pill {cls}"><b>{i}</b>{esc(c)}</div>'
    kick = f'<div class="kick">{esc(s["kick"])}</div>' if s.get("kick") else ""
    return (f'<!doctype html><meta charset=utf-8><style>{css}</style><body><div class="topline"></div>'
            f'<div class="bar"><div class="name">{short}</div><div class="pills">{pills}</div></div>'
            f'<div class="main">{kick}<h1 class="t">{esc(s["title"])}</h1>{blocks(s.get("body", ""))}</div></body>')


# ------------------------------------------------------------------ checks
EM = "\u2014"
def check(lesson):
    """Return (errors, warnings). Errors stop the build."""
    errs, warns = [], []
    if not lesson.get("sources"):
        errs.append("lesson needs a 'sources' list (where the facts came from)")
    for k in ("id", "team", "group", "hub_title", "short", "title1", "title2", "chapters", "slides"):
        if not lesson.get(k):
            errs.append(f"missing field: {k}")
    text_all = json.dumps(lesson, ensure_ascii=False)
    if EM in text_all:
        errs.append("em dash found (team rule: never use an em dash)")
    if re.search(r"Claude\s*3\.5|3\.5\s*(Opus|Sonnet|Haiku)", text_all):
        errs.append("old model version name found. Use plain Opus / Sonnet / Haiku")
    if not lesson["slides"] or lesson["slides"][0].get("kind") != "title":
        errs.append("first slide must have kind 'title'")
    for i, s in enumerate(lesson.get("slides", [])):
        say = s.get("say", "")
        words = say.split()
        if not words:
            errs.append(f"slide {i}: no narration ('say')")
            continue
        sents = [x for x in re.split(r"(?<=[.!?])\s+", say) if x]
        longest = max(len(x.split()) for x in sents)
        if longest > 32:
            warns.append(f"slide {i}: a sentence has {longest} words (aim for 7th grade: short sentences)")
        if len(words) > 110:
            warns.append(f"slide {i}: {len(words)} words of narration is long for one slide")
        if s.get("ch") and s["ch"] > len(lesson["chapters"]):
            errs.append(f"slide {i}: chapter {s['ch']} does not exist")
    for i, x in enumerate(lesson.get("quiz", [])):
        if not (x.get("q") and isinstance(x.get("a"), list) and len(x["a"]) >= 2 and isinstance(x.get("c"), int) and 0 <= x["c"] < len(x["a"]) and x.get("why")):
            errs.append(f"quiz question {i + 1}: needs q, a (2 or more answers), c (index of the right answer) and why")
    if lesson.get("quiz"):
        cs = [x.get("c") for x in lesson["quiz"]]
        if len(cs) > 2 and len(set(cs)) == 1:
            warns.append("quiz: the right answer is always in the same place. Mix it up")
    total = sum(len(s.get("say", "").split()) for s in lesson.get("slides", []))
    mins = total / 135
    if mins > 7:
        warns.append(f"about {mins:.1f} min of narration. Hub lessons are best at 3 to 6 minutes")
    return errs, warns


# ------------------------------------------------------------------ audio / captions
def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit(f"command failed: {' '.join(map(str, cmd[:3]))}")
    return r

async def tts(text, out_mp3):
    import edge_tts
    com = edge_tts.Communicate(text, CFG["voice"], rate=CFG.get("rate", "-4%"), boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return words

def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())

def restore_punctuation(words, script):
    """edge-tts returns words without punctuation. Match them back to the script."""
    toks = script.split()
    j, out = 0, []
    for st, en, w in words:
        found = None
        for k in range(j, min(j + 4, len(toks))):
            if norm(toks[k]) == norm(w) or norm(toks[k]).startswith(norm(w)) and norm(w):
                found = k
                break
        if found is not None:
            out.append((st, en, toks[found]))
            j = found + 1
        else:
            out.append((st, en, w))
    return out

def chunk(words, offset):
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if (len(cur) >= 4 and re.search(r"[.,;:?!]$", w[2])) or len(cur) >= 9:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        st = c[0][0] + offset
        en = (chunks[i + 1][0][0] if i + 1 < len(chunks) else c[-1][1] + 0.35) + offset
        out.append((st, en, " ".join(x[2] for x in c)))
    return out

def ass_time(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"

def find_edge():
    for p in CFG["browser_candidates"]:
        if Path(p).exists():
            return p
    raise SystemExit("Edge or Chrome not found. Add its path to browser_candidates in config.json")


# ------------------------------------------------------------------ hub entry
def match_close(s, start, open_ch, close_ch):
    """Index of the bracket that closes the one at s[start]. Skips JS strings."""
    depth, i, q = 0, start, None
    while i < len(s):
        c = s[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "\"'`":
            q = c
        elif c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("unbalanced brackets in index.html")

def hub_entry(lesson, rel_file, seconds):
    mins = int(seconds / 60 + 0.5)
    d = date.today().strftime("%b %d, %Y").replace(" 0", " ")
    j = lambda v: json.dumps(v, ensure_ascii=False)
    return f'{{title:{j(lesson["hub_title"])}, date:{j(d)}, url:"", file:{j(rel_file)}, length:"{max(mins, 1)} min"}}'

def add_to_hub(lesson, rel_file, seconds):
    idx = REPO / "index.html"
    s = idx.read_text(encoding="utf-8")
    if rel_file in s:
        print("hub: already listed, nothing to add")
        return False
    m = re.search(r'\{id:"%s"' % re.escape(lesson["team"]), s)
    if not m:
        raise SystemExit(f"hub: no team with id '{lesson['team']}' in index.html")
    gk = s.index("groups:", m.start()) + len("groups:")
    ref = re.match(r"\s*([A-Za-z_]\w*)", s[gk:])
    if ref:  # groups kept in a named list, e.g. groups:RECORDINGS
        g0 = s.index("const %s = [" % ref.group(1)) + len("const %s = " % ref.group(1))
    else:
        g0 = s.index("[", gk)
    g1 = match_close(s, g0, "[", "]")
    groups = s[g0:g1]
    entry = hub_entry(lesson, rel_file, seconds)
    gm = re.search(r'group:%s' % re.escape(json.dumps(lesson["group"])), groups)
    if gm:
        v0 = g0 + groups.index("videos:[", gm.start()) + len("videos:")
        v1 = match_close(s, v0, "[", "]")
        before = s[:v1].rstrip()
        s = before + ",\n     " + entry + "\n    " + s[v1:]
    else:
        before = s[:g1].rstrip()
        new = f'{{group:{json.dumps(lesson["group"])}, folder:"", videos:[\n     {entry}\n    ]}}'
        s = before + ",\n    " + new + "\n   " + s[g1:]
    idx.write_text(s, encoding="utf-8")
    print(f"hub: added to team '{lesson['team']}', group '{lesson['group']}'")
    return True


def add_quiz(lesson, vid):
    """Put the lesson's quiz into VQUIZ in index.html, keyed by the video file name."""
    quiz = lesson.get("quiz")
    if not quiz:
        print("hub: no quiz in the lesson file (add a 'quiz' list to give this video a quiz)")
        return False
    idx = REPO / "index.html"
    s = idx.read_text(encoding="utf-8")
    if re.search(r"^\s*'%s':\s*\[" % re.escape(vid), s, re.M):
        print("hub: quiz already listed, nothing to add")
        return False
    q0 = s.index("const VQUIZ = {")
    q1 = match_close(s, q0 + len("const VQUIZ = "), "{", "}")
    j = lambda v: json.dumps(v, ensure_ascii=False)
    rows = ",\n".join(f"    {{q:{j(x['q'])}, a:{j(x['a'])}, c:{int(x['c'])}, why:{j(x['why'])}}}" for x in quiz)
    before = s[:q1].rstrip()
    s = before + ",\n  '" + vid + "': [\n" + rows + "\n  ]\n" + s[q1:]
    idx.write_text(s, encoding="utf-8")
    print(f"hub: quiz added ({len(quiz)} questions)")
    return True

# ------------------------------------------------------------------ build
def build(lesson_path, add_hub=False, check_only=False, sheet=True):
    lesson = json.loads(Path(lesson_path).read_text(encoding="utf-8"))
    errs, warns = check(lesson)
    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    if errs:
        raise SystemExit("fix the errors above, then run again")
    print("checks passed" + (f" with {len(warns)} warning(s)" if warns else ""))
    if check_only:
        return
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} not found. Run setup.bat first")
    vid = lesson["id"]
    wd = WORK / vid
    wd.mkdir(parents=True, exist_ok=True)
    PAD = 0.9
    caps, offset, durs = [], 0.0, []
    for i, s in enumerate(lesson["slides"]):
        (wd / f"s{i}.html").write_text(page(lesson, s), encoding="utf-8")
        mp3 = wd / f"s{i}.mp3"
        words = asyncio.run(tts(s["say"], mp3))
        words = restore_punctuation(words, s["say"])
        lead = 0.4 if i == 0 else 0.0
        dur = words[-1][1] + lead + PAD + (0.4 if i == 0 else 0)
        run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-af",
             f"adelay={int(lead * 1000)}|{int(lead * 1000)},apad,loudnorm=I=-16:TP=-1.5:LRA=11",
             "-t", f"{dur:.3f}", "-ar", "44100", "-ac", "2", str(wd / f"s{i}.wav")])
        caps += chunk([(a + lead, b + lead, t) for a, b, t in words], offset)
        durs.append(dur)
        offset += dur
        print(f"  slide {i}: {dur:4.1f}s  {len(s['say'].split())} words")
    edge = find_edge()
    for i in range(len(lesson["slides"])):
        run([edge, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={wd / f's{i}.png'}",
             "--window-size=1920,1080", "--force-device-scale-factor=1", (wd / f"s{i}.html").as_uri()], timeout=90)
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "", "[V4+ Styles]",
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
           "Style: Cap,Segoe UI Semibold,38,&H00FFFFFF,&H00FFFFFF,&H00260F07,&H00000000,0,0,0,0,100,100,0,0,3,16,0,2,60,60,42,1", "",
           "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    for st, en, t in caps:
        ass.append(f"Dialogue: 0,{ass_time(st)},{ass_time(en)},Cap,,0,0,0,,{t}")
    (wd / "cap.ass").write_text("\n".join(ass), encoding="utf-8")
    with open(wd / "img.txt", "w") as f:
        for i, d in enumerate(durs):
            f.write(f"file 's{i}.png'\nduration {d:.3f}\n")
        f.write(f"file 's{len(durs) - 1}.png'\n")
    with open(wd / "aud.txt", "w") as f:
        for i in range(len(durs)):
            f.write(f"file 's{i}.wav'\n")
    rel = f"videos/rec/{lesson['team']}/{vid}.mp4"
    out = REPO / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "img.txt", "-f", "concat", "-safe", "0", "-i", "aud.txt",
         "-vf", "fps=30,format=yuv420p,subtitles=cap.ass", "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-tune", "stillimage",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(out)], cwd=str(wd))
    info = run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "json", str(out)]).stdout
    fmt = json.loads(info)["format"]
    seconds, size = float(fmt["duration"]), int(fmt["size"])
    print(f"video: {out}  ({seconds / 60:.1f} min, {size / 1e6:.1f} MB)")
    if size > 95e6:
        print("WARN  file is near GitHub's 100 MB limit")
    if sheet:
        n = len(durs)
        cols = 3
        rows = math.ceil(n / cols)
        args = ["ffmpeg", "-v", "error", "-y"]
        for i in range(n):
            args += ["-i", str(wd / f"s{i}.png")]
        scaled = "".join(f"[{i}:v]scale=640:-1[v{i}];" for i in range(n))
        layout = "|".join(f"{(i % cols) * 640}_{(i // cols) * 360}" for i in range(n))
        args += ["-filter_complex", scaled + "".join(f"[v{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={layout}[o]",
                 "-map", "[o]", "-frames:v", "1", str(wd / "contact-sheet.png")]
        run(args)
        print(f"contact sheet: {wd / 'contact-sheet.png'}")
    if add_hub:
        add_to_hub(lesson, rel, seconds)
        add_quiz(lesson, vid)
    else:
        print("hub: not added yet. Run again with --add-to-hub when the video looks right")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("--add-to-hub", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    build(a.lesson, a.add_to_hub, a.check)
