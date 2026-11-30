"""Check an LLM judge against your own ratings. Python 3, no dependencies.

Input: a CSV with one row per (item, rater) score. Columns:
  item     id of the output being scored (same id across raters)
  rater    "human" (or several human names) or a judge name, e.g. "opus", "opus#2" for a second run
  score    a number (1-5, 0-100, ...)
  lab      optional: the lab that made the output ("anthropic", "openai", ...)

Usage:
  python judge_check.py scores.csv
  python judge_check.py scores.csv --human human --judge-lab opus=anthropic,astra=openai

Prints, for each judge: Spearman agreement with the human ratings (rankings, not raw scores),
repeatability when a second run "<judge>#2" exists, the most frequent scores (a spike means the
judge copies numbers from your rubric), and, with --judge-lab, its average on its own lab's
outputs minus its average on the others (its lab bias).
"""
import csv, sys, collections, argparse


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    r = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1  # average rank for ties
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 3:
        return float("nan")
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--human", default="human", help="rater name(s) for people, comma separated")
    ap.add_argument("--judge-lab", default="", help="judge=lab pairs, comma separated")
    a = ap.parse_args()
    humans = set(a.human.split(","))
    judge_lab = dict(p.split("=") for p in a.judge_lab.split(",") if "=" in p)

    scores = collections.defaultdict(dict)  # rater -> item -> score
    lab_of = {}
    with open(a.csv, newline="") as f:
        for row in csv.DictReader(f):
            scores[row["rater"]][row["item"]] = float(row["score"])
            if row.get("lab"):
                lab_of[row["item"]] = row["lab"]

    human = collections.defaultdict(list)
    for h in humans:
        for item, s in scores.get(h, {}).items():
            human[item].append(s)
    human = {i: sum(v) / len(v) for i, v in human.items()}
    if not human:
        sys.exit("No human ratings found (use --human to name the raters).")

    for judge in sorted(r for r in scores if r not in humans and "#" not in r):
        js = scores[judge]
        common = [i for i in human if i in js]
        print(f"\n{judge}  ({len(common)} items rated by both)")
        print(f"  agreement with people (Spearman): {spearman([human[i] for i in common], [js[i] for i in common]):.2f}")
        second = scores.get(judge + "#2")
        if second:
            both = [i for i in js if i in second]
            print(f"  same judge, two runs (Spearman): {spearman([js[i] for i in both], [second[i] for i in both]):.2f}"
                  f"  mean absolute gap: {sum(abs(js[i] - second[i]) for i in both) / len(both):.2f}")
        top = collections.Counter(js.values()).most_common(3)
        print("  most frequent scores: " + ", ".join(f"{s:g} ×{n}" for s, n in top)
              + ("   <- spike: check your rubric for example numbers" if top and max(js.values()) - min(js.values()) > 10 and top[0][1] > max(3, len(js) * 0.15) else ""))
        lab = judge_lab.get(judge)
        if lab and lab_of:
            own = [s for i, s in js.items() if lab_of.get(i) == lab]
            other = [s for i, s in js.items() if lab_of.get(i) and lab_of.get(i) != lab]
            if own and other:
                print(f"  own lab ({lab}) minus others: {sum(own) / len(own) - sum(other) / len(other):+.2f}")


if __name__ == "__main__":
    main()
