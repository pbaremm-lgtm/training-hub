---
name: hub-video
description: Find teaching material in the team Claude folders that is not on the Specialty Vision training hub yet, then turn it into hub videos in the same format as the Avner AI Training videos. Use when the user types /hub-video, or asks to "make hub videos", "check the team folders for training material", "add new training videos", or "update the training hub".
---

# /hub-video

Scan the team Claude folders, pick what is worth teaching, build the video, add it to the hub.
Tool folder: read `tool-path.txt` next to this file. If it is missing, use
`tools/hub-video` inside the training-site repo (it has `scan.py`, `build.py`, `config.json`, `lessons/`).

## Rules that never bend
- Only make videos for material that is NOT already on the hub. `scan.py` marks items NEW, MAYBE ON HUB, ON HUB or SKIPPED. Do not remake ON HUB items. For MAYBE ON HUB, compare with the hub entry and ask.
- The hub repo is public. Never use client work, patient information, passwords, contracts, or money details. Never put them in a lesson, on a slide, or in the narration. If a file looks sensitive, skip it and say so.
- Never use an em dash anywhere. Write at a 7th grade reading level: short sentences, plain words.
- Facts must be right. Check every claim about a tool, command or setting against the current official docs (for Claude Code: the Claude Code docs). Use plain model names (Opus, Sonnet, Haiku), no version numbers. Say when a command is custom (comes from a template) or from another company. Drop unsourced stats.
- Same format every time: use `build.py`. Do not invent a new look.
- Do not push to GitHub until the user says yes. Publishing is public.

## Steps
1. **Scan.** Run `python scan.py` (add `--team Avner` for one team, `--all --team Avner` to look wider; wide scans also skip sensitive-looking names). Drive files load slowly, so allow a few minutes. Show the user a short table of NEW items only: file, type, size, one line on what it seems to cover. Mention how many were already on the hub.
2. **Choose.** Ask the user which NEW items to make (multi-select). Recommend merging items on the same topic into one video. Aim for 3 to 6 minutes per video, one idea per video.
3. **Read the material.**
   - `.md` and text decks: read them.
   - Image-only decks (`image-deck`): open the file in the Drive viewer with Claude in Chrome and read the slides. Do not download unless the user says yes.
   - Video or audio: try Drive `read_file_content` for a transcript; otherwise ask the user for notes.
   - Google Docs: read with the Drive connector.
4. **Write the lesson file** `lessons/<id>.json`. Copy `lessons/_example.json`. Fields: `id`, `team` (hub tab id: ai, ai-plus, design, web, avner), `group` (section name on the tab), `hub_title`, `part` and `series` (optional), `short`, `title1`/`title2`, `chapters` (4 to 6 pill names), `sources` (required: where the facts came from), `slides`. First slide is `"kind":"title"`, last is a recap. Each slide has `ch`, `kick`, `title`, `body` (blocks) and `say` (the narration, 40 to 85 words). Block types: `cards`, `term`, `callout`, `table`, `recap`, `split`, `html`. Part numbers continue from the highest part already on that tab.
5. **Check and build.** `python build.py lessons/<id>.json` runs the checks (sources, em dashes, old model names, sentence length), makes the voice, slides, captions and MP4, and writes `.work/<id>/contact-sheet.png`. Open the contact sheet and look at every slide for overflow, empty space or wrong facts. Fix the lesson file and rebuild.
6. **Review with the user.** Show the contact sheet and the length. Ask: add to the hub?
7. **Add to the hub.** `python build.py lessons/<id>.json --add-to-hub` (safe to repeat, it never adds twice). Then record it: `python scan.py --mark "<path under root>" --status on-hub --video <id>`. For items the user rejects: `--status skipped --reason "..."`.
8. **Publish only after a clear yes.** Commit `index.html`, the new MP4 under `videos/rec/<team>/`, `lessons/<id>.json` and `ledger.json`, then push. The live site updates in about a minute. Verify the video URL returns 200.

## If something fails
- No `G:` drive: open Google Drive for desktop, or change `scan.root` in `config.json`.
- Scan finds nothing: add the folder to `teaching_folders` in `config.json`.
- Captions or voice missing: run `setup.bat`.
