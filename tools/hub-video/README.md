# Hub video workflow

Turns teaching material from the team Claude folders into short videos for the Specialty Vision training hub. Every video has the same look as the Avner AI Training videos.

## Easiest way: ask Claude

1. Once: double-click `setup.bat`, then `install-skill.bat`.
2. In Claude Code, type `/hub-video`.
3. Claude scans the team folders, shows you what is new, and asks which ones to make. It builds each video, shows you a picture of every slide, and only adds it to the hub after you say yes. It never pushes to GitHub without your yes.

## Step by step (no Claude needed to scan or build)

| Step | Do this | You get |
|---|---|---|
| 1 | Double-click `scan.bat` (or `scan.bat Avner`) | A list of files marked NEW, MAYBE ON HUB, ON HUB or SKIPPED. Saved in `.local\candidates.md` |
| 2 | Write a lesson file in `lessons\` (copy `_example.json`) | The script and slides for one video |
| 3 | Run `build.bat lessons\my-lesson.json` | The MP4, plus `.work\my-lesson\contact-sheet.png` to check every slide |
| 4 | Happy? Run `build.bat lessons\my-lesson.json --add-to-hub` | The video is listed on the right hub tab |
| 5 | Commit and push (see the main README) | The live site updates in about a minute |

## What it checks for you

- A `sources` list is required, so every fact has a home.
- No em dashes. No old model version names.
- Long sentences and long slides get a warning.
- Files with sensitive names (confidential, patient, password, contract and so on) are skipped by the scan.
- The scan only looks in the teaching folders listed in `config.json`, not client folders.

## Files

- `scan.py`, `build.py`: the two tools.
- `config.json`: scan folders, voice, teams. Add a folder to `teaching_folders` to scan it.
- `ledger.json`: what is on the hub and what was skipped on purpose. Keeps old material from being remade.
- `theme.css`: the slide look.
- `lessons\`: the finished lesson files (the three Avner Part 3 to 5 videos are here).
- `SKILL.md`: the `/hub-video` command.

## GitHub repos

The scan also reads team GitHub repos listed in `config.local.json` under `github`. That file stays on this computer and is never pushed, so repo names stay private. Copy `config.local.example.json` to `config.local.json` to start. Run `scan.bat` as usual, or `python scan.py --github` for GitHub only.

- A repo is read only when its owner said yes (`"owner_ok": true`). Others show as ASK OWNER.
- Only workflow docs are read (README, SKILL.md, agents, commands, docs). Files that look like they hold a key or password are skipped.
- To add a teammate's repo: they add your GitHub account as a collaborator (read access is enough), then add the repo to `config.local.json`.
- You need the GitHub command line tool, logged in (`gh auth login`).

## Good to know

- This repository is public. Only use material that is safe for anyone to see.
- Drive files load slowly the first time. A scan can take a few minutes.
- The voice needs an internet connection.
- Keep each video under 100 MB. Slide videos are usually 4 to 8 MB.
