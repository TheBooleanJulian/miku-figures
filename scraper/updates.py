#!/usr/bin/env python3
"""
Daily update log: which figures each scrape added (public/updates.json).
=========================================================================
The workflow copies figures.json before the scrapers run; this compares that copy
with the result and records the new figures under the run's date (SGT):

    public/updates.json = [
        {"date": "2026-12-07", "run_at": "2026-12-06T19:58:00+00:00",
         "added": ["TC123", "HLJ456", ...]},   # figure ids
        ...                                   # newest first, MAX_DAYS days
    ]

A figure counts as new only when its id, its JAN and its name were all absent
before, so a figure changing hands between sources (an HLJ row replacing a ToyCoin
one, ...) is not reported again. A second run on the same date adds to that date's
entry. Days that added nothing are not recorded. Only ids are stored: the site
shows each figure from figures.json and hides ids that a later run dropped (goods
the classifier now rejects). Standard library only.

Usage:
    python updates.py BEFORE.json      # after a scrape (CI)
    python updates.py --backfill [REV] # rebuild from the git history of figures.json
                                       # (REV defaults to HEAD; the bot commits data to main)
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIGURES_FILE = ROOT / "public" / "figures.json"
UPDATES_FILE = ROOT / "public" / "updates.json"
MAX_DAYS = 90
SGT = timezone(timedelta(hours=8))


def _norm(name: str) -> str:
    return " ".join((name or "").lower().split())


def added(before: list[dict], after: list[dict]) -> list[str]:
    ids = {f.get("id") for f in before}
    codes = {f["barcode"] for f in before if f.get("barcode")}
    names = {_norm(f.get("name")) for f in before}
    return [f["id"] for f in after
            if f.get("id") not in ids and not (f.get("barcode") and f["barcode"] in codes)
            and _norm(f.get("name")) not in names]


def record(log: list[dict], run_at: datetime, new: list[str]) -> list[dict]:
    """`log` with `new` added under run_at's SGT date (newest first, MAX_DAYS kept)."""
    if not new:
        return log
    day = run_at.astimezone(SGT).date().isoformat()
    entry = next((e for e in log if e["date"] == day), None)
    if entry is None:
        entry = {"date": day, "run_at": None, "added": []}
        log = [entry, *log]
    seen = set(entry["added"])
    entry["added"] += [i for i in new if i not in seen]
    entry["run_at"] = run_at.astimezone(timezone.utc).isoformat(timespec="seconds")
    log.sort(key=lambda e: e["date"], reverse=True)
    return log[:MAX_DAYS]


def load_log() -> list[dict]:
    try:
        return json.loads(UPDATES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def save_log(log: list[dict]) -> None:
    # One line per day, so each day's diff in git is one line
    days = ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in log)
    UPDATES_FILE.write_text(f"[\n{days}\n]\n" if log else "[]\n", encoding="utf-8")


def backfill(rev: str = "HEAD") -> list[dict]:
    """Rebuild the log from every commit on `rev` that changed figures.json, oldest first."""
    rel = FIGURES_FILE.relative_to(ROOT).as_posix()
    lines = subprocess.run(["git", "log", "--reverse", "--format=%H %cI", rev, "--", rel],
                           cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    log: list[dict] = []
    before = None
    for line in filter(None, lines):
        sha, when = line.split(" ", 1)
        try:
            after = json.loads(subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=ROOT,
                                              capture_output=True, check=True).stdout.decode("utf-8"))
        except (subprocess.CalledProcessError, ValueError):
            continue
        if before is not None:
            log = record(log, datetime.fromisoformat(when), added(before, after))
        before = after
    return log


def main(argv: list[str]) -> int:
    if argv[:1] == ["--backfill"]:
        log = backfill(argv[1] if len(argv) > 1 else "HEAD")
    elif len(argv) == 1:
        before_file = Path(argv[0])
        if not before_file.exists():
            print(f"No snapshot at {before_file}; nothing to compare.")
            return 0
        before = json.loads(before_file.read_text(encoding="utf-8"))
        after = json.loads(FIGURES_FILE.read_text(encoding="utf-8"))
        new = added(before, after)
        log = record(load_log(), datetime.now(timezone.utc), new)
        print(f"{len(new)} new figures this run.")
    else:
        print(__doc__)
        return 2
    save_log(log)
    print(f"updates.json: {len(log)} days, {sum(len(e['added']) for e in log)} figures.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
