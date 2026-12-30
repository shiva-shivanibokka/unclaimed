"""Shared by review-debt.py and record-review.py. The single definition of what
counts as reviewable source and how its state is fingerprinted.

Both scripts import this rather than each carrying a copy of the list, because a
second copy is exactly the drift this whole mechanism exists to prevent.
"""

import hashlib
import os
import subprocess

# Source whose change warrants a review. Docs, plans and eval transcripts are
# deliberately out: they are not logic, and nagging about them trains you to
# ignore the hook, which is the one failure it cannot recover from.
TRACKED = ("engine/", "mcp-server/src/", "simulator/simulator/", "dictionary/", "eval/")
SKIP_SUFFIXES = (".md", ".lock", ".log")


def project_root():
    # The fallback is for running these hooks by hand; os.getcwd() made that
    # silently wrong from any other directory. See dictionary-guard.py.
    return os.environ.get("CLAUDE_PROJECT_DIR") or os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )


def verified_path(root=None):
    return os.path.join(root or project_root(), ".claude", "review-verified")


def fingerprint(root=None):
    """Hash the tracked source as it stands, committed or not.

    Returns None if git is unavailable or fails: the hook must never block
    because its own check broke.
    """
    root = root or project_root()
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-s", "--", *TRACKED],
            cwd=root, capture_output=True, text=True, timeout=20, check=True,
        ).stdout
        dirty = subprocess.run(
            ["git", "diff", "--", *TRACKED],
            cwd=root, capture_output=True, text=True, timeout=20, check=True,
        ).stdout
    except (subprocess.SubprocessError, OSError):
        return None
    keep = [line for line in listed.splitlines() if not line.endswith(SKIP_SUFFIXES)]
    blob = "\n".join(keep) + dirty
    return hashlib.sha256(blob.encode("utf-8", "replace")).hexdigest()
