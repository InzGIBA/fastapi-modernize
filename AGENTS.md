# Development Guidelines (`AGENTS.md`)

`fastapi-modernize` is a FastAPI modernization knowledge catalog, AI agent skill, and fast read-only AST scanner built on the `python-modernize` **engine** (the sibling repository `../python-modernize`, a zero-dependency stdlib-only package). It knows FastAPI **0.95 – 0.165** and the Pydantic **v1 → v2** migration those releases require.

## Repository Structure

- `src/fastapi_modernize/flavor.py` — the `ToolFlavor`: primary version axis `fastapi` (`--assume-fastapi-version`, coverage 0.95 – 0.165), secondary axis `python`, package/catalog/rules locations, CLI name.
- `src/fastapi_modernize/rules/` — executable detectors bound 1:1 to `track = "ast"` passports by `id`: `params.py` (`annotated-params`, `example-to-examples`, `regex-to-pattern`, `on-event-lifespan`, `yield-dep-rethrow`, `param-extra-kwargs`), `pydantic_v2.py` (`pydantic-v1-validators`, `-config`, `-methods`, `-imports`, `-namespace`, `-field-args`), `app_config.py` (`fastapi-constructor-kwargs`, `orjson-response-deprecated`), `pyproject.py` (`fastapi_python_floor`, `fastapi_lower_bound` detectors), `_util.py` (FastAPI / Pydantic symbol tables and shared matchers).
- `src/fastapi_modernize/inventory_data.py` — the curated release inventory for every FastAPI version from 0.95 to 0.165 (`(slug, kind, summary, docs, items)` records derived from `docs/en/docs/release-notes.md`, per-version PyPI metadata, and the FastAPI / Pydantic docs). `uv run xtask --flavor fastapi inventory` renders it into `catalog/inventory/*.toml` and regenerates `catalog/triage.toml`.
- `src/fastapi_modernize/catalog/` (symlinked as `catalog/` at the repository root) — the Open Knowledge Catalog: `entries/0.95-0.115.toml` + `entries/0.116-0.165.toml` passports (C1/C3 executable, C4 guideline-only), `inventory/0.95.toml`…`0.165.toml`, `triage.toml`, `pyproject-rules.toml`, `text-rules.toml`, and paired `fixtures/<id>.py` / `<id>.fixed.py`.
- `skills/fastapi-modern-guidelines/SKILL.md` — the user-facing agent skill (symlinked into `.agents/skills/` and packaged by `.claude-plugin/`, `.agents/plugins/`, and `plugin.json`).
- `tests/` — pytest suite (CLI integration over temporary FastAPI projects: gating by declared `fastapi>=` range, Pydantic v2 rewrites, `Annotated` migration, `--fix` transactionality, diff scoping, `explain` / `why` / `guidelines`).

## Toolchain & Dependency Constraints

- **Runtime**: Python `>=3.11`; the only dependency is `python-modernize` (stdlib only). Never add runtime dependencies. Local development resolves the engine from `../python-modernize` via `[tool.uv.sources]`; release builds use the PyPI requirement.
- **Development**: `uv` (`uv sync`), `pytest`, `ruff`. The xtask used for catalog maintenance lives in the engine checkout (`uv run xtask --flavor fastapi …`; `--flavor` must precede the subcommand).
- **Engine changes**: detector needs that the engine cannot express are fixed in `python-modernize`, never worked around here; engine PRs must keep `uv run xtask check-catalog` green for the engine and `uv run xtask --flavor fastapi check-catalog` green here.
- **Language & License**: All code, diagnostics, documentation, comments, and rule explanations are written in English. Dual-licensed under `MIT OR Apache-2.0`.

## Required Verification Commands

Run all checks before completing any change (from this directory):

```sh
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv run xtask --flavor fastapi check-catalog
uv run fastapi-modernize --check --format compact          # dogfood: clean on its own sources
```

## Catalog Authoring Principles

- Derive every rule from primary upstream sources: `docs/en/docs/release-notes.md` for the exact version, the per-version PyPI metadata for Python / Pydantic / Starlette floors, the FastAPI tutorial and how-to pages, and the Pydantic v2 migration guide. Never guess a version — if a release note does not state it, the rule does not ship.
- `since` is the **FastAPI** version that makes the idiom available (or the removal version for `C1` rules); `py-since` is set only when the modern form needs a newer interpreter (`Annotated` → 3.9). A rule fires only when the project's declared `fastapi>=` lower bound (or `--assume-fastapi-version`) is at or after `since`: a project that still supports `fastapi>=0.100` must not be told that `on_event` is deprecated.
- Every executable `ast` rule needs a 1:1 detector in `src/fastapi_modernize/rules/`, a `catalog/fixtures/<id>.py` with `#//@ python: X.Y` / `#//@ fastapi: 0.NNN` directives, at least one `#~ <id>` marker (one marker per expected finding on that line) and unmarked negative twins, and a `<id>.fixed.py` whenever it emits replacements. `uv run xtask --flavor fastapi check-catalog` enforces marker positions, byte-for-byte fix reproduction, idempotency, and compilation.
- Prefer exact rewrites (`C1`) over checks (`C3`); a detector must call `ctx.reject(node, reason)` on every early return so `why` can explain a missing finding. Never weaken the `MachineApplicable` preconditions to make a fixture pass — a rewrite that cannot be proven safe is `MaybeIncorrect` with a `check` note.
- Pydantic v1 rewrites that touch receiver types (`.dict()`, `.json()`, `.copy()`) must require a proven model receiver (class, `self`/`cls`, or a name bound by `Model(...)` / `Model.parse_obj(...)` exactly once in its scope) — plain dicts use `.copy()` too.
- Do not commit untracked local scratch directories or ignored paths (`specs/`, `.venv/`, `dist/`).
