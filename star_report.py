#!/usr/bin/env python3
"""star-report — track GitHub stars and diff against the last snapshot."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.1.0"
STATE_FILE = ".star-report.json"


def get_token() -> str:
    for name in ("GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(name, "")
        if value:
            return value
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True,
                             text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def fetch_repo(repo: str, token: str, timeout: float,
               retries: int = 2, api_base: str = "https://api.github.com") -> dict:
    last_error = ""
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            f"{api_base}/repos/{repo}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": f"star-report/{VERSION}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace").lower()
            if exc.code == 403 and "rate limit" in detail:
                last_error = "rate limited"
                time.sleep(2 * (attempt + 1))
                continue
            return {"error": exc.code, "message": f"HTTP {exc.code}: {detail[:120]}"}
        except (urllib.error.URLError, OSError) as exc:
            last_error = str(exc)
            time.sleep(1)
    return {"error": "failed", "message": last_error}


def load_state(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_state(path: str, state: dict) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)


def format_delta(delta) -> str:
    if delta is None:
        return "-"
    if delta > 0:
        return f"+{delta}"
    return str(delta)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="star-report",
        description="Track GitHub stars vs the last snapshot.")
    parser.add_argument("repos", nargs="*", help="owner/repo list, or --file")
    parser.add_argument("--file", help="read repos from a file, one per line")
    parser.add_argument("--state", default=STATE_FILE,
                        help=f"snapshot file (default {STATE_FILE})")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    repos: list[str] = list(args.repos)
    if args.file:
        try:
            with open(args.file, encoding="utf-8") as handle:
                repos.extend(line.strip() for line in handle
                              if line.strip() and not line.startswith("#"))
        except OSError as exc:
            print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
            return 1
    repos = list(dict.fromkeys(repos))
    if not repos:
        parser.error("give repos as arguments or with --file")

    token = get_token()
    if not token:
        print("error: no GitHub token (set GH_TOKEN or run gh auth login)",
              file=sys.stderr)
        return 1

    state = load_state(args.state)
    rows = []
    for repo in repos:
        data = fetch_repo(repo, token, args.timeout)
        if "error" in data:
            rows.append({"repo": repo, "stars": "-", "delta": "-",
                         "note": data.get("message", "error")})
            print(f"error for {repo}: {data.get('message')}", file=sys.stderr)
            continue
        stars = data.get("stargazers_count")
        prev = state.get(repo, {}).get("stars")
        delta = stars - prev if isinstance(stars, int) and isinstance(prev, int) else None
        rows.append({"repo": repo, "stars": stars, "delta": delta,
                     "note": f"pushed {str(data.get('pushed_at', ''))[:10]}"})
        state[repo] = {"stars": stars, "checked_at": time.strftime("%Y-%m-%d %H:%M")}

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(f"{'repo':<40} {'stars':>8} {'delta':>8}  note")
        for row in rows:
            print(f"{row['repo']:<40} {str(row['stars']):>8} "
                  f"{format_delta(row['delta']):>8}  {row['note']}")
        print(f"\nsnapshot saved: {args.state}")
    save_state(args.state, state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
