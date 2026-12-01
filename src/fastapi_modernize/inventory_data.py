"""Curated release inventory for FastAPI 0.95 – 0.165 (the ``xtask inventory`` data source).

Derived from the primary upstream sources — ``docs/en/docs/release-notes.md`` (every version
from 0.95.0 to 0.165.0), the per-version PyPI metadata (dependency pins, minimum Python,
Pydantic and Starlette ranges) and the FastAPI tutorial / how-to pages — and runtime-verified
against FastAPI 0.165.0 where behaviour is claimed.  ``uv run xtask inventory --flavor fastapi``
renders this table deterministically into ``catalog/inventory/*.toml`` and regenerates the
triage ledger.

Record shape: ``(slug, kind, summary, docs, items)`` with ``items = (item_kind, path, signature)``.
Kinds: ``feature`` | ``breaking`` | ``deprecated`` | ``removed`` | ``security`` | ``note``.
"""

NOTES = "https://fastapi.tiangolo.com/release-notes/#{}"
DOCS = "https://fastapi.tiangolo.com/{}"


def _notes(version: str) -> str:
    return NOTES.format(version.replace(".", "-"))


V: dict[str, list[tuple]] = {}

V["0.95"] = [
    (
        "annotated_params",
        "feature",
        "Annotated support for query/path/header/cookie/body parameters, dependencies, security and WebSockets (replaces `= Depends(...)` / `= Query(...)` defaults)",
        _notes("0.95.0"),
        [("syntax", "Annotated", "q: Annotated[str, Query(max_length=50)]")],
    ),
    (
        "annotated_dependencies",
        "feature",
        "Shared dependencies as `UserDep = Annotated[User, Depends(get_current_user)]`",
        DOCS.format("tutorial/dependencies/"),
        [("syntax", "Annotated", "Annotated[User, Depends(...)]")],
    ),
]
V["0.97"] = [
    (
        "websocket_dependencies",
        "feature",
        "`dependencies=` on WebSocket routes; `WebSocketRequestValidationError` handler",
        _notes("0.97.0"),
        [("arg", "fastapi.APIRouter.websocket", "dependencies=[...]")],
    ),
]
V["0.98"] = [
    (
        "app_redirect_slashes",
        "feature",
        "`FastAPI(redirect_slashes=False)` at app level",
        _notes("0.98.0"),
        [("arg", "fastapi.FastAPI", "redirect_slashes=True")],
    ),
]
V["0.99"] = [
    (
        "openapi_31",
        "breaking",
        "OpenAPI 3.1.0 (JSON Schema 2020-12) by default; Swagger UI 5; optional fields use anyOf instead of nullable",
        _notes("0.99.0"),
        [("attr", "fastapi.FastAPI.openapi_version", "3.1.0")],
    ),
    (
        "webhooks",
        "feature",
        "`app.webhooks` for documenting webhooks",
        _notes("0.99.0"),
        [("attr", "fastapi.FastAPI.webhooks", "")],
    ),
    (
        "example_deprecated",
        "deprecated",
        "`example=` deprecated on Body and params in favour of `examples=[...]`",
        _notes("0.99.0"),
        [("arg", "fastapi.Body", "examples=[...]")],
    ),
]
V["0.100"] = [
    (
        "pydantic_v2",
        "breaking",
        "Pydantic v2 support (v1 or v2); params accept Pydantic `Field()` arguments",
        _notes("0.100.0"),
        [("dep", "pydantic", ">=1.7.4,<3.0.0")],
    ),
    (
        "regex_deprecated",
        "deprecated",
        "`regex=` deprecated on params in favour of `pattern=`",
        _notes("0.100.0"),
        [("arg", "fastapi.Query", "pattern=...")],
    ),
]
V["0.101"] = [
    (
        "pydantic_serialisation",
        "feature",
        "Responses use Pydantic's serialisation mode; `computed_field` supported; correct `required` in response schemas",
        _notes("0.101.0"),
        [],
    ),
]
V["0.102"] = [
    (
        "separate_input_output_schemas",
        "feature",
        "`FastAPI(separate_input_output_schemas=False)` to keep a single schema for models used as input and output (default True: `Item-Input` / `Item-Output`)",
        DOCS.format("how-to/separate-openapi-schemas/"),
        [("arg", "fastapi.FastAPI", "separate_input_output_schemas=True")],
    ),
]
V["0.103"] = [
    (
        "openapi_examples",
        "feature",
        "`Body(openapi_examples={...})` places examples in the OpenAPI operation (vs `examples=[...]` inside JSON Schema)",
        DOCS.format("tutorial/schema-extra-example/"),
        [("arg", "fastapi.Body", "openapi_examples={...}")],
    ),
]
V["0.104"] = [
    (
        "python_38",
        "breaking",
        "Python 3.7 support dropped",
        _notes("0.104.0"),
        [("meta", "requires-python", ">=3.8")],
    ),
    (
        "on_event_deprecated",
        "deprecated",
        "`@app.on_event` formally deprecated (`DeprecationWarning`); use `lifespan`",
        DOCS.format("advanced/events/"),
        [("method", "fastapi.FastAPI.on_event", "on_event(event_type)")],
    ),
]
V["0.105"] = [
    (
        "annotated_multiple",
        "feature",
        "Multiple Annotated annotations allowed, e.g. `Annotated[str, Field(), Query()]`",
        _notes("0.105.0"),
        [("syntax", "Annotated", "Annotated[str, Field(), Query()]")],
    ),
]
V["0.106"] = [
    (
        "yield_dependencies",
        "breaking",
        "Dependencies with `yield`: exit code runs after the response is sent; raising `HTTPException` after `yield` can still change the response",
        DOCS.format("tutorial/dependencies/dependencies-with-yield/"),
        [("syntax", "yield", "def dep(): ... yield ... ")],
    ),
]
V["0.110"] = [
    (
        "yield_rethrow",
        "breaking",
        "`except` in a `yield` dependency must re-raise, otherwise memory leaks on unhandled exceptions",
        DOCS.format("tutorial/dependencies/dependencies-with-yield/"),
        [("syntax", "raise", "except SomeException: raise")],
    ),
    (
        "pydantic_110",
        "note",
        "Pydantic v2 installed by default (v1 still supported until 0.126)",
        _notes("0.110.0"),
        [("dep", "pydantic", ">=1.7.4,<3.0.0")],
    ),
]
V["0.111"] = [
    (
        "fastapi_cli",
        "feature",
        "FastAPI CLI: `fastapi dev` (reload, 127.0.0.1, FASTAPI_ENV=development) and `fastapi run` (production) replace `uvicorn main:app --reload`",
        DOCS.format("fastapi-cli/"),
        [("cli", "fastapi", "fastapi dev [FILE]")],
    ),
    (
        "orjson_ujson_optional",
        "note",
        "`orjson` / `ujson` removed from default dependencies",
        _notes("0.111.1"),
        [],
    ),
]
V["0.112"] = [
    (
        "standard_extra",
        "feature",
        "`fastapi[standard]` extra and `python -m fastapi`",
        DOCS.format("fastapi-cli/"),
        [("extra", "fastapi", "standard")],
    ),
    (
        "nested_lifespan",
        "feature",
        "`include_router` merges nested lifespans",
        _notes("0.112.2"),
        [],
    ),
]
V["0.113"] = [
    (
        "form_models",
        "breaking",
        "Form models: `data: Annotated[FormData, Form()]`",
        DOCS.format("tutorial/request-form-models/"),
        [("syntax", "Annotated", "Annotated[Model, Form()]")],
    ),
]
V["0.114"] = [
    (
        "form_models_forbid",
        "feature",
        '`model_config = {"extra": "forbid"}` forbids extra form fields for form models',
        DOCS.format("tutorial/request-form-models/"),
        [],
    ),
]
V["0.115"] = [
    (
        "param_models",
        "breaking",
        "Query / Header / Cookie parameter models: `Annotated[FilterParams, Query()]`",
        DOCS.format("tutorial/query-param-models/"),
        [("syntax", "Annotated", "Annotated[Model, Query()]")],
    ),
    (
        "oauth2_refresh_url",
        "feature",
        "`OAuth2PasswordBearer(refresh_url=...)` (0.115.13); custom validators in Annotated (0.115.11); `convert_underscores=False` in header models (0.115.12)",
        DOCS.format("advanced/security/oauth2-scopes/"),
        [("arg", "fastapi.security.OAuth2PasswordBearer", "refresh_url=...")],
    ),
    ("form_unions", "feature", "Unions in `Form` (0.115.14)", _notes("0.115.14"), []),
]
V["0.116"] = [
    (
        "fastapi_deploy",
        "feature",
        "`fastapi deploy` (FastAPI Cloud CLI in `[standard]`); `[standard-no-fastapi-cloud-cli]` extra",
        DOCS.format("fastapi-cli/"),
        [("cli", "fastapi", "fastapi deploy")],
    ),
]
V["0.117"] = [
    (
        "return_none",
        "feature",
        "`-> None` return type for bodiless responses; `FastAPI(openapi_external_docs=...)`",
        _notes("0.117.0"),
        [("arg", "fastapi.FastAPI", "openapi_external_docs=...")],
    ),
]
V["0.118"] = [
    (
        "streaming_closes_deps",
        "breaking",
        "`StreamingResponse` closes `yield` dependencies / `UploadFile`s after the response finishes",
        _notes("0.118.0"),
        [],
    ),
    (
        "python_314",
        "note",
        "Python 3.14 support (0.118.3)",
        _notes("0.118.3"),
        [("meta", "requires-python", ">=3.8")],
    ),
]
V["0.120"] = [
    (
        "annotated_doc",
        "breaking",
        "New dependency `annotated-doc` replaces `typing_extensions.Doc`",
        _notes("0.120.0"),
        [("dep", "annotated-doc", ">=0.0.2")],
    ),
]
V["0.121"] = [
    (
        "dependency_scope",
        "breaking",
        '`Depends(..., scope="function" | "request")`; `Depends()` / `Security()` hashable',
        _notes("0.121.0"),
        [("arg", "fastapi.Depends", "scope=None")],
    ),
]
V["0.122"] = [
    (
        "security_401",
        "breaking",
        "Integrated security utilities return 401 + `WWW-Authenticate` (was 403); override `make_not_authenticated_error()` to restore",
        DOCS.format("how-to/authentication-error-status-code/"),
        [("method", "fastapi.security.HTTPBearer.make_not_authenticated_error", "")],
    ),
    (
        "scope_propagation",
        "feature",
        "Hierarchical security scope propagation (0.122.1)",
        _notes("0.122.1"),
        [],
    ),
]
V["0.125"] = [
    (
        "python_39",
        "breaking",
        "Python 3.8 support dropped",
        _notes("0.125.0"),
        [("meta", "requires-python", ">=3.9")],
    ),
]
V["0.126"] = [
    (
        "pydantic_v2_only",
        "breaking",
        "Pydantic v1 support dropped (`pydantic>=2.7.0`)",
        _notes("0.126.0"),
        [("dep", "pydantic", ">=2.7.0")],
    ),
]
V["0.127"] = [
    (
        "pydantic_v1_deprecated",
        "deprecated",
        "Deprecation warnings for `pydantic.v1` (0.127.0); `FastAPIDeprecationWarning` class (0.127.1)",
        _notes("0.127.1"),
        [("class", "fastapi.exceptions.FastAPIDeprecationWarning", "")],
    ),
]
V["0.128"] = [
    (
        "pydantic_v1_removed",
        "removed",
        "`pydantic.v1` removed: importing raises `PydanticV1NotSupportedError`",
        _notes("0.128.0"),
        [("module", "pydantic.v1", "removed")],
    ),
    (
        "type_alias_type",
        "feature",
        "PEP 695 `TypeAliasType` support; `Response` as a dependency annotation (0.128.2); `on_event` re-implemented in FastAPI for Starlette 1.x (0.128.3)",
        _notes("0.128.3"),
        [],
    ),
]
V["0.129"] = [
    (
        "python_310",
        "breaking",
        "Python 3.9 support dropped",
        _notes("0.129.0"),
        [("meta", "requires-python", ">=3.10")],
    ),
]
V["0.130"] = [
    (
        "pydantic_json_serialisation",
        "breaking",
        "JSON responses are serialised by Pydantic (Rust) when a return type or `response_model` exists; do not declare `response_class` for performance",
        _notes("0.130.0"),
        [],
    ),
]
V["0.131"] = [
    (
        "orjson_ujson_deprecated",
        "deprecated",
        "`ORJSONResponse` / `UJSONResponse` emit `FastAPIDeprecationWarning`",
        _notes("0.131.0"),
        [
            ("class", "fastapi.responses.ORJSONResponse", ""),
            ("class", "fastapi.responses.UJSONResponse", ""),
        ],
    ),
]
V["0.132"] = [
    (
        "strict_content_type",
        "breaking",
        "`FastAPI(strict_content_type=True)` by default: JSON bodies need a JSON `Content-Type`",
        DOCS.format("advanced/strict-content-type/"),
        [("arg", "fastapi.FastAPI", "strict_content_type=True")],
    ),
]
V["0.133"] = [
    (
        "starlette_1",
        "note",
        "Starlette 1.0.0+ allowed (upper bound removed); `TestClient` needs the `httpx2` package on Starlette 1.x",
        _notes("0.133.0"),
        [("dep", "starlette", ">=0.40.0")],
    ),
]
V["0.134"] = [
    (
        "json_lines_streaming",
        "breaking",
        "JSON Lines and binary streaming with `yield`: `async def f() -> AsyncIterable[Item]` (content type `application/jsonl`)",
        DOCS.format("tutorial/stream-json-lines/"),
        [("syntax", "AsyncIterable", "async def f() -> AsyncIterable[Item]: yield item")],
    ),
    (
        "python_310_confirmed",
        "note",
        "Python floor is 3.10 since 0.134.0",
        _notes("0.134.0"),
        [("meta", "requires-python", ">=3.10")],
    ),
]
V["0.135"] = [
    (
        "sse",
        "breaking",
        "Server-Sent Events: `from fastapi.sse import EventSourceResponse, ServerSentEvent`",
        DOCS.format("tutorial/server-sent-events/"),
        [
            ("class", "fastapi.sse.EventSourceResponse", ""),
            (
                "class",
                "fastapi.sse.ServerSentEvent",
                "ServerSentEvent(data=..., event=..., id=..., retry=...)",
            ),
        ],
    ),
]
V["0.136"] = [
    ("free_threaded", "note", "Free-threaded Python 3.14t support", _notes("0.136.0"), []),
]
V["0.137"] = [
    (
        "routers_live",
        "breaking",
        "`APIRouter` / `APIRoute` instances preserved on `include_router` (routes no longer copied); use `fastapi.routing.iter_route_contexts(app.routes)`; avoid mutating `router.routes` after inclusion",
        DOCS.format("tutorial/bigger-applications/"),
        [("fn", "fastapi.routing.iter_route_contexts", "iter_route_contexts(routes)")],
    ),
]
V["0.138"] = [
    (
        "frontend",
        "breaking",
        '`app.frontend("/", directory="dist", fallback="auto")` serves a frontend build with SPA fallback (GET/HEAD accepting HTML); `router.frontend(...)`',
        DOCS.format("tutorial/frontend/"),
        [
            (
                "method",
                "fastapi.FastAPI.frontend",
                "frontend(path, *, directory, fallback=..., check_dir=...)",
            )
        ],
    ),
]
V["0.139"] = [
    (
        "frontend_dependencies",
        "feature",
        "Router and app dependencies apply to frontend responses (0.139.0); dotted paths and thread-safe router building (0.139.1 / 0.139.2)",
        _notes("0.139.2"),
        [],
    ),
]
V["0.140"] = [
    (
        "streaming_fixes",
        "feature",
        "Memory / performance fixes in dependencies; `include_router` stream types, `exclude_defaults`, SSE line splitting fixes",
        _notes("0.140.13"),
        [],
    ),
]
V["0.141"] = [
    (
        "frontend_check_dir",
        "feature",
        '`frontend(check_dir="auto")`',
        _notes("0.141.0"),
        [("arg", "fastapi.FastAPI.frontend", 'check_dir="auto"')],
    ),
]
V["0.142"] = [
    (
        "opentelemetry",
        "breaking",
        "Native OpenTelemetry: `FastAPI(telemetry={...})`; `opentelemetry-api` becomes a required dependency",
        DOCS.format("advanced/opentelemetry/"),
        [("arg", "fastapi.FastAPI", "telemetry={...}")],
    ),
]
V["0.143"] = [
    (
        "otel_opt_in",
        "breaking",
        'Automatic OTel exporter setup is opt-in: `FASTAPI_OTEL_AUTO_CONFIGURE=true` or `telemetry={"auto_configure": True}`; `[standard]` ships `httpx2` (0.143.4)',
        DOCS.format("advanced/opentelemetry/"),
        [("arg", "fastapi.FastAPI.telemetry", "auto_configure=False")],
    ),
]
V["0.144"] = [
    (
        "websocket_security",
        "feature",
        "WebSocket support in security dependencies",
        _notes("0.144.0"),
        [],
    ),
]
V["0.145"] = [
    (
        "openapi_prefix_removed",
        "removed",
        "`FastAPI(openapi_prefix=...)` and arbitrary `**extra` kwargs removed (`TypeError`)",
        _notes("0.145.0"),
        [("arg", "fastapi.FastAPI", "openapi_prefix (removed)")],
    ),
]
V["0.146"] = [
    (
        "root_path_deprecated",
        "deprecated",
        "`FastAPI(root_path=...)` emits `FastAPIDeprecationWarning`; use `fastapi run --root-path /api/v1`",
        DOCS.format("advanced/behind-a-proxy/"),
        [("arg", "fastapi.FastAPI", "root_path (deprecated)")],
    ),
]
V["0.147"] = [
    (
        "form_defaults_147",
        "breaking",
        "Omitted boolean form fields become `False` (reverted in 0.162.0)",
        _notes("0.147.0"),
        [],
    ),
]
V["0.149"] = [
    (
        "form_empty_values",
        "breaking",
        "Empty scalar values count as missing in form models",
        _notes("0.149.0"),
        [],
    ),
]
V["0.150"] = [
    (
        "form_file_inputs",
        "breaking",
        "Unselected browser file inputs count as missing",
        _notes("0.150.0"),
        [],
    ),
]
V["0.151"] = [
    (
        "json_null_vs_omitted",
        "breaking",
        "JSON `null` distinguished from omitted body values",
        _notes("0.151.0"),
        [],
    ),
]
V["0.155"] = [
    (
        "param_extra_removed",
        "removed",
        "`**extra` removed from `Query` / `Body` / `Form` / `File` / `Header` / `Cookie` / `Path` (`TypeError`)",
        _notes("0.155.0"),
        [("arg", "fastapi.Query", "**extra (removed)")],
    ),
]
V["0.157"] = [
    (
        "combine_param_models",
        "feature",
        "Combine several Query / Header / Cookie parameter models in one endpoint (0.157); combine form models (0.158); optional models via `Annotated[Model | None, Query()] = None` (0.159); unions of form models with `Form(discriminator=...)` (0.161)",
        DOCS.format("tutorial/query-param-models/"),
        [],
    ),
]
V["0.162"] = [
    (
        "form_defaults_restored",
        "breaking",
        "Omitted boolean form fields are required again; declared defaults apply (restores pre-0.147 behaviour)",
        _notes("0.162.0"),
        [],
    ),
    (
        "python_311",
        "breaking",
        "Python 3.10 support dropped (0.162.6); Python 3.15 support (0.162.3); AnyIO >= 4.1 (0.162.4)",
        _notes("0.162.6"),
        [("meta", "requires-python", ">=3.11")],
    ),
]
V["0.163"] = [
    (
        "max_concurrency",
        "breaking",
        "`Depends(dep, max_concurrency=N)` (keyword-only)",
        _notes("0.163.0"),
        [("arg", "fastapi.Depends", "max_concurrency=None")],
    ),
]
V["0.164"] = [
    (
        "max_body_size",
        "breaking",
        "`max_body_size=<bytes>` on `FastAPI`, `APIRouter`, `include_router()` and the route decorator; exceeding returns 413; Starlette >= 1.6.0",
        DOCS.format("advanced/request-body-limits/"),
        [("arg", "fastapi.FastAPI", "max_body_size=None")],
    ),
]
V["0.165"] = [
    (
        "form_limits",
        "breaking",
        '`form_limits={"max_fields": 1000, "max_files": 1000, "max_part_size": ...}` on the same locations; exceeding returns 400',
        DOCS.format("advanced/request-body-limits/"),
        [("arg", "fastapi.FastAPI", "form_limits=None")],
    ),
]

FILES = {"fastapi": V}

# Minimum Python required by FastAPI release ranges (per-version PyPI metadata).
PYTHON_FLOORS: list[tuple[str, str]] = [
    ("0.104", "3.8"),
    ("0.125", "3.9"),
    ("0.134", "3.10"),
    ("0.162.6", "3.11"),
]

TRIAGE_TITLE = "FastAPI 0.95..=0.165"

NEEDS_TYPES: set[str] = {
    "0.115::feature::param_models",
    "0.113::breaking::form_models",
    "0.134::breaking::json_lines_streaming",
}
OUT_OF_SCOPE: set[str] = {
    "0.136::note::free_threaded",
    "0.118::note::python_314",
    "0.110::note::pydantic_110",
    "0.111::note::orjson_ujson_optional",
    "0.134::note::python_310_confirmed",
    "0.139::feature::frontend_dependencies",
    "0.122::feature::scope_propagation",
    "0.115::feature::form_unions",
}


def classify(entry_id: str, since: str, kind: str, feature: str) -> tuple[str, str]:
    if entry_id in NEEDS_TYPES:
        return (
            "needs-types",
            "framework convenience that needs receiver / model type resolution (C4 guideline documents the idiom)",
        )
    if entry_id in OUT_OF_SCOPE or kind in ("note", "meta"):
        return (
            "out-of-scope",
            "dependency, platform, or packaging change with no source-level idiom",
        )
    if kind in ("breaking", "removed", "deprecated"):
        return (
            "no-old-form",
            "behaviour or packaging change without a single universal legacy idiom (see the matching rule or guideline)",
        )
    return "no-old-form", "net-new framework capability (C0: no universal legacy idiom)"
