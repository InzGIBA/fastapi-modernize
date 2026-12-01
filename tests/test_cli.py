"""CLI integration tests for fastapi-modernize: scanning, formats, exit codes, gating, fix mode."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

from tests.conftest import LEGACY_MAIN, git, json_lines, make_project, run

GATED_MAIN = """from fastapi import FastAPI

app = FastAPI(openapi_prefix="/api")


@app.on_event("startup")
def startup():
    pass
"""


def _sites(out) -> list[str]:
    return [line for line in out.lines if re.match(r"app/.*: [a-z0-9-]+ \[", line)]


def _at(project: Path, *args: str) -> str:
    return run(["--format", "compact", *args], cwd=project)[1].text


# ---------------------------------------------------------------- scan / formats
def test_scan_is_read_only_and_reports_expected_rules(project: Path) -> None:
    before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}
    code, out = run(["--format", "compact"], cwd=project)
    assert code == 0
    assert out.text.startswith("app/main.py:")
    for rule in (
        "pydantic-v1-imports",
        "pydantic-v1-field-args",
        "pydantic-v1-config",
        "pydantic-v1-validators",
        "pydantic-v1-methods",
        "regex-to-pattern",
        "annotated-params",
    ):
        assert rule in out.text, rule
    # gated out: the project still declares `fastapi>=0.100`
    assert "on-event-lifespan" not in out.text and "orjson-response-deprecated" not in out.text
    assert {p: p.read_bytes() for p in project.rglob("*") if p.is_file()} == before


def test_text_report_layout(project: Path) -> None:
    code, out = run([], cwd=project)
    assert code == 0
    lines = out.lines
    assert lines[0] == "format 1"
    assert lines[1].startswith(
        "basis: sample Python 3.9 (pyproject.toml requires-python), FastAPI 0.100"
    )
    assert "FastAPI 0.95-0.165" in lines[1]
    assert any(line.startswith("annotated-params  since 0.95  1 site") for line in lines)
    assert "MaybeIncorrect" in out.text and "MachineApplicable" in out.text
    assert lines[-1].startswith("summary: ") and "Ruff messages not supplied" in lines[-1]
    assert "Python 0)" not in out.text  # secondary-axis coverage comes from the flavor, never 0


def test_check_exit_codes(project: Path) -> None:
    assert run(["--check"], cwd=project)[0] == 1
    assert run(["--check", "--rule", "sse"], cwd=project)[0] == 0  # guideline-only: no findings
    assert run(["--rule", "does-not-exist"], cwd=project)[0] == 2
    assert run(["--write-keep"], cwd=project)[0] == 2
    assert run(["--fix", "--check"], cwd=project)[0] == 2
    assert run(["--verify"], cwd=project)[0] == 2
    assert run(["--diff", "-", "--ruff-messages", "-"], cwd=project)[0] == 2


def test_version_gate_follows_fastapi_floor(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample", main=GATED_MAIN)
    assert _at(project).endswith("summary: 0 sites in 0 rules; Ruff messages not supplied\n")
    new = _at(project, "--assume-fastapi-version", "0.165")
    assert "app/main.py:3:15: fastapi-constructor-kwargs" in new
    assert "app/main.py:6:2: on-event-lifespan" in new
    # `root_path` is only deprecated from 0.146 on
    main = project / "app" / "main.py"
    main.write_text(
        GATED_MAIN.replace('openapi_prefix="/api"', 'root_path="/api"'), encoding="utf-8"
    )
    assert "fastapi-constructor-kwargs" not in _at(project, "--assume-fastapi-version", "0.145")
    assert "fastapi-constructor-kwargs" in _at(project, "--assume-fastapi-version", "0.146")


def test_json_lines_are_ruff_shaped_with_summary(project: Path) -> None:
    _, out = run(["--format", "json"], cwd=project)
    records = json_lines(out)
    summary = records[-1]
    assert (
        summary["reason"] == "modernize-summary" and summary["sites_reported"] == len(records) - 1
    )
    first = records[0]
    for key in ("code", "message", "filename", "location", "end_location", "fix", "modernize"):
        assert key in first
    assert first["code"].startswith("fastapi_modernize::")
    assert len(first["modernize"]["fingerprint"]) == 16
    assert summary["covers"]["fastapi"] == ["0.95", "0.165"]
    assert summary["basis"][0]["versions"] == {"python": "3.9", "fastapi": "0.100"}


def test_github_annotations(project: Path) -> None:
    _, out = run(["--format", "github"], cwd=project)
    lines = out.lines
    assert lines and all(line.startswith("::warning file=app/main.py,line=") for line in lines)
    assert ",title=regex-to-pattern::" in out.text
    assert "[since 0.100, MachineApplicable, " in out.text


def test_directory_path_arguments_are_scan_roots(project: Path) -> None:
    whole = _sites(run(["--format", "compact"], cwd=project)[1])
    dotted = run(["--format", "compact", "."], cwd=project)[1]
    assert _sites(dotted) == whole and dotted.text.count("\n") == len(whole) + 1
    assert _sites(run(["--format", "compact", "app"], cwd=project)[1]) == whole
    (project / "other").mkdir()
    (project / "other" / "x.py").write_text(GATED_MAIN, encoding="utf-8")
    other = run(["--format", "compact", "other"], cwd=project)[1]
    assert _sites(other) == [] and "app/main.py" not in other.text


def test_since_and_limit(project: Path) -> None:
    _, out = run(["--since", "0.100", "--format", "compact"], cwd=project)
    assert "annotated-params" not in out.text and "regex-to-pattern" in out.text
    _, limited = run(["--limit", "1", "--format", "compact"], cwd=project)
    assert len(_sites(limited)) == 1


# ---------------------------------------------------------------- suppression
def test_inline_keep_requires_reason(project: Path) -> None:
    (project / "app" / "main.py").write_text(
        "from fastapi import FastAPI, Query\n\napp = FastAPI()\n\n\n"
        "# fastapi-modernize: keep regex-to-pattern — the pattern uses a lookbehind\n"
        '@app.get("/a")\ndef a(q: str = Query(regex="(?<=a)b")):\n    return q\n\n\n'
        '@app.get("/b")\ndef b(q: str = Query(regex="x")):\n    return q\n',
        encoding="utf-8",
    )
    _, out = run(["--format", "compact"], cwd=project)
    assert re.search(r"app/main.py:13:\d+: regex-to-pattern", out.text)
    assert not re.search(r"app/main.py:6:\d+: regex-to-pattern", out.text)
    assert "suppressed by keep: 1 site" in out.text


def test_config_disable_enable_and_unknown_rule_warning(project: Path) -> None:
    (project / ".fastapi-modernize.toml").write_text(
        'disable = ["regex-to-pattern", "not-a-rule"]\nexclude = ["app/skip.py"]\n',
        encoding="utf-8",
    )
    (project / "app" / "skip.py").write_text(
        "from fastapi import FastAPI, Query\n\napp = FastAPI()\n\n\n"
        '@app.get("/a")\ndef a(q: str = Query(regex="x")):\n    return q\n',
        encoding="utf-8",
    )
    _, out = run(["--format", "compact"], cwd=project)
    assert "regex-to-pattern" not in out.text and "app/skip.py" not in out.text
    assert "unknown rule `not-a-rule` in `.fastapi-modernize.toml`" in out.text
    _, enabled = run(["--format", "compact", "--enable", "regex-to-pattern"], cwd=project)
    assert "regex-to-pattern" in enabled.text


def test_required_version_mismatch_is_a_config_error(project: Path) -> None:
    (project / ".fastapi-modernize.toml").write_text('required-version = "9.9"\n', encoding="utf-8")
    assert run([], cwd=project)[0] == 2


def test_write_keep_then_check_is_clean(project: Path) -> None:
    count = len(_sites(run(["--format", "compact"], cwd=project)[1]))
    code, out = run(["--write-keep", "--reason", "initial adoption baseline"], cwd=project)
    assert code == 0 and f"wrote {count} new keep entries" in out.text
    config = (project / ".fastapi-modernize.toml").read_text(encoding="utf-8")
    assert "[[keep-entry]]" in config and 'reason = "initial adoption baseline"' in config
    assert run(["--check"], cwd=project)[0] == 0


# ---------------------------------------------------------------- diff scoping
def test_diff_working_tree_and_revision(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample")
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "init")
    main = project / "app" / "main.py"
    main.write_text(
        main.read_text(encoding="utf-8").replace('regex="^[a-z]+$"', 'pattern="^[a-z]+$"', 1),
        encoding="utf-8",
    )
    git(project, "add", "-A")
    git(project, "commit", "-qm", "pattern")
    main.write_text(
        main.read_text(encoding="utf-8")
        + '\n\n@app.get("/late")\ndef late(q: str = Query(regex="x")):\n    return q\n',
        encoding="utf-8",
    )
    git(project, "add", "-A")
    git(project, "commit", "-qm", "legacy helper")
    index_before = (project / ".git" / "index").read_bytes()
    assert _sites(run(["--diff", "--format", "compact"], cwd=project)[1]) == []
    _, rev = run(["--diff", "HEAD~1", "--format", "compact"], cwd=project)
    assert {line.split(":")[0] for line in _sites(rev)} == {"app/main.py"}
    assert re.search(r"app/main.py:38:\d+: regex-to-pattern", rev.text)
    assert (project / ".git" / "index").read_bytes() == index_before  # never mutates .git/index
    _, stdin = run(
        ["--diff", "-", "--format", "compact"],
        stdin=git(project, "diff", "-U0", "HEAD~1", "HEAD"),
        cwd=project,
    )
    assert re.search(r"app/main.py:38:\d+: regex-to-pattern", stdin.text)


# ---------------------------------------------------------------- fix
def test_fix_requires_clean_git_tree(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample")
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "init")
    (project / "app" / "main.py").write_text(LEGACY_MAIN + "\nDIRTY = 1\n", encoding="utf-8")
    code, out = run(["--fix"], cwd=project)
    assert code == 2 and "refusing to run `--fix` on a dirty Git working tree" in out.stderr
    assert run(["--fix", "--dry-run"], cwd=project)[0] == 0
    assert run(["--fix", "--allow-dirty", "--dry-run"], cwd=project)[0] == 0


def test_fix_applies_machine_applicable_then_maybe_incorrect(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample")
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "init")
    code, out = run(["--fix", "--verify"], cwd=project)
    assert code == 0, out.stderr
    assert "verified: syntax check of 1 file(s) passed" in out.text
    main = (project / "app" / "main.py").read_text(encoding="utf-8")
    assert "Field(min_length=1)" in main and "min_items" not in main
    assert "model_config = ConfigDict(from_attributes=True)" in main
    assert "class Config" not in main
    assert '@field_validator("name")\n    @classmethod\n' in main
    assert (
        "from pydantic import BaseModel, BaseSettings, Field, field_validator, ConfigDict" in main
    )
    assert 'pattern="^[a-z]+$"' in main
    # MaybeIncorrect sites wait for the flag
    assert "record.dict()" in main and "BaseSettings" in main
    git(project, "add", "-A")
    git(project, "commit", "-qm", "machine fixes")
    code, out = run(["--fix", "--verify", "--allow-maybe-incorrect"], cwd=project)
    assert code == 0, out.stderr
    main = (project / "app" / "main.py").read_text(encoding="utf-8")
    assert "record.model_dump()" in main
    assert "from pydantic_settings import BaseSettings" in main
    assert "from pydantic import BaseModel, Field, field_validator, ConfigDict" in main
    assert 'q: Annotated[str, Query(pattern="^[a-z]+$")] = "x"' in main
    assert "from typing import Optional, Annotated" in main
    assert run(["--check"], cwd=project)[0] == 0  # nothing left at FastAPI 0.100


def test_fix_rolls_back_when_verify_fails(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample")
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "init")
    main = project / "app" / "main.py"
    before = main.read_bytes()
    code, out = run(["--fix", "--verify-cmd", "false"], cwd=project)
    assert code != 0
    assert "rolled back" in out.stderr + out.text
    assert main.read_bytes() == before


# ---------------------------------------------------------------- pyproject / text rules
def test_pyproject_rules(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample", python=">=3.8", deps=("fastapi>=0.125",))
    assert "pyproject-fastapi-python-floor" in _at(project)  # 0.125 needs Python 3.9
    assert (
        run(["--fix", "--allow-maybe-incorrect"], cwd=project)[0] == 0
    )  # check rule: needs the flag
    assert 'requires-python = ">=3.9"' in (project / "pyproject.toml").read_text(encoding="utf-8")
    # Raising the floor unlocked `annotated-params` (py-since 3.9): it shows up on the next scan.
    remaining = _at(project)
    assert "pyproject-fastapi-python-floor" not in remaining and "annotated-params" in remaining

    unbounded = make_project(tmp_path / "unbounded", deps=("fastapi",))
    text = _at(unbounded)
    assert "pyproject-fastapi-lower-bound" in text and "pyproject-fastapi-python-floor" in text


def test_text_rules_scan_scripts_and_requirements(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample")
    (project / "scripts").mkdir()
    (project / "scripts" / "dev.sh").write_text(
        "#!/bin/sh\nuvicorn app.main:app --reload --port 8000\n", encoding="utf-8"
    )
    (project / "requirements.txt").write_text("fastapi>=0.100\npydantic<2\n", encoding="utf-8")
    assert "fastapi-dev-cli" not in _at(project)  # FastAPI 0.100 project: the rules are gated
    text = _at(project, "--assume-fastapi-version", "0.165")
    assert "scripts/dev.sh:2:1: fastapi-dev-cli" in text
    assert "requirements.txt:2:1: fastapi-pydantic-v1-pin" in text


# ---------------------------------------------------------------- explain / why / guidelines
def test_guidelines_filters_and_formats() -> None:
    _, compact = run(
        ["guidelines", "list", "--fastapi", "0.115", "--impact", "high", "--format", "compact"]
    )
    assert compact.lines[0].startswith("fastapi-modern-guidelines (")
    assert "fastapi <= 0.115, python <= 3.11, impact = high" in compact.lines[0]
    assert any(line.startswith("annotated-params [0.95,C3]") for line in compact.lines)
    assert not any(line.startswith("dependency-scope") for line in compact.lines)  # 0.121
    _, text = run(["guidelines", "list", "--fastapi", "0.100", "--class", "c1"])
    assert "hint: run `fastapi-modernize explain" in text.text
    assert "pydantic-v1-config [0.100, C1" in text.text and "annotated-params" not in text.text
    _, js = run(["guidelines", "list", "--fastapi", "0.165", "--format", "json"])
    rows = json.loads(js.text)
    assert rows and {"id", "since", "class", "impact", "track", "summary"} <= rows[0].keys()
    assert {row["id"] for row in rows if row["class"] == "C4"} >= {
        "lifespan-testclient",
        "request-limits",
        "sse",
    }


def test_explain_multiple_ids_sections() -> None:
    _, out = run(
        ["explain", "annotated-params", "on-event-lifespan", "pyproject-fastapi-python-floor"]
    )
    text = out.text
    assert text.count("\n---\n") == 2
    assert "Rule: annotated-params (track: ast, class: C3, impact: high)" in text
    assert "Minimum FastAPI version: 0.95" in text and "Minimum Python version: 3.9" in text
    assert "Behavioral differences:" in text and "docs:      https://" in text
    assert "Rule: pyproject-fastapi-python-floor (track: pyproject)" in text
    assert run(["explain", "nope"])[0] == 2 and run(["explain"])[0] == 2


def test_why_reports_gates(project: Path) -> None:
    _, hit = run(["why", "regex-to-pattern", "app/main.py:32"], cwd=project)
    assert "Tracing rule `regex-to-pattern` at app/main.py:32" in hit.text
    assert "context: file = `app/main.py`, Python 3.9, FastAPI 0.100" in hit.text
    assert re.search(r"Result: rule `regex-to-pattern` MATCHED on line 32:\d+", hit.text)
    _, miss = run(["why", "regex-to-pattern", "app/main.py:8"], cwd=project)
    assert "MATCHED" not in miss.text
    _, gated = run(["why", "on-event-lifespan", "app/main.py:32"], cwd=project)
    assert (
        "rejected by version gate — rule `on-event-lifespan` requires FastAPI 0.104" in gated.text
    )
    assert run(["why", "regex-to-pattern"], cwd=project)[0] == 2


def test_pyproject_toml_stays_valid_after_fix(tmp_path: Path) -> None:
    project = make_project(tmp_path / "sample", python=">=3.8", deps=("fastapi>=0.134",))
    assert "pyproject-fastapi-python-floor" in _at(project)
    assert run(["--fix", "--allow-maybe-incorrect"], cwd=project)[0] == 0
    text = (project / "pyproject.toml").read_text(encoding="utf-8")
    tomllib.loads(text)
    assert 'requires-python = ">=3.10"' in text
    assert "pyproject-fastapi-python-floor" not in _at(project)
