#!/usr/bin/env python3
"""
Greptile comment watcher for SignetPanel.
Polls a GitHub PR for new Greptile review comments, triggers Claude Code
to fix them, and pushes the fix. Never merges. Never acts without new comments.

Usage:
    python greptile_watcher.py --repo Signet-AI/signetai --pr 157
    python greptile_watcher.py --repo Signet-AI/signetai --pr 157 --poll 120
"""

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

import config  # loads config.env into os.environ


@dataclass
class GreptileComment:
    """A single Greptile review comment."""
    id: int
    path: str
    line: Optional[int]
    body: str
    created_at: str
    url: str


@dataclass
class WatcherState:
    """Tracks what we've already processed."""
    last_seen_comment_id: int = 0
    processed_ids: set[int] = field(default_factory=set)
    fixes_pushed: int = 0


def gh_api(endpoint: str) -> Optional[list | dict]:
    """Call GitHub API via gh CLI."""
    try:
        result = subprocess.run(
            ["gh", "api", endpoint, "--paginate"],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            print(f"  gh api error: {result.stderr.strip()}")
            return None
        return json.loads(result.stdout)
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError) as e:
        print(f"  gh api failed: {e}")
        return None


def fetch_greptile_comments(repo: str, pr: int) -> list[GreptileComment]:
    """Fetch all Greptile review comments on a PR."""
    data = gh_api(f"repos/{repo}/pulls/{pr}/comments")
    if not data or not isinstance(data, list):
        return []

    comments = []
    for c in data:
        user = c.get("user", {}).get("login", "")
        if user != "greptile-apps[bot]":
            continue

        comments.append(GreptileComment(
            id=c["id"],
            path=c.get("path", ""),
            line=c.get("line") or c.get("original_line"),
            body=c.get("body", ""),
            created_at=c.get("created_at", ""),
            url=c.get("html_url", ""),
        ))

    return comments


def find_new_comments(
    comments: list[GreptileComment],
    state: WatcherState,
) -> list[GreptileComment]:
    """Filter to only comments we haven't processed yet."""
    return [c for c in comments if c.id not in state.processed_ids]


def build_fix_prompt(comments: list[GreptileComment], repo: str, pr: int) -> str:
    """Build the prompt for Claude Code to fix the issues."""
    parts = [
        f"Review and fix the following Greptile comments on PR #{pr} in {repo}.",
        "For each comment, read the referenced file, understand the issue, and apply the fix.",
        "After fixing all issues, commit with a descriptive message and push to the PR branch.",
        "",
        "IMPORTANT RULES:",
        "- NEVER merge the PR or close it",
        "- NEVER modify files that aren't mentioned in the comments",
        "- Run svelte-check --threshold error after changes to verify no errors",
        "- If a comment is already fixed in the current code, skip it",
        "- Only push if you actually made changes",
        "",
        f"The repo is at {os.environ.get('SIGNET_REPO_PATH', os.path.expanduser('~/signetai'))}",
        "",
        "--- GREPTILE COMMENTS TO FIX ---",
        "",
    ]

    for i, c in enumerate(comments, 1):
        parts.append(f"### Comment {i}")
        parts.append(f"File: {c.path}:{c.line}")
        parts.append(f"URL: {c.url}")
        parts.append(c.body)
        parts.append("")

    return "\n".join(parts)


def run_claude_fix(prompt: str) -> bool:
    """
    Invoke Claude Code to fix the issues.
    Returns True if Claude ran successfully.
    """
    print("  Launching Claude Code to fix issues...")

    try:
        result = subprocess.run(
            [
                "claude", "--print",
                "--allowedTools", "Read,Edit,Write,Bash,Grep,Glob",
                "-p", prompt,
            ],
            capture_output=True, text=True,
            timeout=300,  # 5 minute max
            cwd=os.environ.get("SIGNET_REPO_PATH", os.path.expanduser("~/signetai")),
        )

        if result.returncode == 0:
            print("  Claude Code completed successfully.")
            # Print last few lines of output
            lines = result.stdout.strip().split("\n")
            for line in lines[-5:]:
                print(f"    {line}")
            return True
        else:
            print(f"  Claude Code failed (exit {result.returncode})")
            if result.stderr:
                print(f"    {result.stderr[:200]}")
            return False

    except subprocess.TimeoutExpired:
        print("  Claude Code timed out (5 min limit)")
        return False
    except FileNotFoundError:
        print("  'claude' command not found. Is Claude Code installed?")
        return False


def reply_to_comment(repo: str, pr: int, comment_id: int, message: str) -> None:
    """Reply to a PR comment to acknowledge the fix."""
    try:
        subprocess.run(
            [
                "gh", "api",
                f"repos/{repo}/pulls/{pr}/comments/{comment_id}/replies",
                "-f", f"body={message}",
            ],
            capture_output=True, text=True, timeout=15
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass  # Non-critical


GITHUB_USER = os.environ.get("GITHUB_USER", "")


def fetch_open_prs(repo: str) -> list[dict]:
    """Fetch open PRs authored by GITHUB_USER only."""
    data = gh_api(f"repos/{repo}/pulls?state=open")
    if not data or not isinstance(data, list):
        return []
    return [
        {"number": pr["number"], "title": pr["title"], "branch": pr["head"]["ref"]}
        for pr in data
        if pr.get("user", {}).get("login") == GITHUB_USER
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Watch for Greptile comments and auto-fix via Claude Code"
    )
    parser.add_argument("--repo", default="Signet-AI/signetai", help="GitHub repo (default: Signet-AI/signetai)")
    parser.add_argument("--pr", type=int, default=0, help="PR number (0 = auto-detect all open PRs)")
    parser.add_argument(
        "--poll", type=int, default=1800,
        help="Poll interval in seconds (default: 1800)"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Detect comments but don't run Claude or push fixes"
    )
    args = parser.parse_args()

    if not GITHUB_USER:
        print("ERROR: GITHUB_USER not set.")
        print("Run ./setup.command or add GITHUB_USER to config.env")
        sys.exit(1)

    print("=" * 50)
    print(f"  Greptile Watcher")
    print(f"  Repo: {args.repo}")
    print(f"  User: {GITHUB_USER}")
    if args.pr:
        print(f"  PR: #{args.pr}")
    else:
        print(f"  Mode: Auto-detect all open PRs")
    print(f"  Poll interval: {args.poll}s")
    if args.dry_run:
        print("  MODE: Dry run (no fixes will be applied)")
    print("=" * 50)

    # Per-PR state tracking
    pr_states: dict[int, WatcherState] = {}

    def get_state(pr_num: int) -> WatcherState:
        if pr_num not in pr_states:
            pr_states[pr_num] = WatcherState()
        return pr_states[pr_num]

    def get_pr_list() -> list[int]:
        if args.pr:
            return [args.pr]
        prs = fetch_open_prs(args.repo)
        if prs:
            for pr in prs:
                print(f"    PR #{pr['number']}: {pr['title']} ({pr['branch']})")
        return [pr["number"] for pr in prs]

    # Initial scan — mark all existing comments as seen across all PRs
    print("\nInitial scan — marking existing comments as processed...")
    pr_numbers = get_pr_list()
    for pr_num in pr_numbers:
        existing = fetch_greptile_comments(args.repo, pr_num)
        state = get_state(pr_num)
        for c in existing:
            state.processed_ids.add(c.id)
        if existing:
            print(f"  PR #{pr_num}: {len(existing)} Greptile comments (marked as seen)")

    print(f"\nWatching for NEW comments. Poll every {args.poll}s.")
    print("Press Ctrl+C to stop.\n")

    while True:
        try:
            time.sleep(args.poll)
        except KeyboardInterrupt:
            total = sum(s.fixes_pushed for s in pr_states.values())
            print(f"\nStopping watcher. Total fixes pushed: {total}")
            break

        now = datetime.now().strftime("%H:%M:%S")
        print(f"[{now}] Checking for new Greptile comments...")

        # Re-detect open PRs each cycle
        pr_numbers = get_pr_list()
        if not pr_numbers:
            print("  No open PRs found.")
            continue

        found_any = False
        for pr_num in pr_numbers:
            all_comments = fetch_greptile_comments(args.repo, pr_num)
            state = get_state(pr_num)
            new_comments = find_new_comments(all_comments, state)

            if not new_comments:
                continue

            found_any = True
            print(f"  🦎 PR #{pr_num}: {len(new_comments)} new Greptile comment(s)!")
            for c in new_comments:
                print(f"    - {c.path}:{c.line}")

            if args.dry_run:
                print("  [DRY RUN] Would fix these but --dry-run is set.")
                for c in new_comments:
                    state.processed_ids.add(c.id)
                continue

            # Build prompt and run Claude
            prompt = build_fix_prompt(new_comments, args.repo, pr_num)
            success = run_claude_fix(prompt)

            # Mark as processed regardless of outcome (don't retry forever)
            for c in new_comments:
                state.processed_ids.add(c.id)

            if success:
                state.fixes_pushed += 1
                print(f"  ✅ PR #{pr_num}: Fix pushed! (total: {state.fixes_pushed})")

                for c in new_comments:
                    reply_to_comment(
                        args.repo, pr_num, c.id,
                        "Automated fix applied in latest commit."
                    )
            else:
                print(f"  ❌ PR #{pr_num}: Fix failed. Comments marked as seen.")

        if not found_any:
            print("  No new comments across any PRs. Chillin. 🧞‍♂️")

        print()


if __name__ == "__main__":
    main()
