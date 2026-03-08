"""
Signet daemon status poller.
Fetches health, memory stats, and pipeline status from localhost:3850.
Also checks GitHub repo CI status via gh CLI.
"""

import json
import subprocess
import urllib.request
import urllib.error
from dataclasses import dataclass
from typing import Optional

DAEMON_URL = "http://localhost:3850"


@dataclass
class SignetStatus:
    """Aggregated status from the Signet daemon."""
    healthy: bool = False
    daemon_running: bool = False
    memory_count: int = 0
    active_sessions: int = 0
    pipeline_status: str = "unknown"  # idle, running, error
    git_synced: bool = False
    error_message: Optional[str] = None


def _get(path: str, timeout: float = 5.0) -> Optional[dict]:
    """GET a JSON endpoint from the daemon."""
    try:
        url = f"{DAEMON_URL}{path}"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
            json.JSONDecodeError, OSError):
        return None


def poll() -> SignetStatus:
    """Poll the Signet daemon for current status."""
    status = SignetStatus()

    # Health check
    health = _get("/health")
    if health is None:
        status.error_message = "Daemon not responding"
        return status

    status.daemon_running = True
    status.healthy = health.get("status") in ("ok", "healthy")

    # Memory stats
    memories = _get("/api/memories")
    if memories and isinstance(memories, dict):
        stats = memories.get("stats", {})
        status.memory_count = stats.get("total", len(memories.get("memories", [])))
    elif memories and isinstance(memories, list):
        status.memory_count = len(memories)

    # Full status
    full_status = _get("/api/status")
    if full_status:
        status.active_sessions = full_status.get("activeSessions", 0)

        pipeline = full_status.get("pipeline", {})
        if isinstance(pipeline, dict):
            status.pipeline_status = pipeline.get("status", "idle")

        git = full_status.get("git", {})
        if isinstance(git, dict):
            status.git_synced = git.get("synced", False)

    return status


def check_signet_update() -> Optional[str]:
    """
    Check if a Signet update is available.
    Returns the new version string if available, None if up-to-date or error.
    """
    try:
        result = subprocess.run(
            ["signet", "update", "check", "--force"],
            capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        if "Update available" in output:
            # Parse version from "Update available: v0.44.0"
            for line in output.split("\n"):
                if "Update available" in line:
                    parts = line.strip().split()
                    return parts[-1] if parts else "new version"
            return "new version"
        return None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def apply_signet_update() -> bool:
    """Run signet update install and daemon restart. Returns True on success."""
    try:
        result = subprocess.run(
            ["signet", "update", "install"],
            capture_output=True, text=True, timeout=300  # 5 min max
        )
        if result.returncode != 0:
            print(f"  signet update install failed: {result.stderr[:200]}")
            return False

        result = subprocess.run(
            ["signet", "daemon", "restart"],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode != 0:
            print(f"  signet daemon restart failed: {result.stderr[:200]}")
            return False

        return True
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"  signet update failed: {e}")
        return False


def poll_repo_health(repo: str = "Signet-AI/signetai") -> Optional[bool]:
    """
    Check if main branch CI checks are passing via GitHub Actions.
    Returns True (passing), False (failing), or None (pending/unknown).
    """
    try:
        result = subprocess.run(
            ["gh", "api",
             f"repos/{repo}/actions/runs?branch=main&per_page=1",
             "--jq", ".workflow_runs[0].conclusion // .workflow_runs[0].status"],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode != 0:
            return None
        conclusion = result.stdout.strip()
        if conclusion == "success":
            return True
        elif conclusion in ("failure", "cancelled", "timed_out"):
            return False
        else:
            return None  # in_progress, queued, or empty
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
