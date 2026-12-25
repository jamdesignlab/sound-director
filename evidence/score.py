"""Recount detected contacts and blinded preferences using Python 3.10+."""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ARMS = ("raw", "skill", "independent")
DECISIONS = ("skill", "standard", "tie", "missing")


def counts(targets, peaks, window, inclusive=False):
    """Match earliest feasible sorted times one to one, maximizing the match count."""
    for values in (targets, peaks):
        if values != sorted(values) or any(t < 0 or not math.isfinite(t) for t in values):
            raise ValueError("Expected sorted, finite, nonnegative times")
    left = right = found = 0
    while left < len(targets) and right < len(peaks):
        delta = peaks[right] - targets[left]
        if abs(delta) < window or (inclusive and abs(delta) == window):
            left += 1
            right += 1
            found += 1
        elif delta < 0:
            right += 1
        else:
            left += 1
    return Counter(tp=found, fp=len(peaks) - found, fn=len(targets) - found)


def metrics(c):
    tp, fp, fn = c["tp"], c["fp"], c["fn"]
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0
    return precision, recall, f1


def timing():
    rows = json.loads((HERE / "timing.json").read_text())
    schedules, takes = {}, set()
    for row in rows:
        key = row["material"], row["take"]
        if key in takes or row["targets"] != schedules.setdefault(key[0], row["targets"]):
            raise ValueError("Duplicate take or changed targets")
        takes.add(key)
    if takes != {(m, k) for m in schedules for k in range(1, 4)}:
        raise ValueError("Missing performance")
    print(f"{len(rows)} takes, {len(schedules)} materials, "
          f"{sum(map(len, schedules.values()))} distinct marks")
    print("Detector  ms  Edit            TP   FP   FN      Prec   Recall       F1")
    for detector, ms in (("primary", 50), ("primary", 100), ("primary", 300), ("flux", 50)):
        for arm in ARMS:
            c = Counter()
            for r in rows:
                c.update(counts(r["targets"], r[detector][arm], ms / 1000, detector == "flux"))
            p, r, f = metrics(c)
            print(f"{detector:8} {ms:3}  {arm:12} {c['tp']:4} {c['fp']:4} {c['fn']:4}"
                  f"  {p:8.1%} {r:8.1%} {f:8.1%}")


def majority(c):
    n = sum(c.values())
    for answer in ("skill", "standard", "tie"):
        if c[answer] * 2 > n:
            return answer
    return "missing" if c["missing"] else "split"


def sign_p(w, l):
    """Exact two-sided binomial sign test. Nondecisions excluded by caller."""
    n = w + l
    if n == 0:
        return "n/a"
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2**n)
    return f"{p:.4f}"


def listening():
    groups = defaultdict(lambda: defaultdict(dict))
    with (HERE / "listening.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            results = groups[row["study"], row["question"]][row["film"]]
            c = Counter({k: int(row[k]) for k in DECISIONS})
            n = int(row["attempt"])
            if n in results or min(c.values()) < 0 or sum(c.values()) not in (3, 4):
                raise ValueError("Check comparison record")
            results[n] = c
    print("\nFilm decisions. The p column uses decisive films only.")
    print("Study       Question  Skill   Standard   Tie   Split   Missing       p")
    for (name, question), films in groups.items():
        result = Counter()
        for attempts in films.values():
            if set(attempts) != {1, 2, 3}:
                raise ValueError("Missing comparison row")
            result[majority(Counter(majority(c) for c in attempts.values()))] += 1
        print(f"{name:11} {question:8} {result['skill']:6} {result['standard']:10} "
              f"{result['tie']:5} {result['split']:7} {result['missing']:9} "
              f"{sign_p(result['skill'], result['standard']):>7}")


def deliveries():
    path = HERE / "candidate-production.csv"
    if not path.exists():
        return
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    print("\nCandidate production")
    for arm in ("with", "without"):
        assigned = [r for r in rows if r["arm"] == arm]
        done = sum(int(r["submitted"]) for r in assigned)
        calls = sum(int(r["generation_requests"]) for r in assigned)
        print(f"{arm:8} {done}/{len(assigned)} exports, {calls} Sound requests")


def recovery():
    with (HERE / "recovery.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    print("\nExact-reference recognition")
    for fmt in sorted({row["format"] for row in rows}):
        c = Counter()
        gains = defaultdict(list)
        for row in rows:
            if row["format"] != fmt:
                continue
            if row["condition"] not in {"matched", "absent_voice", "different_take"}:
                raise ValueError("Unknown reference condition")
            if row["accepted"] not in {"0", "1"}:
                raise ValueError("Expected a binary decision")
            match = row["condition"] == "matched"
            accepted = row["accepted"] == "1"
            c[("t" if match == accepted else "f") + ("p" if accepted else "n")] += 1
            if match:
                gains[row["target"]].append(float(row["gain_si_sdr_db"]))
        p, r, f1 = metrics(c)
        print(f"{fmt.upper()}  TP {c['tp']}  FP {c['fp']}  FN {c['fn']}  TN {c['tn']}  "
              f"precision {p:.1%}  recall {r:.1%}  F1 {f1:.1%}")
        for target, values in sorted(gains.items()):
            print(f"  {target:8} median SI-SDR improvement {median(values):.3f} dB")


if __name__ == "__main__":
    timing()
    listening()
    deliveries()
    recovery()
