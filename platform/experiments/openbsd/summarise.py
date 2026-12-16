"""Print comparison tables from compile-trials.sh, without serial output."""
import hashlib
import json
from pathlib import Path
from statistics import median
import sys


def metrics(result):
    if result.get("error") or result.get("output") != "Hello, C!":
        raise ValueError("Guest failed, retain the original result")
    source, first = result["source"], result["first"]
    return {
        "shell": result["ready"]["s"],
        "build": first["s"] - source["s"],
        "total": first["s"],
        "repeat": result["again"]["s"] - first["s"],
        "pending": (first["readMs"] - source["readMs"]) / 1000,
        "MiB": first["bytes"] / 2**20,
        "RSS": result["peakRendererKiB"] / 1024,
    }


def comparison(directory):
    arms = {"a": [], "b": []}
    common = None
    plan = hashlib.sha256((directory / "build.json").read_bytes()).hexdigest()
    for i in range(1, 6):
        for arm, rows in arms.items():
            label = f"10{arm}{i}"
            raw = json.loads((directory / (label + ".out")).read_text())
            settings = (raw["diskPin"], raw["browser"], raw.get("jit"), raw.get("prefetchHash"))
            if common is None:
                common = settings
            if (common != settings or raw["prefetchHash"] != plan or raw["guest"] != "direct" or raw["trial"] != "normal"
                    or raw["sectors"] != (arm == "b") or not raw["compress"] or raw["delay"] != 40
                    or not raw["readAhead"] or not raw["onCompile"] or raw["skipFloppy"]
                    or raw["source"]["chunks"] != raw["ready"]["chunks"]):
                raise ValueError("Unmatched configuration in " + label)
            rows.append(metrics(raw))
    return arms


def summary(arms):
    keys = list(arms["a"][0])
    print("run", *keys)
    for arm, rows in arms.items():
        for i, row in enumerate(rows, 1):
            print(arm + str(i), *(f"{row[k]:.3f}" for k in keys))
        for f in (min, median, max):
            print(arm, f.__name__, *(f"{f(r[k] for r in rows):.3f}" for k in keys))
    print("paired median savings (A minus B)")
    for k in keys:
        diffs = [a[k] - b[k] for a, b in zip(arms["a"], arms["b"])]
        print(k, round(median(diffs), 3), "positive in", sum(d > 0 for d in diffs))


if __name__ == "__main__":
    summary(comparison(Path(sys.argv[1])))
