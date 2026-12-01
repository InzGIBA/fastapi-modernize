"""Shared helpers for CLI integration tests: build throw-away projects and run the tool in-process."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest
from python_modernize.engine.app import run_cli

from fastapi_modernize.flavor import FLAVOR

# A Pydantic-v1 style FastAPI application as it was written for FastAPI 0.9x.
LEGACY_MAIN = '''"""Legacy-style FastAPI module used by the integration tests."""
from typing import Optional

from fastapi import Depends, FastAPI, Query
from pydantic import BaseModel, BaseSettings, Field, validator


class Settings(BaseSettings):
    env: str = "dev"


class Item(BaseModel):
    name: str
    tags: list = Field(min_items=1)

    class Config:
        orm_mode = True

    @validator("name")
    def strip(cls, v):
        return v.strip()


app = FastAPI()


def get_item(item_id: int) -> Optional[Item]:
    return None


@app.get("/items")
def read_items(q: str = Query("x", regex="^[a-z]+$"), item=Depends(get_item)):
    record = Item(name=q)
    return record.dict()
'''


class _Stdin:
    def __init__(self, text: str = "") -> None:
        self.text = text

    def read(self) -> str:
        return self.text


class Output:
    def __init__(self) -> None:
        self.chunks: list[str] = []
        self.errors: list[str] = []

    def write(self, text: str) -> int:
        self.chunks.append(text)
        return len(text)

    def write_error(self, text: str) -> int:
        self.errors.append(text)
        return len(text)

    def flush(self) -> None:
        return None

    @property
    def text(self) -> str:
        return "".join(self.chunks)

    @property
    def stderr(self) -> str:
        return "".join(self.errors)

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines()


def run(args: Sequence[str], *, stdin: str = "", cwd: Path | None = None) -> tuple[int, Output]:
    out = Output()
    previous = Path.cwd()
    if cwd is not None:
        os.chdir(cwd)
    try:
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = run_cli(FLAVOR, list(args), stdin=_Stdin(stdin), stdout=out)
        out.errors.append(err.getvalue())
    finally:
        os.chdir(previous)
    return code, out


def make_project(
    root: Path,
    *,
    python: str = ">=3.9",
    deps: tuple[str, ...] = ("fastapi>=0.100", "pydantic>=2.0"),
    extra_pyproject: str = "",
    main: str = LEGACY_MAIN,
) -> Path:
    (root / "app").mkdir(parents=True)
    (root / "app" / "__init__.py").write_text("", encoding="utf-8")
    (root / "app" / "main.py").write_text(main, encoding="utf-8")
    deps_text = "".join(f'    "{d}",\n' for d in deps)
    (root / "pyproject.toml").write_text(
        '[project]\nname = "sample"\nversion = "0.1.0"\n'
        f'requires-python = "{python}"\n'
        + ("dependencies = [\n" + deps_text + "]\n" if deps_text else "")
        + extra_pyproject,
        encoding="utf-8",
    )
    return root


def git(root: Path, *args: str) -> str:
    env = dict(
        os.environ,
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@example.com",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@example.com",
    )
    proc = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, env=env, check=False
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def json_lines(out: Output) -> list[dict]:
    return [json.loads(line) for line in out.lines if line.strip()]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return make_project(tmp_path / "sample")
