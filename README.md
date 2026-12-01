# fastapi-modernize

**Modernize FastAPI projects with version-accurate idioms across FastAPI 0.95 – 0.165 (including the Pydantic v1 → v2 migration): an open knowledge catalog, an AI-agent skill, and a fast read-only AST scanner with transactional `--fix`.**

`fastapi-modernize` knows — release by release — what changed in FastAPI, Starlette, and the Pydantic major versions FastAPI depends on, and tells you **only** what applies to *your* project: every rule is gated on the `fastapi>=` range you actually declare (and your Python floor), so a project that still supports `fastapi>=0.100` is never told that `on_event` is deprecated, while a project on `fastapi>=0.165` sees everything up to `form_limits`.

It is the FastAPI sibling of [`python-modernize`](https://github.com/inzgiba/python-modernize) (whose engine it reuses) and `django-modernize`, and follows the architecture of [`cargo-modernize`](https://github.com/Dankosik/cargo-modernize): a curated **Open Knowledge Catalog**, a **progressive-disclosure agent skill**, and a **fast, read-only scanner** that never touches your working tree unless you opt into `--fix`.

```
format 1
basis: legacy-app Python 3.9 (pyproject.toml requires-python), FastAPI 0.165 (--assume-fastapi-version); catalog covers Python 3.9-3.15, FastAPI 0.95-0.165

annotated-params  since 0.95  1 site
  move the FastAPI marker into `Annotated[...]` and keep the default after `=` (FastAPI 0.95, PEP 593)
  keep when: the project supports FastAPI < 0.95, or the default is built dynamically (`*args` / `**kwargs`)
  check by build: verify the moved default (`Query("x")` -> `= "x"`) keeps the same required/optional semantics ...
  MaybeIncorrect
  2d57ca4b  app/main.py:33  q: str  ->  q: Annotated[str, Query(pattern="^[a-z]+$")] = "x"

pydantic-v1-config  since 0.100  1 site
  Pydantic v2 (required by FastAPI 0.100+, mandatory since 0.126) replaces `class Config` with `model_config = ConfigDict(...)` and renames every option
  keep when: the project still supports FastAPI < 0.100 with Pydantic v1, or the `Config` body needs a manual port (unknown keys, non-literal values)
  MachineApplicable
  f0470b88  app/main.py:16
    - class Config:
    -     orm_mode = True
    + model_config = ConfigDict(from_attributes=True)

summary: 11 sites in 11 rules; Ruff messages not supplied
```

## Why

FastAPI moves fast and its modernizations are **version-dependent**: `Annotated` parameters need 0.95, `regex=` became `pattern=` when Pydantic v2 arrived in 0.100, `on_event` gave way to `lifespan` in 0.104, Pydantic v1 support was removed in 0.126/0.128, `openapi_prefix` and `**extra` were removed in 0.145, and the `Annotated` style itself has a Python-level pitfall (a required positional parameter after an optional one). Linters do not know your FastAPI range, codemods do not know Pydantic, and generic AI advice guesses versions.

`fastapi-modernize` is built on three principles:

1. **Open Knowledge Catalog** — every rule is a TOML *passport* (`catalog/entries/*.toml`) with its exact FastAPI version (`since`), the inventory records that justify it (`requires`), impact, class (`C1` exact rewrite / `C3` check / `C4` guideline), behavior differences, SemVer impact, *when to keep the old form*, a `check` note, confidence, and before/after examples. The catalog is generated from a release inventory (`catalog/inventory/0.95.toml` … `0.165.toml`) and a triage ledger (`catalog/triage.toml`) that records, for every upstream change, which rule covers it.
2. **Progressive-disclosure agent skill** — `skills/fastapi-modern-guidelines/SKILL.md` teaches AI agents to load a compact, project-scoped index first (`guidelines list`), pull full details only for relevant IDs (`explain`), and verify changed lines after editing (`--diff`). Nothing needs to fit in a prompt.
3. **Fast, read-only scanner** — a zero-dependency AST scanner (the `python-modernize` engine) with import-aware symbol resolution (aliases, shadowing), receiver typing for Pydantic models, per-package FastAPI/Python version detection, Ruff deduplication, inline keeps, fingerprints for stable baselines, and an opt-in transactional `--fix --verify`.

## What it knows

The catalog covers FastAPI **0.95 – 0.165** (70 release-inventory records derived from the upstream release notes and per-version PyPI metadata) and the Pydantic **v1 → v2** migration:

| Area | Examples |
| --- | --- |
| Parameter declarations | `q: str = Query("x")` → `q: Annotated[str, Query()] = "x"` (0.95, PEP 593); `example=` → `examples=` (0.99); `regex=` → `pattern=` (0.100); `**extra` removed from `Query`/`Body`/… (0.155) |
| Pydantic v1 → v2 | `@validator`/`@root_validator` → `@field_validator`/`@model_validator` (with `@classmethod` inserted, `pre=True` → `mode="before"`); `class Config` → `model_config = ConfigDict(...)` (every option renamed); `.dict()`/`.json()`/`.parse_obj()`/`.parse_raw()`/`.copy()`/`.construct()`/`.update_forward_refs()`/`.from_orm()`/`.parse_obj_as()`/`__fields__` → `model_*` / `TypeAdapter`; `Field(min_items=…, regex=…, const=…)`; removed imports (`BaseSettings` → `pydantic_settings`, `Extra`, `GenericModel`, `Color`, …); `pydantic.v1` namespace (0.128) and the deprecated v1 submodules |
| Application setup | `@app.on_event` / `add_event_handler` → `lifespan` (0.104); `FastAPI(openapi_prefix=…)` and `**extra` removed (0.145); `root_path=` deprecated (0.146); `ORJSONResponse`/`UJSONResponse` deprecated (0.131) |
| Dependencies | exceptions swallowed around `yield` (0.110); `Depends(scope=)` (0.121); `Annotated` dependencies (0.95); `yield` semantics (0.106); `max_concurrency` (0.163) |
| OpenAPI & schemas | OpenAPI 3.1 (0.99); separate input/output schemas (0.102); `openapi_examples` (0.103); Pydantic JSON serialisation (0.130); `-> None` for `204` (0.117) |
| Request handling | form models (0.113), query-parameter models (0.115), combining models (0.157–0.161); form default handling churn (0.147–0.162); `strict_content_type` (0.132); JSON Lines streaming (0.134); SSE (0.135); `max_body_size` (0.164) and `form_limits` (0.165) |
| Platform | FastAPI CLI `fastapi dev` / `fastapi run` (0.111); live routers (0.137); frontend serving (0.138); OpenTelemetry (0.142); Starlette 1.x / `httpx2` (0.133); security in WebSockets (0.144); 401 security (0.122); the Python floor schedule (3.8 → 3.11) |
| Project files | `requires-python` ↔ `fastapi>=` floor matrix (`pyproject-fastapi-python-floor`), missing `fastapi` lower bound, `uvicorn main:app --reload` in scripts/docs → `fastapi dev`, `pydantic<2` pins |

Rules are classified as `C1` (**exact**, behavior preserving — machine-applicable), `C3` (**check** — a rewrite you must verify, `MaybeIncorrect`), or `C4` (**guideline-only** idioms that need type or schema knowledge a syntax scanner cannot have; they appear in `guidelines list` and `explain`, never as scan findings).

## Install

The tool runs on Python 3.11+ and analyzes projects targeting any Python 3.8+ / FastAPI 0.95+ version without installing them. Its only dependency is `python-modernize` (stdlib only).

```sh
uv tool install fastapi-modernize          # or: pipx install fastapi-modernize
curl -LsSf https://raw.githubusercontent.com/inzgiba/fastapi-modernize/main/install.sh | sh
```

## Quick start

```sh
cd my-fastapi-project

fastapi-modernize                               # text report (read-only)
fastapi-modernize --format compact              # one line per finding, cargo style
fastapi-modernize --check                       # exit 1 when anything is reported
fastapi-modernize --diff --format compact       # only the lines changed in the working tree
fastapi-modernize --diff main --check           # CI gate on a PR branch
fastapi-modernize --fix --verify                # apply MachineApplicable edits, syntax-check, roll back on failure
fastapi-modernize --fix --verify --allow-maybe-incorrect --verify-cmd "pytest -q"
```

The FastAPI version is read from the declared `fastapi` requirement (`fastapi>=0.113`, `fastapi[standard]>=0.115`, Poetry / PDM / requirements), **not** from what happens to be installed; if the project has no requirement yet, pass `--assume-fastapi-version 0.165`. The Python floor comes from `requires-python` / `python_requires` / classifiers / tooling targets. Every report prints the basis it used:

```
basis: legacy-app Python 3.9 (pyproject.toml requires-python), FastAPI 0.100 (declared requirement `fastapi`); catalog covers Python 3.9-3.15, FastAPI 0.95-0.165
```

### Guidelines for agents and humans

```sh
fastapi-modernize guidelines list --impact high --format compact   # compact index for this project
fastapi-modernize guidelines list --fastapi 0.113 --class c4      # what 0.113 unlocked (form models ...)
fastapi-modernize explain annotated-params pydantic-v1-validators on-event-lifespan
fastapi-modernize why pydantic-v1-methods app/main.py:35          # why a finding is (not) here, gate by gate
```

`explain` prints the before/after example, the behavioral differences (exceptions, evaluation order, OpenAPI impact), SemVer impact, *when to keep the old form*, the `check` note, and links to the exact upstream release note or documentation page.

## Fix mode

`--fix` is opt-in and transactional:

- only `MachineApplicable` edits are applied unless `--allow-maybe-incorrect` is passed (the Pydantic v2 `.dict()` / `.parse_obj()` method rewrites, the `BaseSettings` import split, and the `Annotated` parameter migration are `MaybeIncorrect` — read their `check` notes first);
- requires a clean Git working tree (or `--allow-dirty`), applies edits leaf-first across up to four passes, and never writes a file it cannot re-parse;
- `--verify` syntax-checks every touched file and rolls everything back byte-for-byte on failure; `--verify-cmd "pytest -q"` runs your own suite instead;
- `--dry-run` shows what would change.

Fixes are written the way a careful human would: `@field_validator` gets a `@classmethod` inserted below it (v1's `@validator` implied one), `BaseSettings` is split into its own `from pydantic_settings import …` line, `ConfigDict` / `Annotated` are appended to the existing `from pydantic import …` / `from typing import …` statement, and the `Annotated` migration keeps `= ...` on a required positional parameter that follows an optional one (Python forbids a bare parameter after a defaulted one).

## Suppressing findings

- Inline, with a reason: `# fastapi-modernize: keep regex-to-pattern — the pattern uses a lookbehind` (the Rust `regex` engine Pydantic v2 uses has no lookarounds). A keep without a reason is reported as an error.
- Project-wide in `.fastapi-modernize.toml`:

  ```toml
  disable = ["orjson-response-deprecated"]
  exclude = ["app/legacy/**"]

  [keep."pydantic-v1-methods"]
  reason = "supports FastAPI < 0.100 until the 2.0 release"

  [[keep-entry]]            # written by `--write-keep --reason "..."`
  rule = "annotated-params"
  file = "app/main.py"
  fingerprint = "2d57ca4b2d57ca4b"
  reason = "initial adoption baseline"
  ```

  `--write-keep --reason "initial adoption baseline"` records the current findings once; `--check` is clean afterwards and a changed idiom (stale fingerprint) resurfaces.

- Ruff: findings whose passport maps a `same-fix` Ruff lint are hidden when that lint is suppressed with `# noqa` or `[tool.ruff.lint] ignore`; `--ruff-messages ruff.json` (from `ruff check --output-format json`) removes sites Ruff already fixed in the same run.

## Exit codes and formats

| Code | Meaning |
| --- | --- |
| `0` | clean (no unsuppressed findings) |
| `1` | findings reported (`--check`) |
| `2` | usage / config / catalog / VCS error |

Formats: `text` (default, `format 1` header), `compact` (`file:line:col: rule [since X, Applicability, fingerprint] old -> new`), `github` (`::warning file=…,line=…::` annotations), and Ruff-shaped `json` lines ending in a `modernize-summary` record.

## Use as an AI agent skill / plugin

The repository is itself a plugin for Claude Code / Codex-style agents:

```sh
claude plugin marketplace add inzgiba/fastapi-modernize
claude plugin install fastapi-modernize@fastapi-modernize
```

The `fastapi-modern-guidelines` skill triggers before writing or refactoring FastAPI code and after editing (verification), keeps context small (compact index → batched `explain` → `--diff`), and documents the `check` / `keep-when` nuances an agent must respect.

## Repository layout

```
src/fastapi_modernize/
  flavor.py              the tool flavor (FastAPI axis 0.95–0.165, Python axis, CLI name)
  inventory_data.py      curated release inventory 0.95 … 0.165 (source of catalog/inventory)
  rules/                 executable detectors (params, pydantic_v2, app_config, pyproject)
  catalog/               Open Knowledge Catalog (symlinked as ./catalog)
    entries/*.toml       rule passports (C1 / C3 / C4)
    inventory/*.toml     release inventories rendered by `xtask --flavor fastapi inventory`
    triage.toml          upstream change → rule ledger
    pyproject-rules.toml, text-rules.toml
    fixtures/<id>.py     paired legacy/modern fixtures with `#~ <id>` markers
skills/fastapi-modern-guidelines/SKILL.md
plugin.json, .claude-plugin/, .agents/plugins/
tests/                   CLI integration tests
```

## Contributing

- New rules start with the primary source (release note / docs link) in `inventory_data.py`; `uv run xtask --flavor fastapi inventory` regenerates the inventories and triage ledger. `uv run xtask --flavor fastapi check-catalog` enforces passport ↔ detector ↔ fixture parity, marker positions, byte-exact fix reproduction, idempotency, and compilation.
- Verification before any change: `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest -q`, `uv run xtask --flavor fastapi check-catalog`, `uv run fastapi-modernize --check --format compact`.
- The engine lives in [`python-modernize`](https://github.com/inzgiba/python-modernize); local development expects both checkouts side by side.

## License

Dual-licensed under MIT or Apache-2.0, at your option (`LICENSE-MIT`, `LICENSE-APACHE`).
