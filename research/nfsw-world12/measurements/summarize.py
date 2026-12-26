#!/usr/bin/env python3
"""Read one complete World 12 log. Print aggregate counters only."""
import re
import sys
from collections import Counter

FIELDS = {
    "frame": "n meanUs within60 over20 over33 over50 aaType bbSamples",
    "dispatch12": "n calls samples rawUs clockUs",
    "draw9": "frames enabled errors candidates grouped packets peak",
    "vb11": "frames enabled errors locks reused saved",
    "arm12": "frames enabled errors checks hits",
}
ROW = re.compile(r"^\[nfsw-(frame|dispatch12|draw9|vb11|arm12)\] (?:native )?(?:n|frames)=")
PAIR = re.compile(r"\b(\w+)=(\d+)\b")


def check(ok):
    if not ok:
        raise ValueError


def summarize(lines):
    rows = {k: [] for k in FIELDS}
    builds = starts = 0
    for line in lines:
        builds += line.startswith("Build: Madeira World 0.2.225 Rev 12 ")
        starts += line.startswith("[nfsw-10] ")
        match = ROW.match(line)
        if match:
            name = match[1]
            values = {k: int(v) for k, v in PAIR.findall(line)}
            row = {k: values[k] for k in FIELDS[name].split()}
            if name == "frame":
                check(" bb=1720x1200 " in line and row["aaType"] == row["bbSamples"] == 2)
                check(0 < row["n"] <= 120 and row["meanUs"] > 0)
                check(row["within60"] + row["over20"] <= row["n"])
                check(row["over50"] <= row["over33"] <= row["over20"])
            elif name == "dispatch12":
                check(0 < row["samples"] <= row["calls"])
            else:
                check(row["frames"] == 120 and row["enabled"] == 1)
                if name == "draw9":
                    check(row["packets"] <= row["grouped"] <= row["candidates"])
                    check(row["peak"] <= 8 and row["grouped"] <= 8 * row["packets"])
                if name == "vb11":
                    check(row["reused"] <= row["locks"] and row["saved"] == 2 * row["reused"])
                if name == "arm12":
                    check(row["hits"] <= row["checks"])
            rows[name].append(row)

    check(builds == starts == 1 and all(rows.values()))
    check([x["n"] for x in rows["frame"]] == [x["n"] for x in rows["dispatch12"]])
    counters = ("draw9", "vb11", "arm12")
    check(len({len(rows[k]) for k in counters}) == 1)
    totals = {k: sum(map(Counter, group), Counter()) for k, group in rows.items()}
    f, p = totals["frame"], totals["dispatch12"]
    d, v, a = (totals[k] for k in counters)
    n, m = f["n"], d["frames"]
    check(d["packets"] and v["locks"] and a["checks"])
    us = sum(x["n"] * x["meanUs"] for x in rows["frame"])
    fast = sum(x["meanUs"] * 60 <= 1_000_000 for x in rows["frame"])
    dispatch = max(0, p["rawUs"] - p["clockUs"]) * p["calls"] / p["samples"] / n / 1000
    print(f'{len(rows["frame"])} timing windows, {n:,} intervals, ~{us/1e6:.2f} s')
    print(f'{n*1e6/us:.2f} FPS, {us/n/1000:.2f} ms, {fast} windows averaging at least 60 FPS')
    for key in ("within60", "over20", "over33", "over50"):
        print(f'{key} {f[key]:,} ({f[key]/n:.2%})')
    print(f'Packet samples {p["samples"]:,}/{p["calls"]:,}, estimated {dispatch:.2f} ms/interval')
    print(f'{len(rows["draw9"])} counter windows, {m:,} frames')
    print(f'Draw9 candidates {d["candidates"]:,}, grouped {d["grouped"]:,}, packets {d["packets"]:,}')
    print(f'{d["grouped"]/m:.1f} draws in {d["packets"]/m:.1f} packets/frame, '
          f'{d["grouped"]/d["packets"]:.2f} draws/packet, '
          f'{d["grouped"]-d["packets"]:,} fewer trips vs one per grouped draw')
    print(f'VB11 reused {v["reused"]:,}/{v["locks"]:,}, avoided {v["saved"]:,} calls')
    print(f'ARM12 duplicates {a["hits"]:,}/{a["checks"]:,} ({a["hits"]/a["checks"]:.2%})')
    for k in counters:
        print(f'{k} peak cumulative errors {max(r["errors"] for r in rows[k])}')


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 summarize.py LOG")
    try:
        with open(sys.argv[1], encoding="utf-8-sig", errors="replace") as log:
            summarize(log)
    except (OSError, ValueError, KeyError):
        sys.exit("Expected one readable World 12 session with complete, consistent 1720x1200 2x MSAA counters.")
