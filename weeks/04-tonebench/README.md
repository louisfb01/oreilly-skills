# Week 4: ToneBench, LLM judges I can trust

O'Reilly Skills Live, Dec 1, 2026. How we built ToneBench (benchmark.towardsai.com), a benchmark that asks whether any model can write like me, and what it took to trust its LLM judges: what every model sees, five scripts per task, a rubric rewritten by hand, judges from four labs measured against my team's ratings, and a test every change must pass.

**Slides:** [ToneBench (PDF, 47 slides)](tonebench-slides.pdf)

**Skill:** [`llm-judge-benchmark`](../../skills/llm-judge-benchmark/): build a benchmark for your own task and measure your judges against your own ratings, with a small script (`scripts/judge_check.py`) for agreement, repeatability, score spikes and lab bias.

**The benchmark:** [benchmark.towardsai.com](https://benchmark.towardsai.com), with the full methodology.

## Building your own eval? What I'd do first

1. Rate a few dozen outputs by hand first, on the categories your judge will score.
2. Put your own best work at the top of the scale, and check that it lands there.
3. Prioritize code scoring where you can: length, banned phrases, format.
4. Generate several times, and look at the spread.
5. Score the same output multiple times before you trust a judge.
6. Use judges from different labs, and keep each one off its own lab.
7. Pin every model. A new judge is a new benchmark.
8. Run and iterate on a small pilot before you pay for the full run.
