# SPDX-License-Identifier: Apache-2.0
"""Exercise the installed WP1 collector with real, isolated pytest processes."""

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from xml.etree import ElementTree as ET

import pytest

from omlx.worker_eval.collect import install, open_window, sweep

NOW = datetime.now(UTC).replace(microsecond=0)
DAY = timedelta(days=1)
PYTEST = (sys.executable, "-m", "pytest", "-p", "no:randomly")
FAIL = "def test_private(): raise ValueError('private-message')\n"
HANG = (
    "import os, pathlib, time\n"
    "def hang():\n"
    "    pathlib.Path('started').touch()\n"
    "    for _ in range(3000):\n"
    "        if pathlib.Path('release').exists(): return\n"
    "        time.sleep(0.01)\n"
    "def test_hang(): hang()\n"
)


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    for key in (
        "PYTEST_ADDOPTS",
        "PYTEST_PLUGINS",
        "PYTHONPATH",
        "PYTEST_XDIST_WORKER",
    ):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    install()
    for name in ("omlx", "pmqtu", "other"):
        repo = tmp_path / name
        (repo / ".git").mkdir(parents=True)
        (repo / "pytest.ini").write_text("[pytest]\n")
        (repo / "test_case.py").write_text(
            "def test_private(): raise ValueError('private-message')\n"
            "def test_green(): assert 1 + 1 == 2\n"
        )
    return tmp_path


def command(home, cwd, *args, code=0):
    result = subprocess.run(
        [home / "omlx-screen/wp1", *args], cwd=cwd, text=True, capture_output=True
    )
    assert result.returncode == code, (result.stdout, result.stderr)
    return result.stdout


def run_tests(home, name, *args, code=1):
    return command(home, home / name, "run", *PYTEST, "-q", *args, code=code)


def window(home, name="omlx"):
    return home / "omlx-screen/windows" / name


@contextmanager
def hanging_run(home, *args, ready=("started",)):
    repo = home / "omlx"
    with (home / "output").open("w") as output:
        process = subprocess.Popen(
            [home / "omlx-screen/wp1", "run", *PYTEST, *args],
            cwd=repo,
            stdout=output,
            stderr=output,
        )
    try:
        deadline = time.monotonic() + 30
        while not all((repo / name).exists() for name in ready):
            assert process.poll() is None and time.monotonic() < deadline
            time.sleep(0.01)
        yield process
    finally:
        (repo / "release").touch()
        process.wait(timeout=60)


def stop(process, number=signal.SIGKILL):
    process.send_signal(number)
    assert process.wait(timeout=30) == -number


def counts(info):
    return info["reports"], info["cutShort"], info["pending"]


def test_real_runs_preserve_exit_and_original_report_and_keep_only_rule_inputs(home):
    for name in ("omlx", "pmqtu"):
        open_window(name, home / name, NOW, NOW + DAY, 7)
    run_tests(home, "omlx")
    run_tests(home, "omlx", "--junitxml=original.xml")
    assert "private-message" in (home / "omlx/original.xml").read_text()
    run_tests(home, "pmqtu", "-k", "green", code=0)
    run_tests(home, "omlx", "--collect-only", code=0)
    run_tests(home, "omlx", "--rootdir=.", "../other/test_case.py")
    assert "private-message" in run_tests(home, "other")
    reports = list(window(home).glob("run-*/report.xml"))
    assert len(reports) == 2
    for path in reports:
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.parent.stat().st_mode & 0o777 == 0o700
        assert [p.name for p in path.parent.iterdir()] == ["report.xml"]
        assert "private" not in path.read_text()
        assert "ValueError" not in path.read_text()
    status = json.loads(command(home, home, "status"))
    assert {k: v["reports"] for k, v in status.items()} == {"omlx": 2, "pmqtu": 1}
    assert all(v["state"] == "active" and "screen" not in v for v in status.values())
    result = sweep(NOW + DAY)
    observed = result["omlx"]["screen"]["observed"]
    assert (
        observed["arrivals"],
        observed["repeatsDropped"],
        observed["abstained"],
    ) == (1, 1, 1)
    assert result["pmqtu"]["screen"]["reasons"] == ["no_failed_arrivals"]
    assert "private" not in json.dumps(result)


def test_reduced_reports_preserve_known_causes_and_distinct_unknowns(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    run_tests(home, "omlx")
    case = home / "omlx/test_case.py"
    case.write_text("def test_private(): raise KeyError('other')\n")
    run_tests(home, "omlx")
    case.write_text("def test_private(): assert False\n")
    run_tests(home, "omlx")
    result = sweep(NOW + DAY)["omlx"]["screen"]
    assert result["observed"] == {
        "arrivals": 3,
        "repeatsDropped": 0,
        "rulesResolvedUnverified": 1,
        "abstained": 2,
        "localWorkCeilingPercent": 66.67,
    }


def test_reordered_call_and_teardown_diagnostics_share_one_opaque_id(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    for first, second in (
        ("TimeoutError", "ValueError"),
        ("ValueError", "TimeoutError"),
    ):
        (home / "omlx/test_case.py").write_text(
            "import pytest\n@pytest.fixture\ndef resource():\n"
            f"    yield\n    raise {second}('private')\n"
            f"def test_private(resource): raise {first}('{first}')\n"
        )
        run_tests(home, "omlx")
    observed = sweep(NOW + DAY)["omlx"]["screen"]["observed"]
    assert (
        observed["arrivals"],
        observed["repeatsDropped"],
        observed["abstained"],
    ) == (1, 1, 1)


def test_earlier_cutoff_preserves_identity_evidence_and_retention(home):
    open_window("omlx", home / "omlx", NOW, NOW + 14 * DAY, 28)
    run_tests(home, "omlx")
    original = sweep(NOW)["omlx"]
    end = NOW + 10 * DAY
    args = ("shorten", "omlx", "--confirm", original["window"], "--end")
    command(home, home, *args, end.isoformat())
    command(home, home, *args, (end + DAY).isoformat(), code=1)
    command(home, home, *args, NOW.isoformat(), code=1)
    command(
        home,
        home,
        "shorten",
        "omlx",
        "--confirm",
        "wrong",
        "--end",
        (end - DAY).isoformat(),
        code=1,
    )
    assert sweep(end - timedelta(microseconds=1))["omlx"] == original | {
        "end": end.isoformat()
    }
    closed = sweep(end)["omlx"]
    assert closed["state"] == "closed"
    assert closed["screen"]["observed"]["abstained"] == 1


def test_installed_collector_rejects_changed_fixtures(home):
    manifest = home / "omlx-screen/runtime/tests/fixtures/worker/manifest.json"
    manifest.write_bytes(manifest.read_bytes() + b" ")
    command(home, home, "open", "omlx", home / "omlx", code=1)
    assert not window(home).exists()


def test_plugin_does_not_enable_global_junit_warnings_or_break_isolated_python(home):
    repo = home / "omlx"
    open_window("omlx", repo, NOW, NOW + DAY, 7)
    (repo / "test_case.py").write_text(
        "def test_note(record_property): record_property('key', 'value')\n"
    )
    run_tests(home, "omlx", "-W", "error", code=0)
    command(home, repo, "run", sys.executable, "-I", *PYTEST[1:], "-q")
    assert sweep(NOW)["omlx"]["reports"] == 1


def test_xdist_controller_captures_once_and_nested_checkouts_are_excluded(home):
    repo = home / "omlx"
    open_window("omlx", repo, NOW, NOW + DAY, 7)
    run_tests(home, "omlx", "-n", "2")
    (home / "other/test_case.py").rename(home / "other/test_nested.py")
    (repo / "nested").symlink_to(home / "other", target_is_directory=True)
    run_tests(home, "omlx")
    run_tests(home, "omlx", "-n", "2")
    assert sweep(NOW)["omlx"]["reports"] == 1
    assert sweep(NOW + DAY)["omlx"]["screen"]["observed"]["abstained"] == 1


def git(repo, *args):
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
    subprocess.run(["git", *identity, *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def worktrees(home):
    repo = home / "omlx"
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "start")
    for path in (repo / ".worktrees/inside", home / "outside"):
        git(repo, "worktree", "add", "-q", "--detach", path)
    return repo


@pytest.mark.parametrize("approved", ["omlx", "outside"])
def test_one_window_covers_a_repository_and_its_linked_worktrees(
    home, worktrees, approved
):
    open_window("omlx", home / approved, NOW, NOW + DAY, 7)
    for name in ("omlx", "omlx/.worktrees/inside", "outside"):
        run_tests(home, name)
    run_tests(home, "outside", "-n", "2")
    assert sweep(NOW)["omlx"]["reports"] == 4
    observed = sweep(NOW + DAY)["omlx"]["screen"]["observed"]
    assert (observed["arrivals"], observed["repeatsDropped"]) == (1, 3)
    for name in ("omlx", "omlx/.worktrees/inside", "outside"):
        with pytest.raises(ValueError):
            open_window("pmqtu", home / name, NOW, NOW + DAY, 7)


def test_only_worktrees_git_links_both_ways_are_covered(home, worktrees):
    open_window("omlx", worktrees, NOW, NOW + DAY, 7)
    git(home, "clone", "-q", worktrees, "clone")
    shutil.copytree(home / "outside", home / "copied")
    shutil.copytree(home / "other", home / "submodule")
    (home / "submodule/.git").rmdir()
    (worktrees / ".git/modules/submodule").mkdir(parents=True)
    (home / "submodule/.git").write_text("gitdir: ../omlx/.git/modules/submodule\n")
    shutil.copytree(home / "outside", home / "dangling")
    (home / "dangling/.git").write_text("gitdir: /missing/.git/worktrees/gone\n")
    for name in ("clone", "copied", "submodule", "dangling"):
        run_tests(home, name)
        assert sweep(NOW)["omlx"]["reports"] == 0, name
    run_tests(home, "omlx", ".worktrees/inside/test_case.py")
    run_tests(home, "omlx", "--rootdir=.", ".worktrees/inside/test_case.py")
    assert sweep(NOW)["omlx"]["reports"] == 0
    with pytest.raises(ValueError):
        open_window("pmqtu", home / "copied", NOW, NOW + DAY, 7)


def test_missing_approval_does_not_change_pytest_or_create_reports(home):
    run_tests(home, "omlx")
    assert command(home, home, "status").strip() == "{}"
    command(home, home, "open", "omlx", home / "omlx")
    command(home, home, "purge", "omlx", "--confirm", "wrong", code=1)
    assert window(home).is_dir()
    plain = subprocess.run([*PYTEST, "-q"], cwd=home / "omlx", capture_output=True)
    assert plain.returncode == 1
    assert not list(window(home).glob("run-*"))


def test_no_collection_outside_window_or_from_unapproved_targets(home):
    open_window("omlx", home / "omlx", NOW + DAY, NOW + 2 * DAY, 3)
    open_window("pmqtu", home / "pmqtu", NOW - 2 * DAY, NOW - DAY, 3)
    for name in ("omlx", "pmqtu"):
        run_tests(home, name)
    result = sweep(NOW)
    assert result["omlx"]["state"] == "scheduled"
    assert result["pmqtu"]["screen"]["reasons"] == ["no_observed_population"]
    assert all(v["reports"] == 0 for v in result.values())
    assert sweep(NOW + DAY)["omlx"]["state"] == "active"
    assert sweep(NOW + 4 * DAY) == {}
    assert not window(home).exists()


def test_usage_must_match_window_and_require_real_evidence(home):
    open_window("omlx", home / "omlx", NOW - 2 * DAY, NOW - DAY, 7)
    info = sweep(NOW)["omlx"]
    usage = home / "totals.json"
    data = {
        "source": "approved-aggregate",
        "window": info["window"],
        "A": 90000,
        "E": 80000,
        "maxAvoidable": 10000,
        "minOverhead": 2000,
        "answerRequired": 4,
        "maxCredited": 1,
    }
    for change in (
        {"window": "pmqtu"},
        {"E": True},
        {"source": "synthetic"},
        {"text": "secret"},
    ):
        usage.write_text(json.dumps(data | change))
        output = command(home, home, "usage", "omlx", usage, code=1)
        assert "secret" not in output
        assert not (window(home) / "population.json").exists()
    usage.write_text(json.dumps(data))
    command(home, home, "usage", "omlx", usage)
    assert sweep(NOW)["omlx"]["screen"]["reasons"] == ["no_observed_population"]


def test_closed_window_accepts_matching_usage_and_purge_is_scoped(home):
    for name in ("omlx", "pmqtu"):
        open_window(name, home / name, NOW - 2 * DAY, NOW - DAY, 7)
    directory = window(home) / "run-one"
    directory.mkdir(mode=0o700)
    (directory / "report.xml").write_text(
        '<testsuite><testcase name="x"><failure/></testcase></testsuite>'
    )
    info = sweep(NOW)["omlx"]
    assert info["screen"]["reasons"] == ["no_measured_population"]
    usage = home / "totals.json"
    data = {
        "source": "approved-aggregate",
        "window": info["window"],
        "A": 90000,
        "E": None,
        "maxAvoidable": 10000,
        "minOverhead": 2000,
        "answerRequired": 4,
        "maxCredited": 1,
    }
    usage.write_text(json.dumps(data))
    command(home, home, "usage", "omlx", usage)
    assert sweep(NOW)["omlx"]["screen"]["reasons"] == ["unavailable:E"]
    usage.write_text(json.dumps(data | {"E": 80000, "maxCredited": 2}))
    command(home, home, "usage", "omlx", usage, code=1)
    assert sweep(NOW)["omlx"]["screen"]["reasons"] == ["unavailable:E"]
    usage.write_text(json.dumps(data | {"E": 80000}))
    command(home, home, "usage", "omlx", usage)
    assert sweep(NOW)["omlx"]["screen"]["verdict"] == "candidate"
    usage.write_text(
        usage.read_text().replace(
            '"minOverhead": 2000', '"minOverhead": 2000.00000000000001'
        )
    )
    command(home, home, "usage", "omlx", usage)
    assert sweep(NOW)["omlx"]["screen"]["reasons"] == ["miss:total", "miss:incremental"]
    command(home, home, "purge", "omlx", "--confirm", info["window"])
    assert not window(home).exists() and window(home, "pmqtu").exists()
    assert usage.exists()


def test_redirected_or_corrupt_capture_cannot_produce_a_partial_decision(home):
    open_window("omlx", home / "omlx", NOW - 2 * DAY, NOW - DAY, 7)
    report = window(home) / "run-one/report.xml"
    report.parent.mkdir(mode=0o700)
    report.symlink_to(home / "missing.xml")
    assert sweep(NOW)["omlx"]["screen"]["reasons"] == ["incomplete_capture"]
    report.unlink()
    report.write_text("<private-invalid")
    result = sweep(NOW)["omlx"]["screen"]
    assert result["verdict"] == "invalid" and "private" not in str(result)


@pytest.mark.parametrize(
    "target",
    ["missing.py", "test_case.py::test_missing", pytest.param("x" * 300, id="long")],
)
def test_mistyped_target_leaves_no_run(home, target):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    run_tests(home, "omlx", target, code=4)
    assert counts(sweep(NOW)["omlx"]) == (0, 0, 0)


def test_import_failure_behind_a_named_test_is_a_complete_run(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/test_case.py").write_text("import missing_module\n")
    run_tests(home, "omlx", "test_case.py::test_private", code=4)
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (1, 0, 0)
    assert info["screen"]["observed"]["arrivals"] == 1


@pytest.mark.parametrize("number", [signal.SIGTERM, signal.SIGKILL])
def test_killed_run_counts_the_failures_seen_before_it_stopped(home, number):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/test_case.py").write_text(
        f"{FAIL}def test_orphan():\n"
        "    if os.fork() == 0:\n"
        "        hang()\n"
        "        os._exit(0)\n"
        f"{HANG}"
    )
    with hanging_run(home) as process:
        stop(process, number)
        info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (0, 1, 0)
    assert info["screen"]["reasons"] == ["no_measured_population"]
    observed = info["screen"]["observed"]
    assert (observed["arrivals"], observed["repeatsDropped"]) == (1, 0)
    assert counts(sweep(NOW + DAY)["omlx"]) == (0, 1, 0)
    (partial,) = window(home).glob("run-*/partial.xml")
    assert partial.stat().st_mode & 0o777 == 0o600
    assert "private" not in partial.read_text()
    assert "ValueError" not in partial.read_text()


def test_dead_run_drops_only_damaged_and_unfinished_lines(home):
    open_window("omlx", home / "omlx", NOW - 2 * DAY, NOW - DAY, 7)
    (window(home) / "run-early").mkdir(mode=0o700)
    run = window(home) / "run-late"
    run.mkdir(mode=0o700)
    (run / "partial.xml").write_text(
        '<testcase name="x"><failure type="" /></testcase>\n'
        '<testcase name="y"><fail<testcase name="z"><failure type="" /></testcase>\n'
        '<testcase><failure type="" /></testcase>\n'
        '<testcase name="w"><failure type="" /></testcase>'
    )
    for _ in range(2):
        info = sweep(NOW)["omlx"]
        assert counts(info) == (0, 2, 0)
        assert info["screen"]["observed"]["arrivals"] == 1


PATCHED = """import pytest, unittest
from unittest import mock
class TestPatched(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patch = mock.patch({target!r}, {effect})
        cls.mock = cls.patch.start()
    @classmethod
    def tearDownClass(cls):
        {teardown}
    def test_a(self): self.fail("private")
    def test_b(self): self.fail("private")
    def test_c(self): {check}
"""


@pytest.mark.parametrize(
    "target, effect, check",
    [
        ("json.dumps", "return_value='x'", "self.mock.assert_not_called()"),
        ("json.dumps", "side_effect=RuntimeError", "self.mock.assert_not_called()"),
        (
            "xml.etree.ElementTree.fromstring",
            "side_effect=RuntimeError",
            "self.mock.assert_not_called()",
        ),
        ("wp1_capture.capture.digest", "side_effect=RuntimeError", "pass"),
        (
            "_pytest.junitxml.mangle_test_address",
            "side_effect=pytest.fail.Exception",
            "pass",
        ),
    ],
)
def test_class_patches_neither_break_the_run_nor_lose_a_failure(
    home, target, effect, check
):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    source = PATCHED.format(
        target=target, effect=effect, check=check, teardown="cls.patch.stop()"
    )
    (home / "omlx/test_case.py").write_text(source)
    assert "2 failed, 1 passed" in run_tests(home, "omlx")
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (1, 0, 0)
    observed = info["screen"]["observed"]
    assert (observed["arrivals"], observed["repeatsDropped"]) == (2, 0)


def test_suite_that_redirects_path_home_is_still_captured(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/conftest.py").write_text(
        "import pathlib\n"
        "pathlib.Path.home = classmethod(lambda cls: cls('/nonexistent'))\n"
    )
    assert "WP1" not in run_tests(home, "omlx")
    assert counts(sweep(NOW)["omlx"]) == (1, 0, 0)


def test_run_that_cannot_be_saved_warns_once_and_is_not_complete(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    source = PATCHED.format(
        target="_pytest.junitxml.mangle_test_address",
        effect="side_effect=RuntimeError",
        check="pass",
        teardown="pass",
    )
    (home / "omlx/test_case.py").write_text(source + HANG)
    with hanging_run(home) as process:
        pass
    assert process.returncode == 1
    assert (home / "output").read_text().count("WP1:") == 1
    assert counts(sweep(NOW)["omlx"]) == (0, 1, 0)


def test_forking_thread_cannot_hang_on_a_failure_being_saved(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/test_case.py").write_text(
        "import os, pathlib, pytest, signal, threading\n"
        "stop, children = threading.Event(), []\n"
        "def fork():\n"
        "    while not stop.is_set():\n"
        "        child = os.fork()\n"
        "        if not child: os._exit(0)\n"
        "        children.append(child)\n"
        "        os.waitpid(child, 0)\n"
        "thread = threading.Thread(target=fork, daemon=True)\n"
        "def test_start(): thread.start()\n"
        "@pytest.mark.parametrize('number', range(400))\n"
        "def test_private(number): assert False\n"
        "def test_stop():\n"
        "    stop.set()\n"
        "    thread.join(10)\n"
        "    if thread.is_alive(): os.kill(children[-1], signal.SIGKILL)\n"
        "    else: pathlib.Path('joined').touch()\n"
    )
    run_tests(home, "omlx", "--tb=no")
    assert (home / "omlx/joined").exists()
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (1, 0, 0)
    assert info["screen"]["observed"]["arrivals"] == 400


def test_failure_still_open_when_interrupted_is_kept(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/test_case.py").write_text(
        "import pytest\n@pytest.fixture\ndef resource():\n"
        "    yield\n    raise KeyboardInterrupt\n"
        "def test_private(resource): raise ValueError('private')\n"
    )
    run_tests(home, "omlx", code=2)
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (1, 0, 0)
    assert info["screen"]["observed"]["arrivals"] == 1


def test_run_that_ends_after_expiry_publishes_nothing(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/conftest.py").write_text(
        "import datetime, pytest\nfrom wp1_capture import capture\n"
        "@pytest.hookimpl(tryfirst=True)\n"
        "def pytest_sessionfinish():\n"
        "    late = datetime.datetime.now(datetime.UTC) + datetime.timedelta(days=8)\n"
        "    capture._now = lambda zone: late\n"
    )
    run_tests(home, "omlx")
    (run,) = window(home).glob("run-*")
    assert not (run / "report.xml").exists()


def test_purge_during_a_run_is_silent_and_final(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/test_case.py").write_text(
        f"{FAIL}{HANG}def test_late(): raise ValueError('late')\n"
    )
    with hanging_run(home) as process:
        name = sweep(NOW)["omlx"]["window"]
        command(home, home, "purge", "omlx", "--confirm", name)
    assert process.returncode == 1
    output = (home / "output").read_text()
    assert "2 failed, 1 passed" in output and "WP1" not in output
    assert not window(home).exists()


def test_internal_error_counts_as_cut_short(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/conftest.py").write_text(
        "def pytest_runtest_logstart(nodeid): assert 'green' not in nodeid\n"
    )
    run_tests(home, "omlx", code=3)
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (0, 1, 0)
    assert info["screen"]["observed"]["arrivals"] == 1


def test_only_a_run_still_going_blocks_the_verdict(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/test_case.py").write_text(FAIL + HANG)
    with hanging_run(home):
        info = sweep(NOW + DAY)["omlx"]
        assert counts(info) == (0, 0, 1)
        assert info["screen"]["reasons"] == ["incomplete_capture"]
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (1, 0, 0)
    assert info["screen"]["reasons"] == ["no_measured_population"]


@pytest.mark.parametrize("args", [(), ("-n", "2")])
def test_killed_run_with_outside_tests_is_never_counted(home, args):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "other/test_case.py").unlink()
    (home / "other/test_nested.py").write_text(HANG)
    (home / "omlx/nested").symlink_to(home / "other", target_is_directory=True)
    with hanging_run(home, *args) as process:
        stop(process)
    assert counts(sweep(NOW)["omlx"]) == (0, 0, 0)


def test_killed_xdist_run_counts_failures_and_worker_crashes(home):
    open_window("omlx", home / "omlx", NOW, NOW + DAY, 7)
    (home / "omlx/conftest.py").write_text(
        "import os, pathlib, pytest\n"
        "if 'PYTEST_XDIST_WORKER' not in os.environ:\n"
        "    def seen(nodeid): pathlib.Path(nodeid.split('::')[1]).touch()\n"
        "    @pytest.hookimpl(trylast=True)\n"
        "    def pytest_runtest_logfinish(nodeid): seen(nodeid)\n"
        "    @pytest.hookimpl(trylast=True)\n"
        "    def pytest_runtest_logreport(report):\n"
        "        if report.when == '???': seen(report.nodeid)\n"
    )
    (home / "omlx/test_case.py").write_text(
        f"{FAIL}def test_crash(): os._exit(1)\n{HANG}"
    )
    ready = ("started", "test_private", "test_crash")
    with hanging_run(home, "-n", "2", ready=ready) as process:
        stop(process)
        info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (0, 1, 0)
    observed = info["screen"]["observed"]
    assert (observed["arrivals"], observed["repeatsDropped"]) == (2, 0)


def test_call_and_teardown_failure_has_one_token_in_complete_and_killed_runs(home):
    repo = home / "omlx"
    open_window("omlx", repo, NOW, NOW + DAY, 7)
    (repo / "test_case.py").write_text(
        "import pytest\n@pytest.fixture\ndef resource():\n"
        "    yield\n    raise TimeoutError('private')\n"
        f"def test_private(resource): raise ValueError('private')\n{HANG}"
    )
    (repo / "release").touch()
    run_tests(home, "omlx")
    (repo / "release").unlink()
    (repo / "started").unlink()
    with hanging_run(home) as process:
        stop(process)
    info = sweep(NOW + DAY)["omlx"]
    assert counts(info) == (1, 1, 0)
    first, second = (
        [ET.tostring(case).strip() for case in ET.parse(path).iter("testcase")]
        for path in window(home).glob("run-*/report.xml")
    )
    assert first == second and len(first) == 1
    assert info["screen"]["observed"]["repeatsDropped"] == 1


def test_window_scope_cannot_be_reused_or_redirected(home):
    repo = home / "omlx"
    for name, start, end, keep in (
        ("../tmp", NOW, NOW + DAY, 7),
        ("omlx", NOW, NOW, 7),
        ("omlx", NOW, NOW + DAY, 31),
        ("omlx", NOW, NOW + 15 * DAY, 28),
        ("omlx", NOW, NOW + DAY, 1),
    ):
        with pytest.raises(ValueError):
            open_window(name, repo, start, end, keep)
    open_window("omlx", repo, NOW, NOW + DAY, 7)
    with pytest.raises((ValueError, FileExistsError)):
        open_window("pmqtu", repo, NOW, NOW + DAY, 7)
    with pytest.raises((ValueError, FileExistsError)):
        open_window("omlx", home / "pmqtu", NOW, NOW + DAY, 7)
    os.chmod(window(home), 0o755)
    run_tests(home, "omlx")
    assert not list(window(home).glob("run-*"))
