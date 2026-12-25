# SPDX-License-Identifier: Apache-2.0
"""Local storage shared by the WP1 operator and the opted-in runner."""

from __future__ import annotations

import fcntl
import json
import os
import stat
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

NAMES = ("omlx", "pmqtu")
PARTIAL = "partial.xml"
# An opted-in session can run pytest on a Python without datetime.UTC.
UTC = timezone(timedelta(0))


def private(path: Path) -> Path:
    """Require a real, owner-only directory, not a redirected report location."""
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
    ):
        raise PermissionError("unsafe collection directory")
    return path


def repository(checkout: Path) -> Path | None:
    """Return the Git directory a main checkout shares with its linked worktrees.

    A worktree counts only when Git's record points back to it, so clones, submodules
    and copied folders never join another repository's window.
    """
    marker = checkout / ".git"
    if marker.is_dir():
        return marker.resolve()
    try:
        link = marker.read_text().removeprefix("gitdir:").strip()
        record = (checkout / link).resolve()
        back = (record / (record / "gitdir").read_text().strip()).resolve()
    except (OSError, ValueError):
        return None
    if record.parent.name != "worktrees" or back != marker.resolve():
        return None
    return record.parent.parent


def windows() -> Path:
    """Return the operator's private window store."""
    # Not Path.home(): a suite may redirect it to isolate its tests from the real home.
    home = Path(os.path.expanduser("~"))
    return private(private(home / "omlx-screen") / "windows")


@contextmanager
def locked(store: Path):
    """Serialize short store transactions, never the intervening test run."""
    with (store / ".lock").open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            # Closing alone keeps the lock while a child forked meanwhile lives.
            fcntl.flock(stream, fcntl.LOCK_UN)


def validate_limits(start, end, delete):
    """Bound capture and evidence retention separately."""
    if (
        not start < end < delete
        or end - start > timedelta(days=14)
        or delete - start > timedelta(days=30)
    ):
        raise ValueError("invalid window")


def publish(path: Path, data: bytes) -> None:
    """Publish a complete owner-only file in one rename."""
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
    os.replace(stream.name, path)


def claim(run: Path):
    """Open and lock a run's partial report; refuse while its process lives."""
    flags = os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW
    descriptor = os.open(run / PARTIAL, flags, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(descriptor)
        raise
    # A buffer has a lock that a child forked during a write could never take.
    return os.fdopen(descriptor, "a+b", buffering=0)


def policy(folder: Path) -> dict:
    """Read the fixed limits for one named checkout."""
    path = private(folder) / "window.json"
    if path.is_symlink():
        raise PermissionError("redirected window")
    data = json.loads(path.read_bytes())
    start, end, delete = (
        datetime.fromisoformat(data[key]) for key in ("start", "end", "delete")
    )
    validate_limits(start, end, delete)
    if not data["window"].startswith(folder.name + "-"):
        raise ValueError("wrong window")
    return data


def phase(data: dict, now: datetime) -> str:
    """Use a half-open collection interval with an independent deletion deadline."""
    for key, state in (("start", "scheduled"), ("end", "active"), ("delete", "closed")):
        if now.astimezone(UTC) < datetime.fromisoformat(data[key]):
            return state
    return "expired"
