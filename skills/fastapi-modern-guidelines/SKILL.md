---
name: fastapi-modern-guidelines
description: Consults the version-accurate FastAPI modernization catalog (`fastapi-modernize guidelines` + `explain`) before writing or refactoring FastAPI code (Annotated params, Pydantic v2 models, lifespan, OpenAPI 3.1, dependencies, security) and verifies changed lines with `fastapi-modernize --diff` after editing.
---

# FastAPI Modern Guidelines (`fastapi-modernize`)

Use this three-step progressive-disclosure workflow whenever writing new FastAPI code, upgrading a project's `fastapi` requirement, migrating Pydantic v1 models, or reviewing a FastAPI PR. It keeps context small while covering **the whole FastAPI 0.95 – 0.165 modernization surface** — AST-detectable idioms (`C1`, `C3`) *and* type-/schema-dependent idioms (`C4`) that syntax-only scanners cannot auto-detect. Every rule is gated on the project's **declared FastAPI range** (and Python floor), so a project on `fastapi>=0.100` is never told to use a 0.155-only feature.

Requires the `fastapi-modernize` CLI (`fastapi-modernize --version`). If it is not installed yet, install it with `uv tool install fastapi-modernize` (or `pipx install fastapi-modernize`); it analyzes projects targeting Python 3.8+ and FastAPI 0.95+ without installing them.

## Step 1 — Load the Compact Index (Before Writing Code)

Run `fastapi-modernize guidelines list` inside the target project so the declared `fastapi` requirement (or `--assume-fastapi-version`) and `requires-python` select the applicable entries. Start with `--impact high --format compact` to stay compact and avoid extra tool turns:

```sh
fastapi-modernize guidelines list --impact high --format compact
```

- When upgrading across a window of releases, filter with `--since 0.113` (form models, param models) or `--since 0.130` (Pydantic JSON serialisation, SSE, request limits) instead of loading everything.
- For the type-wall idioms (`Annotated` dependencies, `Depends(scope=)`, separate input/output schemas, SSE, `max_concurrency` / `max_body_size`), inspect `--class c4 --impact high --format compact`.
- Machine-readable output is available via `--format json`.

## Step 2 — Pull Full Details in One Batched Call

Select the 3–8 rule IDs relevant to the code you are about to write or review, then fetch **all** of their before/after examples, behavioral edge cases, OpenAPI impact, `keep-when` notes, and upstream docs links in **a single batched call**:

```sh
fastapi-modernize explain annotated-params pydantic-v1-validators pydantic-v1-config on-event-lifespan dependency-scope
```

Apply the modern forms directly while respecting each rule's `When to keep old form` and `Behavioral differences` notes (for example: a required positional parameter that follows an optional one must keep `= ...` after the `Annotated` migration, and `lifespan` cannot be mixed with `on_event`).

## Step 3 — Verify Changed Lines Once After Editing

After making edits, run the fast read-only AST scanner on your diff (never touches the working tree or `.git/index`) — batch it in the same verification shell command as `pytest` / `ruff check` to minimize round-trips:

```sh
fastapi-modernize --diff --format compact
```

- When reviewing or modernizing a PR branch against a base branch, scope strictly to the branch diff with `fastapi-modernize --diff <base> --format compact` (e.g. `--diff main`).
- Apply machine-applicable fixes transactionally with `fastapi-modernize --fix --verify` (syntax check by default; `--verify-cmd "pytest -q"` runs your tests) and roll back automatically on failure. `Pydantic v1 -> v2` method/validator/`Config` rewrites and the `Annotated` parameter migration are `MaybeIncorrect`: pass `--allow-maybe-incorrect` once the `check` notes have been read.
- If a site is intentionally kept in the older form (a regex with lookarounds, a project that still supports FastAPI < 0.100), add a reasoned inline keep (`# fastapi-modernize: keep <rule-id> — <reason>`) or record it in `.fastapi-modernize.toml` via `--write-keep --reason "..."`.
- If a rule did not fire where expected, inspect the exact rejection gate with `fastapi-modernize why <rule-id> <file>:<line>` (the usual answer is the version gate: the declared `fastapi>=` range still allows releases where the idiom is valid — raise the lower bound or pass `--assume-fastapi-version`).
- For CI enforcement, run `fastapi-modernize --diff origin/main --check` (exits `0` clean, `1` findings, `2` error).
