# Hub video workflow

Turns teaching material from the team Drive folders and approved team GitHub repos into short videos for the Specialty Vision training hub. Every video has the same look as the Avner AI Training videos, and comes with a short quiz.

The full plan (why, who does what, privacy rules, next steps) is in [docs/VIDEO-WORKFLOW-PLAN.md](../../docs/VIDEO-WORKFLOW-PLAN.md).

## Easiest way: ask Claude

1. Once: double-click `setup.bat`, then `install-skill.bat`. Setup makes `config.local.json` for you. Add the team repos and the Video ideas link to it (or ask Claude to).
2. In Claude Code, type `/hub-video`.
3. Claude scans the team Drive folders and the approved GitHub repos, and posts new video ideas to the private **Video ideas** page.
4. The team clicks **Make video** or **Skip** on each idea. Picked ideas show on the hub's **Coming soon** tab.
5. Claude builds each picked video and its quiz, and shows you a picture of every slide. It adds the video to the hub only after you say yes, and never pushes to GitHub without your yes.

## Step by step (no Claude needed to scan or build)

| Step | Do this | You get |
|---|---|---|
| 1 | Double-click `scan.bat` (or `scan.bat Avner`) | A list of files marked NEEDS UPDATE, NEW, MAYBE ON HUB, ASK OWNER, ON HUB or SKIPPED. Saved in `.local\candidates.md` |
| 2 | Write a lesson file in `lessons\` (copy `_example.json`) | The script, slides and quiz for one video |
| 3 | Run `build.bat lessons\my-lesson.json` | The MP4, plus `.work\my-lesson\contact-sheet.png` to check every slide |
| 4 | Happy? Run `build.bat lessons\my-lesson.json --add-to-hub` | The video and its quiz are listed on the right hub tab |
| 5 | Commit and push (see the main README) | The live site updates in about a minute |

## What it checks for you

- A `sources` list is required, so every fact has a home.
- No em dashes. No old model version names.
- Long sentences and long slides get a warning.
- Each quiz question needs a question, 2 or more answers, the right answer and a short "why". You get a warning if the right answer is always in the same place.
- **Needs update:** when a file is marked on the hub, its version is saved (for GitHub, the file's fingerprint; for Drive, its changed date and size). If the file changes later, the scan lists it first as NEEDS UPDATE, with when it changed. Check whether the video now teaches the old way. Fix the video, or if the change does not matter, run `scan.py --mark "<file>" --status on-hub` to save the new version.
- Files with sensitive names (confidential, patient, password, contract and so on) are skipped by the scan.
- GitHub files that look like they hold a key, token or password are skipped.
- The scan only looks in the teaching folders listed in `config.json` and the repos listed in `config.local.json`, not client folders.

## The lesson file

One JSON file per video in `lessons\`. Copy `_example.json`. It holds:

- `id`, `team` (hub tab: ai, ai-plus, design, web, avner), `group` (section on the tab), `hub_title`
- `short`, `title1`, `title2`, `chapters` (4 to 6), `series` and `part` (optional)
- `sources`: where every fact came from
- `slides`: the title slide, the lesson slides and a recap. Each slide has its narration in `say`.
- `quiz`: 4 or 5 questions. `c` is the right answer (0 = first). Mix up where the right answer is.

## Files

- `scan.py`, `build.py`: the two tools.
- `config.json`: scan folders, voice, teams, and the GitHub scan rules. Add a folder to `teaching_folders` to scan it. Public.
- `config.local.json`: **private, on this computer only, never pushed.** The team repo list and the Video ideas page link. Starts as a copy of `config.local.example.json`.
- `ledger.json`: Drive files already on the hub or skipped on purpose. Keeps old material from being remade. Public.
- `ledger.local.json`: **private, never pushed.** The same, for GitHub files, so repo names stay off the public repo.
- `theme.css`: the slide look.
- `lessons\`: the finished lesson files (Avner Parts 3 to 5, and AI Crew).
- `SKILL.md`: the `/hub-video` command. Run `install-skill.bat` again after you change it.

## GitHub repos

- A repo is read only when its owner said yes (`"owner_ok": true` in `config.local.json`). Others show as ASK OWNER.
- Only workflow docs are read: README, SKILL.md, agents, commands, PLAN.md and docs. Code and old folders are skipped.
- To add a teammate's repo: they add your GitHub account as a collaborator (read access is enough), then add the repo to `config.local.json`.
- You need the GitHub command line tool, logged in (`gh auth login`). `setup.bat` checks this.
- Videos about a repo show how to USE the workflow, never its code, client names, keys or settings.

## Video ideas page and Coming soon

- **Video ideas** is a private claude.ai page. Its link is in `config.local.json`. Share it with teammates as Contributors so they can click Make video and Skip.
- **Coming soon** on the hub is the `COMING_SOON` list in `index.html`. It shows only a title, a team and one short line, because the hub is public. A video comes off the list when it goes on the hub.

## Good to know

- This repository is public. Only use material that is safe for anyone to see.
- Drive files load slowly the first time. A scan can take a few minutes.
- The voice needs an internet connection.
- Keep each video under 100 MB. Slide videos are usually 4 to 8 MB.
