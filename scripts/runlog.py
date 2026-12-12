"""Public compute log: one entry per run in results/runs.json.

Each entry says what ran, where, how long it took, how many AI tokens it used
and what it cost, so funders can see where the compute goes.
Set these environment variables to describe a run:
  GENESIS_RUN_BY      who ran it, e.g. "GitHub Actions" or a contributor's GitHub name
  GENESIS_AI_TOKENS   AI tokens the run used, if any (plain simulation uses none)
  GENESIS_COST_USD    what the run cost, if known
"""
import json, os, pathlib, subprocess, time, datetime

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOG = ROOT / "results" / "runs.json"


class Timer:
    def __init__(self):
        self.t0 = time.time()

    def seconds(self):
        return round(time.time() - self.t0, 1)


def _commit():
    sha = os.environ.get("GITHUB_SHA")
    if sha:
        return sha[:7]
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip() or None
    except OSError:
        return None


def _where():
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return "GitHub Actions (free for public repositories)"
    return os.environ.get("GENESIS_RUN_BY") or "local computer"


def _num(name):
    v = os.environ.get(name)
    try:
        return float(v) if v not in (None, "") else None
    except ValueError:
        return None


def log_run(what, seconds, result, ai_tokens=None, cost_usd=None):
    runs = json.loads(LOG.read_text()) if LOG.exists() else []
    on_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    tokens = ai_tokens if ai_tokens is not None else _num("GENESIS_AI_TOKENS")
    cost = cost_usd if cost_usd is not None else _num("GENESIS_COST_USD")
    runs.insert(0, {
        "when": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "what": what,
        "where": _where(),
        "by": os.environ.get("GENESIS_RUN_BY") or ("GitHub Actions" if on_actions else None),
        "commit": _commit(),
        "run_url": (f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
                    if on_actions and os.environ.get("GITHUB_RUN_ID") else None),
        "seconds": seconds,
        "ai_tokens": int(tokens) if tokens is not None else 0,
        "cost_usd": cost if cost is not None else (0.0 if on_actions else None),
        "result": result,
    })
    LOG.write_text(json.dumps(runs[:200], indent=2))
