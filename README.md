# Specialty Vision Training Hub

A simple website where the team watches short training videos, takes quizzes, and finds ready-to-use prompts.

**Live site:** https://pbaremm-lgtm.github.io/training-hub/

## What is on the site

- **Lessons:** short videos for everyone. There are 5 so far, covering how to build better eye clinic websites, health literacy, and clear communication.
- **Quizzes:** one quiz for each lesson. Each takes about 3 to 5 minutes. Type your name and pick your team (AI, Dev, or Design) to start.
- **Prompts:** copy-and-paste prompts for the team.
- **Coming soon:** training videos the team is making next. It shows only a title, a team and one short line.
- **Team videos:** videos for the AI Team, AI Team enhanced, Design Team, Web Team, and Avner AI Training. Each team tab has a passcode. The AI Team tab now has the **AI Crew workflow** video. Most team videos have a short quiz.

Progress is saved in your own browser only. If you switch computers or clear your browser data, your progress starts over.

## Making new training videos

Team workflows (from the team Drive folders and approved GitHub repos) are turned into hub videos with the `/hub-video` tool.

- **The plan:** [docs/VIDEO-WORKFLOW-PLAN.md](docs/VIDEO-WORKFLOW-PLAN.md) explains how it works, who does what, the privacy rules and the next steps.
- **The tool:** [tools/hub-video/README.md](tools/hub-video/README.md) has the step-by-step commands.

In short: Claude scans for new material, the team picks ideas on a private Video ideas page, picked ideas show under Coming soon, and a video goes live only after a person checks every slide and says yes.

## How the project is set up

```
index.html              The whole site (one page, no build step)
docs/                   Plans and notes
  VIDEO-WORKFLOW-PLAN.md
tools/hub-video/        The /hub-video tool: scan, build slide videos, add them to the hub
  lessons/              One lesson file per slide video
videos/                 The 5 lesson videos
videos/rec/             Team videos, sorted into folders
  ai/                   AI Team slide videos (AI Crew)
  ai-enhanced/
  avner/
  design/
  web/
```

The site is plain HTML, CSS, and JavaScript. It is hosted for free with GitHub Pages from the `main` branch.

## How to update the site

1. Change `index.html` or add a video to the `videos` folder. For a new slide video, use the `/hub-video` tool. It adds the video to the right tab for you.
2. Save your changes to GitHub:
   ```
   git add -A
   git commit -m "Describe what you changed"
   git push
   ```
3. Wait about one minute. The live site updates on its own.

## Good to know

- This repository is **public**. Anyone with the link can see the page and download the videos, even the ones marked as locked on the site. Do not add anything private here.
- Private settings (team repo names, the Video ideas page link) live in `tools/hub-video/config.local.json` and `ledger.local.json`. They stay on one computer and are never pushed. Do not move them into the public files.
- GitHub will not accept a single file bigger than 100 MB. Keep each video under that size. Slide videos are usually 4 to 8 MB.
- Keep the whole repository under 1 GB. It is about 650 MB now.
