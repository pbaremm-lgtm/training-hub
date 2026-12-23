# Specialty Vision Training Hub

A simple website where the team watches short training videos, takes quizzes, and finds ready-to-use prompts.

**Live site:** https://pbaremm-lgtm.github.io/training-hub/

## What is on the site

- **Lessons:** short videos for everyone. There are 5 so far, covering how to build better eye clinic websites, health literacy, and clear communication.
- **Quizzes:** one quiz for each lesson. Each takes about 3 to 5 minutes. Type your name and pick your team (AI, Dev, or Design) to start.
- **Prompts:** copy-and-paste prompts for the team.
- **Team videos:** screen recordings for the AI Team, AI Team enhanced, Design Team, Web Team, and Avner AI Training.

Progress is saved in your own browser only. If you switch computers or clear your browser data, your progress starts over.

## Making new training videos

See [docs/VIDEO-WORKFLOW-PLAN.md](docs/VIDEO-WORKFLOW-PLAN.md) for how team workflows become hub videos, who does what, the privacy rules and the next steps.

## How the project is set up

```
index.html          The whole site (one page, no build step)
videos/             The 5 lesson videos
videos/rec/         Team screen recordings, sorted into folders
  ai-enhanced/
  avner/
  design/
  web/
```

The site is plain HTML, CSS, and JavaScript. It is hosted for free with GitHub Pages from the `main` branch.

## How to update the site

1. Change `index.html` or add a video to the `videos` folder.
2. Save your changes to GitHub:
   ```
   git add -A
   git commit -m "Describe what you changed"
   git push
   ```
3. Wait about one minute. The live site updates on its own.

## Good to know

- This repository is **public**. Anyone with the link can see the page and download the videos, even the ones marked as locked on the site. Do not add anything private here.
- GitHub will not accept a single file bigger than 100 MB. Keep each video under that size.
- Keep the whole repository under 1 GB. It is about 600 MB now.
