# SPDX-License-Identifier: Apache-2.0
"""Manage opt-in, per-repository WP1 evidence without importing pytest or MLX."""

import argparse
import json
import os
import plistlib
import secrets
import shlex
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from xml.etree.ElementTree import ParseError

from .junit import arrivals_from_junit
from .recovery import POPULATION_FIELDS, impossible
from .screen import (
    MEASURED_SOURCE,
    _field_problems,
    _load_fixtures,
    parse_population,
    run_screen,
)
from .window import (
    NAMES,
    PARTIAL,
    claim,
    locked,
    phase,
    policy,
    private,
    publish,
    repository,
    validate_limits,
    windows,
)

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/fixtures/worker"
LABEL = "local.omlx.wp1-collection"
INPUT_ERRORS = (
    OSError,
    ValueError,
    TypeError,
    LookupError,
    ParseError,
    RecursionError,
    OverflowError,
)


def install() -> None:
    """Freeze the offline scorer, controls and pytest hook outside mutable checkouts."""
    base = Path.home() / "omlx-screen"
    base.mkdir(mode=0o700, exist_ok=True)
    private(base)
    runtime = base / "runtime"
    runtime.mkdir(mode=0o700)
    (base / "windows").mkdir(mode=0o700)
    (base / "plugins").mkdir(mode=0o700)
    sources = ["omlx/worker_triage.py", "omlx/worker_eval/__init__.py"]
    sources.extend(
        f"omlx/worker_eval/{name}.py"
        for name in (
            "bounds",
            "capture",
            "collect",
            "junit",
            "recovery",
            "replay",
            "screen",
            "splits",
            "window",
        )
    )
    sources.extend(
        f"tests/fixtures/worker/{name}.json"
        for name in ("manifest", "oracles", "economics/screen")
    )
    for source in sources:
        target = runtime / source
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, target)
    (base / "plugins/wp1_capture").symlink_to(
        runtime / "omlx/worker_eval", target_is_directory=True
    )
    metadata = base / "plugins/wp1_capture-1.dist-info"
    metadata.mkdir()
    (metadata / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: wp1-capture\nVersion: 1\n"
    )
    (metadata / "entry_points.txt").write_text(
        "[pytest11]\nwp1_capture = wp1_capture.capture\n"
    )
    entry = (
        f"import sys; sys.path.insert(0, {str(runtime)!r}); "
        "from omlx.worker_eval.collect import main; sys.exit(main())"
    )
    command = shlex.join([sys.executable, "-ISB", "-c", entry])
    launcher = base / "wp1"
    with launcher.open("x") as stream:
        stream.write(f'#!/bin/sh\nexec {command} "$@"\n')
    launcher.chmod(0o700)


def _schedule():
    launcher = windows().parent / "wp1"
    path = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        plistlib.dump(
            {
                "Label": LABEL,
                "ProgramArguments": [str(launcher), "sweep"],
                "StartInterval": 900,
                "RunAtLoad": True,
                "ProcessType": "Background",
            },
            stream,
        )
    try:
        subprocess.run(
            ["/bin/launchctl", "bootstrap", f"gui/{os.getuid()}", path], check=True
        )
    except (OSError, subprocess.CalledProcessError):
        path.unlink()
        raise


def open_window(
    name: str, repo: Path, start: datetime, end: datetime, keep: int
) -> None:
    """Approve one repository and a fixed UTC interval; never extend a window."""
    repo = repo.resolve(strict=True)
    base = windows()
    shared = repository(repo)
    if name not in NAMES or shared is None or base.is_relative_to(repo):
        raise ValueError("invalid checkout")
    if start.tzinfo is None or end.tzinfo is None or not 1 <= keep <= 30:
        raise ValueError("invalid limits")
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    delete = start + timedelta(days=keep)
    validate_limits(start, end, delete)
    for other in NAMES:
        if (base / other).exists() and policy(base / other)["repo"] == str(shared):
            raise ValueError("repository already approved")
    fixtures, changed = _load_fixtures(FIXTURES)
    if changed:
        raise ValueError("changed fixtures")
    data = {
        "window": f"{name}-{secrets.token_hex(8)}",
        "repo": str(shared),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "delete": delete.isoformat(),
        "key": secrets.token_hex(32),
        "types": list(fixtures["manifest.json"]["rules"]["exactMatches"]),
    }
    folder = base / name
    folder.mkdir(mode=0o700)
    publish(folder / "window.json", json.dumps(data).encode())


def _usage(folder, data, source, observed):
    raw = source.read_bytes()
    row = parse_population(raw)
    wrong, _ = _field_problems(row)
    if (
        set(row) != {"source", "window", *POPULATION_FIELDS}
        or row["source"] != MEASURED_SOURCE
        or row["window"] != data["window"]
        or wrong
        or impossible(row)
        or (
            observed
            and row["maxCredited"] is not None
            and row["maxCredited"] > observed["abstained"]
        )
    ):
        raise ValueError("invalid usage")
    (folder / "screen.json").unlink(missing_ok=True)
    publish(folder / "population.json", raw)


def _readable(line):
    try:
        arrivals_from_junit(f"<testsuite>{line.decode()}</testsuite>")
    except (ValueError, ParseError):
        return False
    return True


def _recover(run):
    try:
        stream = claim(run)
    except BlockingIOError:
        return
    with stream:
        stream.seek(0)
        lines = stream.read().split(b"\n")[:-1]
    cases = filter(_readable, lines)
    publish(run / "report.xml", b"".join((b"<testsuite>", *cases, b"</testsuite>")))


def _status(folder, data, now):
    info = {key: data[key] for key in ("window", "start", "end", "delete")}
    info["state"] = phase(data, now)
    runs = [private(path) for path in folder.glob("run-*")]
    for run in runs:
        if not os.path.lexists(run / "report.xml"):
            _recover(run)
    reports = [
        run / "report.xml" for run in runs if os.path.lexists(run / "report.xml")
    ]
    cut_short = sum((path.parent / PARTIAL).exists() for path in reports)
    info["reports"] = len(reports) - cut_short
    info["cutShort"] = cut_short
    info["pending"] = len(runs) - len(reports)
    population = folder / "population.json"
    info["usage"] = population.exists()
    if info["state"] != "closed":
        return info
    result = folder / "screen.json"
    if result.is_file():
        info["screen"] = json.loads(result.read_bytes())
        return info
    if info["pending"] or any(path.is_symlink() for path in reports):
        info["screen"] = {"verdict": "invalid", "reasons": ["incomplete_capture"]}
        return info
    try:
        report = run_screen(
            FIXTURES, reports, population if reports and info["usage"] else None
        )
    except INPUT_ERRORS:
        report = {"verdict": "invalid", "reasons": ["unreadable_input"]}
    publish(result, json.dumps(report).encode())
    info["screen"] = report
    return info


def sweep(now: datetime) -> dict:
    """Close and expire each population independently, including after missed wakeups."""
    results = {}
    base = windows()
    for name in NAMES:
        folder = base / name
        if not folder.exists():
            continue
        try:
            data = policy(folder)
            if phase(data, now) == "expired":
                shutil.rmtree(folder)
                continue
            results[name] = _status(folder, data, now)
        except INPUT_ERRORS:
            results[name] = {"state": "invalid"}
    return results


def _run(command):
    plugins = str(windows().parent / "plugins")
    os.environ["PYTHONPATH"] = os.pathsep.join(
        filter(None, (plugins, os.getenv("PYTHONPATH")))
    )
    os.execvp(command[0], command)


def main(argv=None) -> int:
    """Install the local tool or manage approved collection windows."""
    parser = argparse.ArgumentParser(prog="wp1", description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("install", "schedule", "status", "sweep"):
        commands.add_parser(action)
    run = commands.add_parser("run", help="opt in one command and its descendants")
    run.add_argument("command", nargs=argparse.REMAINDER)
    start = commands.add_parser("open")
    start.add_argument("name", choices=NAMES)
    start.add_argument("repo", type=Path)
    start.add_argument(
        "--start", type=datetime.fromisoformat, default=datetime.now(UTC)
    )
    start.add_argument("--end", type=datetime.fromisoformat)
    start.add_argument("--keep-days", type=int, default=28)
    usage = commands.add_parser("usage")
    usage.add_argument("name", choices=NAMES)
    usage.add_argument("file", type=Path)
    for action in ("purge", "shorten"):
        change = commands.add_parser(action)
        change.add_argument("name", choices=NAMES)
        change.add_argument("--confirm", required=True)
        if action == "shorten":
            change.add_argument("--end", type=datetime.fromisoformat, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "install":
            install()
            return 0
        if args.action == "run":
            if not args.command:
                parser.error("run requires a command")
            _run(args.command)
        if args.action == "schedule":
            _schedule()
            return 0
        with locked(windows()):
            now = datetime.now(UTC)
            if args.action == "open":
                end = args.end or args.start + timedelta(days=14)
                open_window(args.name, args.repo, args.start, end, args.keep_days)
            if args.action in ("usage", "purge", "shorten"):
                folder = windows() / args.name
                data = policy(folder)
                if args.action != "usage" and args.confirm != data["window"]:
                    raise ValueError("window mismatch")
                if args.action == "purge":
                    shutil.rmtree(folder)
                elif args.action == "shorten":
                    if (
                        args.end.tzinfo is None
                        or phase(data, now) != "active"
                        or not now < args.end < datetime.fromisoformat(data["end"])
                    ):
                        raise ValueError("expected an earlier future cutoff")
                    data["end"] = args.end.astimezone(UTC).isoformat()
                    publish(folder / "window.json", json.dumps(data).encode())
                else:
                    info = _status(folder, data, now)
                    if (
                        info["state"] != "closed"
                        or info["screen"]["verdict"] == "invalid"
                    ):
                        raise ValueError("no valid closed window")
                    _usage(folder, data, args.file, info["screen"]["observed"])
            result = sweep(now)
            if args.action == "sweep" and not result:
                agent = Path.home() / "Library/LaunchAgents" / f"{LABEL}.plist"
                if agent.exists():
                    agent.unlink()
                    os.execl(
                        "/bin/launchctl",
                        "launchctl",
                        "bootout",
                        f"gui/{os.getuid()}/{LABEL}",
                    )
        print(json.dumps(result, indent=2))
        return int(
            any(
                item["state"] == "invalid"
                or item.get("screen", {}).get("verdict") == "invalid"
                for item in result.values()
            )
        )
    except (*INPUT_ERRORS, subprocess.CalledProcessError) as error:
        print(json.dumps({"error": type(error).__name__}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
