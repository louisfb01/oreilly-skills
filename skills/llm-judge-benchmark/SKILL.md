---
name: llm-judge-benchmark
description: "Build your own benchmark for your own task, with LLM judges you can trust: define the task and what every model sees, rate a few dozen outputs by hand first, write a rubric that doesn't anchor the judge, score what you can with code, pick judges from different labs and measure them against your ratings, gate every change on a held-out set, and rank models head to head. Use when the user wants to evaluate or compare models, prompts or agents on their own work, build an LLM-as-judge, write a rubric, or check whether a judge agrees with them."
---

# LLM Judge Benchmark

How to measure models on **your** task, the way ToneBench (benchmark.towardsai.com) measures whether a model can write like one specific person. A public leaderboard tells you about someone else's task. For yours, you need your benchmark, and judges you have measured.

> Start from this file, then make it yours: every correction you give goes to `FEEDBACK.md`, and the ones you repeat become rules here.

## 1. Define the task and what every model sees

- Write down the ideal task: the input (brief, documents, guides), the one model, the output you expect, its length.
- Give every model **exactly the same input**, and log what each one really received and used. Common silent differences: one provider's default tools searched the web (and found the answer), an open model ran on a host that let it think 6 to 18 times less, a model set to "no reasoning" reasoned anyway.
- So: no tools unless the task needs them, one pinned host per model, the thinking level set explicitly and checked in the log. Compare inputs across models before you compare scores.
- Pick tasks that differ from each other (kinds of output, topics, lengths). Ten is plenty to start.

## 2. Generate several times

Generate each output several times (5 is a good start) and look at the spread. Some models are steady; others land in two clusters or all over the place. Rank on all runs, and report the spread.

## 3. Rate by hand before you write the judge

- Rate a few dozen outputs yourself, 1 to 5, **on the same categories your judge will score**. Have a teammate or two rate too.
- Include your own best work, unmarked. It should land at the top of your scale. If many models beat you on your own task, the rubric measures something else.
- Include a few controls, damaged on purpose (generic AI phrasing added, sentences shuffled). Any judge must score them low.
- Split the ratings: some become examples in the rubric, the rest is a **held-out set the judge never sees**. That held-out set is how you test every judge and every change.
- Know the ceiling: measure how much your raters agree with each other. On a subjective task, two people may only agree at around 0.4. Aim for that, not for 1.

## 4. Write the rubric by hand

An agent can draft it; you rewrite it, several times, until it measures what you mean.

- **One question per metric**, the way you'd ask a person ("Does it sound like me talking?").
- **Bands with words, not numbers to copy**: what 90-100, 70-89, 50-69, 25-49 and 0-24 mean, with short examples of what is and isn't you. A rubric that shows examples with exact scores ("this one is a 52") makes judges copy those numbers: plot the judge's scores and a spike at your example values means it copies. Put examples in ranges, spread evenly.
- **Habits that mislead a judge**, each with a check (length mistaken for depth, confident tone mistaken for accuracy, keywords mistaken for voice).
- **Evidence first**: the judge quotes the passage it relies on, then gives the score, then one sentence why.
- Weight the metrics by what matters to you, and say so. Score = each metric × its weight, added up.

## 5. Score with code wherever you can

Length, banned words and phrases, required sections, format, citations present: compute them, don't judge them. Code is free, exact and never drifts. Keep the judges for what needs judgment.

## 6. Pick and measure your judges

Measure your judges like you measure your models. For each candidate judge (model and thinking level):

1. **Agreement with your ratings** on the held-out set: rank correlation (Spearman). Compare **rankings, not raw scores**: a strict judge and a generous one can agree on who is best.
2. **Repeatability**: score the same outputs twice. The gap between the two runs is your noise floor; a difference smaller than that means nothing. Higher thinking usually helps.
3. **Lab bias**: compare its scores on its own lab's models with the others. Judges have a favorite lab. Keep each judge off its own lab's outputs.
4. **Cost**: the most agreement isn't always worth ten times the tokens.

Use several judges from **different labs** with equal say, and check that removing any one of them doesn't change the top of the board. `scripts/judge_check.py` runs checks 1 to 3 on a CSV of scores.

## 7. Gate every change

A new judge, a new thinking level, a rubric edit, a model added: each one takes the same test on the held-out set. Set a rule in advance (for example: if agreement with your ratings drops by more than 0.05, the change doesn't ship). Pin every model version: a new judge is a new benchmark.

## 8. Pilot, then scale

Run a small pilot (a few models, a few tasks) and iterate before you pay for the full run: re-judging everything after one rubric change can cost thousands. Estimate tokens per output × outputs × judges before starting.

## 9. Rank models head to head

Average judges per output, then outputs per model, per task. For the leaderboard, compare models pairwise on the same tasks and fit Elo or Bradley-Terry: ranks are more stable than averages of absolute scores. Publish the spread and what you measured, not just the rank.

## What to report

For every run: what each model received (inputs, tools, host, thinking level), scores per metric and judge, the spread over runs, each judge's agreement with your ratings, and what changed since the last run. Say what the benchmark measures and what it doesn't: one task, one voice, one data point.

## Feedback log

After each run where something went wrong or you corrected it, the agent adds an entry to [FEEDBACK.md](FEEDBACK.md). When a lesson repeats, it moves into this file.
