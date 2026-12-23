---
name: hub-video
description: Find teaching material in the team Claude Drive folders and approved team GitHub repos that is not on the Specialty Vision training hub yet, post it as ideas on the private Video ideas page, then turn the picked ideas into hub videos with a quiz, in the same format as the Avner AI Training videos. Use when the user types /hub-video, or asks to "make hub videos", "check the team folders or repos for training material", "make a video about a workflow", "add new training videos", or "update the training hub".
---

# /hub-video

Scan the team Drive folders and approved GitHub repos, post ideas to the Video ideas page, build the picked videos with a quiz, add them to the hub.
The full plan is in `docs/VIDEO-WORKFLOW-PLAN.md` in the training-site repo.
Tool folder: read `tool-path.txt` next to this file. If it is missing, use
`tools/hub-video` inside the training-site repo (it has `scan.py`, `build.py`, `config.json`, `lessons/`).

## Rules that never bend
- Only make videos for material that is NOT already on the hub. `scan.py` marks items NEEDS UPDATE, NEW, MAYBE ON HUB, ASK OWNER, ON HUB or SKIPPED. Do not remake ON HUB items. For MAYBE ON HUB, compare with the hub entry and ask. NEEDS UPDATE means a file changed after its video was made (see step 1).
- The hub repo is public. Never use client work, patient information, passwords, contracts, or money details. Never put them in a lesson, on a slide, or in the narration. If a file looks sensitive, skip it and say so.
- Never use an em dash anywhere. Write at a 7th grade reading level: short sentences, plain words.
- Facts must be right. Check every claim about a tool, command or setting against the current official docs (for Claude Code: the Claude Code docs). Use plain model names (Opus, Sonnet, Haiku), no version numbers. Say when a command is custom (comes from a template) or from another company. Drop unsourced stats.
- Same format every time: use `build.py`. Do not invent a new look.
- Do not push to GitHub until the user says yes. Publishing is public.
- Private names stay private: repo names, the Video ideas link and GitHub ledger entries live only in `config.local.json` and `ledger.local.json` (never pushed). Never write them into `index.html`, lesson files, `ledger.json` or docs.

## Steps
1. **Scan.** Run `python scan.py` (Drive folders and GitHub repos together; `--github` for GitHub only, `--repo owner/name` for one repo, `--no-github` for Drive only) (add `--team Avner` for one team, `--all --team Avner` to look wider; wide scans also skip sensitive-looking names). Drive files load slowly, so allow a few minutes. Show the user a short table of NEW items only: file, type, size, one line on what it seems to cover. Mention how many were already on the hub.
   - **NEEDS UPDATE** items come first. Each one is a file a hub video was made from that has changed since. Show them in their own short table (file, video, when it changed, the change message). For each, read what changed (for GitHub: `gh api repos/<owner>/<repo>/commits?path=<path>` and the diff) and tell the user in one line whether the video now teaches something wrong. If yes, add an idea `update-<video id>` to the Video ideas page with `title: "Update: <hub title>"` and `about` saying what changed. If the change does not matter (typo, wording), ask the user, then clear it with `python scan.py --mark "<path>" --status on-hub` (it keeps the video name and saves the new version).
2. **Post ideas and read the picks.** The private Video ideas page (`ideas_page` in `config.local.json`) is where the team decides. With the claude-artifacts tools:
   - `db_list` collection `ideas` first. Any idea with `status: "make"` is a pick: make those videos (step 3 on). Ideas with `status: "skip"` stay skipped.
   - Group the NEW scan items into ideas (one idea per workflow or topic, usually one per repo) and add each one with `db_write` op `set` on `ideas/<id>`: `title`, `about` (what the video teaches, 1 to 2 plain sentences), `why` (why it is worth a video), `team` (hub tab id), `source` (for example "Private GitHub repo" or "Team Drive"), `length` ("4 min"), `files` (the scan paths), `status: "new"`, `note: ""`, `addedAt` (ms). Never overwrite an idea that already exists.
   - Give the user the page link and say how many new ideas were added. If the user prefers to choose in chat, ask them (multi-select) and set `status` for them.
   - When an idea becomes `make`, add it to `COMING_SOON` in `index.html` (`{title, team, about, when}`) with a public-safe title and line: no repo names, file names or client details.
3. **Read the material.**
   - `.md` and text decks: read them.
   - Image-only decks (`image-deck`): open the file in the Drive viewer with Claude in Chrome and read the slides. Do not download unless the user says yes.
   - Video or audio: try Drive `read_file_content` for a transcript; otherwise ask the user for notes.
   - Google Docs: read with the Drive connector.
4. **Write the lesson file** `lessons/<id>.json`. Copy `lessons/_example.json`. Fields: `id`, `team` (hub tab id: ai, ai-plus, design, web, avner), `group` (section name on the tab), `hub_title`, `part` and `series` (optional), `short`, `title1`/`title2`, `chapters` (4 to 6 pill names), `sources` (required: where the facts came from), `slides`. First slide is `"kind":"title"`, last is a recap. Each slide has `ch`, `kick`, `title`, `body` (blocks) and `say` (the narration, 40 to 85 words). Block types: `cards`, `term`, `callout`, `table`, `recap`, `split`, `html`. Part numbers continue from the highest part already on that tab. Add a `quiz` list: 4 or 5 questions, each `{q, a: [3 answers], c: index of the right answer, why}`, plain words, right answer in different places. Lesson `sources` for a private repo name the repo generically ("AI Crew repo: README.md"), not `owner/repo`.
5. **Check and build.** `python build.py lessons/<id>.json` runs the checks (sources, em dashes, old model names, sentence length), makes the voice, slides, captions and MP4, and writes `.work/<id>/contact-sheet.png`. Open the contact sheet and look at every slide for overflow, empty space or wrong facts. Fix the lesson file and rebuild.
6. **Review with the user.** Show the contact sheet and the length. Ask: add to the hub?
7. **Add to the hub.** `python build.py lessons/<id>.json --add-to-hub` (safe to repeat, it never adds twice). It adds the video to the team tab and the quiz to `VQUIZ`. To add only a quiz to a video already on the hub, without rebuilding: `python -c "import json,build; build.add_quiz(json.load(open('lessons/<id>.json',encoding='utf-8')), '<id>')"`. Remove the idea from `COMING_SOON` in `index.html`, and set the idea on the Video ideas page to `status: "made"`, `video: "<hub title>"` (`db_write` op `update` with `ifVersion`). Then record it: `python scan.py --mark "<path under root>" --status on-hub --video <id>` (GitHub paths go to `ledger.local.json` on their own). Marking saves the file's current version, so the scan can tell later if it changes. When you remake a video for a NEEDS UPDATE item, mark its files again the same way. If an older on-hub entry has no saved version, `python scan.py --baseline` saves one for all of them. For items the user rejects: `--status skipped --reason "..."`.
8. **Publish only after a clear yes.** Commit `index.html`, the new MP4 under `videos/rec/<team>/`, `lessons/<id>.json` and `ledger.json` (if it changed), then push. Before committing, run `git grep` for the private repo names and the ideas page id: they must not appear. The live site updates in about a minute. Verify the video URL returns 200.

## GitHub repos
- Repos are listed in `config.local.json` under `github.repos` (on this computer only, never pushed; copy `config.local.example.json` to start). Only repos with `"owner_ok": true` are read. Others show as ASK OWNER: ask the repo owner first, then set it to true.
- The scan reads only workflow docs: README, SKILL.md, agents, commands, PLAN.md, docs. It skips scripts, old folders and any file that looks like it holds a key, token or password.
- Most team repos are private, and the hub is public. Teach how to USE the workflow (what to type, what you get back, why it helps). Do not show code, prompts copied word for word, client names, settings files or anything from a SKIPPED file. Source lines look like `GitHub: owner/repo/path`.
- Usually make one video per repo (the README and SKILL.md together), not one per file. Mark every file you used with `--mark "github:owner/repo/path" --status on-hub --video <id>`.

## If something fails
- GitHub: run `gh auth status`. "cannot read repo" means this account has no access: ask the owner to add it as a collaborator.
- No `G:` drive: open Google Drive for desktop, or change `scan.root` in `config.json`.
- Scan finds nothing: add the folder to `teaching_folders` in `config.json`.
- Captions or voice missing: run `setup.bat`.
- Video ideas page will not load or save: check `ideas_page` in `config.local.json`, and that the page is shared with the person as a Contributor.
