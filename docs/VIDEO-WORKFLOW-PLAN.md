# Plan: turning team workflows into training hub videos

Last updated: December 23, 2026

## Why

Our teammates build Claude workflows: skills, agents, prompts and checklists. A short video teaches everyone else how to use them. This plan explains how a workflow becomes a video on the hub, who does what, and what comes next.

## Where video ideas come from

- **Team Drive folders** ("Claude Team Folders"): teaching folders listed for each team.
- **Team GitHub repos**: only repos whose owner said yes.

The scan looks only at teaching material. In GitHub repos, that means the README, skill files (SKILL.md), agent files, commands, plans and docs. It skips code, old folders, and any file that looks like it holds a key, token or password.

## The flow, step by step

1. **Scan.** Someone types `/hub-video` in Claude Code. Claude scans the Drive folders and the approved GitHub repos, and marks each item New, Maybe on hub, On hub, Skipped or Needs update. Needs update means a workflow changed after its video was made, so the video may teach the old way.
2. **Post ideas.** Claude groups the new items into video ideas (usually one per workflow) and adds them to the private **Video ideas** page. Each idea says what the video would teach and why it is worth making.
3. **Pick.** The team clicks **Make video** or **Skip** on each idea, with a note (for example "owner said yes").
4. **Coming soon.** Picked ideas show on the hub's **Coming soon** tab, with only a title and one short line.
5. **Build.** Claude writes the lesson and a short quiz, checks every fact against its sources, and builds the video.
6. **Check.** A person looks at every slide and watches the video.
7. **Publish.** After a clear yes, the video and its quiz go on its team's tab and the idea moves to "On the hub". It comes off Coming soon at the same time.

## Who does what

- **Workflow owner:** says yes before their workflow gets a video, and checks the facts.
- **Hub owner:** picks which ideas to make, checks the slides, and gives the final yes.
- **Claude:** scans, writes the lessons, builds the videos, and publishes only after a yes.

## Privacy rules

This hub repo is **public**. Anyone can see its files.

- Private repo names and the Video ideas page link are kept in `tools/hub-video/config.local.json` and `ledger.local.json`. Those files stay on one computer and are never pushed.
- Videos show **how to use** a workflow: what to type, what you get back, and why it helps. They never show code, client names, patient details, keys, passwords or settings files.
- Files that look sensitive are skipped by the scan, and are never used in a lesson.
- The Coming soon tab shows only a title, a team and one short line. No repo or file names.

## Adding a teammate's repo

1. The owner agrees to share it.
2. The owner adds the hub account as a read-only collaborator, or the repo is part of a team GitHub organization.
3. Add the repo to `config.local.json` with `"owner_ok": true`. Until then, the scan shows it as "Ask owner" and does not open its files.

## Video standards

- Same slide look as the Avner AI Training videos, made with `tools/hub-video/build.py`.
- 3 to 6 minutes, one idea per video.
- Plain 7th grade words. No em dashes.
- Every fact has a source in the lesson file. Claude Code facts are checked against the official docs.
- Plain model names (Opus, Sonnet, Haiku), no version numbers.
- Custom team commands (like `/crew`) are called our own commands, not built-in ones.
- Every video gets a quiz of 4 or 5 questions, like the other team videos.

## Done so far

- GitHub scan added to the `/hub-video` tool, with owner approval and key and password checks.
- Private Video ideas page with Make video and Skip buttons.
- Coming soon tab on the hub.
- First workflow video: **AI Crew: how eight helpers check a website for you** (AI Team tab), with a 5-question quiz.
- Quizzes are now part of the lesson file, and `build.py` adds them to the hub with the video.
- `setup.bat` now checks the GitHub tool and makes the private `config.local.json`.
- **Needs update check:** the scan remembers the version of every file a video was made from, and flags the video when that file changes.
- A **GitHub** button in the hub menu, under Team links.
- Fixes: videos for the AI Team tab now land on the right tab, and the scan no longer stops on special characters in file names.

## Next steps

1. Ask each teammate which repos they are happy to share. Decide between a team GitHub organization or adding collaborators one by one.
2. Sort the new Drive items into a short list of the strongest ideas, and post those to the Video ideas page.
3. Share the Video ideas page with the team as Contributors, so they can click Make video and Skip.
4. Optional: a weekly GitHub-only scan that adds new ideas automatically. (The Drive folders can only be read from the hub owner's computer.)
5. Keep videos small (slide videos are usually 4 to 8 MB). Keep the GitHub Pages site as the main copy of the hub.

## How to run it

See `tools/hub-video/README.md` for the step-by-step commands.
