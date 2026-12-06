# Week 5: Work that runs without me

O'Reilly Skills Live, Dec 8, 2026. Scheduled tasks and everything I stopped doing by hand: about 28 recurring jobs across Codex, Claude and plain scripts, a benchmark that ran for weeks on its own, client outreach where Claude warms people up and I approve every message, and how I review it all in the first half hour of my day.

**Slides:** [scheduled-tasks-slides.pdf](scheduled-tasks-slides.pdf) (22 slides; Lucas's setup part is not included yet).

**Skill:** [`scheduled-tasks`](../../skills/scheduled-tasks/). How to go from a task that works in a thread to a skill to a schedule, what every run must do, and how to stay in the loop where it counts.

## Use it

Install the skill (see the [main README](../../README.md#install-the-skills)), do the task once with your agent until it's right, then ask:

> Use the scheduled-tasks skill. Turn what we just did into a skill, redo it from the skill alone, and when it works in a new chat, schedule it daily. Email me one report per run with what you did, what you'll do next and why, and anything you need from me.

## Make it yours

Decide where you want to be in the loop (an email reply, a tick in a page) and tell your agent; it goes in the skill. Every correction goes to `FEEDBACK.md`; the ones you repeat become rules.
