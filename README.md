# O'Reilly Skills Live: skills from my sessions

Agent skills and setup material from my weekly sessions in the **O'Reilly Skills Live** series, co-hosted with Lucas Soares. One folder per week. Every skill works with Claude Code, Codex, or any agent that reads `SKILL.md` files, and each one is a starting point: adapt it to your own work.

By [Louis-François Bouchard](https://www.louisbouchard.ai/), CTO and co-founder of Towards AI.

## Weeks

| Week | Session | What you get |
| --- | --- | --- |
| 1 · Nov 10, 2026 | [How I build talks with Claude](weeks/01-how-i-build-talks/) | The [`talk-decks`](skills/talk-decks/) skill, a prompt to build your own from your past threads, and the [slides (PDF)](weeks/01-how-i-build-talks/how-i-build-talks-with-claude-slides.pdf) From Lucas: the [`workshop-kit`](skills/workshop-kit/) skill |
| 2 · Nov 17, 2026 | [A second brain my agents can read](weeks/02-second-brain/) | Points to [obsidian-agent-vault-template](https://github.com/louisfb01/obsidian-agent-vault-template), a ready-to-use vault with rules, skills and a feedback loop, and the [slides (PDF)](weeks/02-second-brain/second-brain-my-agents-can-read-slides.pdf) |
| 3 · Nov 24, 2026 | [Artifacts mastermind](weeks/03-artifacts/) | The [`html-prototypes`](skills/html-prototypes/) skill: custom HTML pages and review pages your agent builds and reads back, and the [slides (PDF)](weeks/03-artifacts/artifacts-mastermind-slides.pdf) |
| 4 · Dec 1, 2026 | [ToneBench: LLM judges I can trust](weeks/04-tonebench/) | The [`llm-judge-benchmark`](skills/llm-judge-benchmark/) skill and a judge-check script, and the [slides (PDF)](weeks/04-tonebench/tonebench-slides.pdf) |
| 5 · Dec 8, 2026 | [Work that runs without me](weeks/05-scheduled-tasks/) | Two skills: [`scheduled-tasks`](skills/scheduled-tasks/) (from a task that works in a thread to a safe daily automation, with you in the loop) and [`agent-status-board`](skills/agent-status-board/) (one board for every Codex and Claude job across your accounts), and the [slides (PDF)](weeks/05-scheduled-tasks/scheduled-tasks-slides.pdf) |
| 6 · Dec 15, 2026 | [Learning with agent skills](weeks/06-learning-with-agent-skills/) | From Lucas: how he learns with AI agents and skills, the [slides (PDF)](weeks/06-learning-with-agent-skills/learning-with-agent-skills-slides.pdf) and the [interactive deck (HTML)](weeks/06-learning-with-agent-skills/learning-with-agent-skills-deck.html) |

## Install the skills

**Claude Code**, for all your projects:

```bash
git clone https://github.com/louisfb01/oreilly-skills.git
mkdir -p ~/.claude/skills
cp -r oreilly-skills/skills/* ~/.claude/skills/
```

For one project only, copy them into `.claude/skills/` inside that project instead.

**Codex:** copy the same folders into `~/.codex/skills/`.

**Any other agent:** tell it to read the skill's `SKILL.md` before the task.

To take just one skill, copy only its folder, for example `skills/talk-decks/`.

## How these skills are meant to be used

Each skill folder has:

- `SKILL.md`: how the job is done. This is what the agent reads.
- `FEEDBACK.md`: where your agent logs what you corrected after each run. When you repeat a correction, it moves into `SKILL.md`. After a few runs, the skill is yours.
- `references/` (optional): longer guides the skill loads only when it needs them.

The rules in these skills came from my own corrections. Yours will differ, so expect to edit them.

## Repo layout

```
skills/<skill>/            installable skills (copy these into your agent's skills folder)
weeks/<NN-topic>/          one page per session: what it covered, how to use its skill, extras
templates/                 skeletons for adding a new week and a new skill
```

Adding a week: copy `templates/week/` to `weeks/<NN-topic>/`, and if the week has a skill, copy `templates/skill/` to `skills/<skill-name>/`. Then add a row to the table above.

## License

MIT. See [LICENSE](LICENSE).
