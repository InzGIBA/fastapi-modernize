"""FastAPI application / response-class rules for removed or deprecated constructor arguments."""

import ast

from python_modernize.engine.context import Tri
from python_modernize.engine.rule import Rule, rule
from python_modernize.engine.version import Version


def _is_fastapi_app_call(ctx, node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Call)
        and ctx.resolves_to(node.func, "fastapi.FastAPI", "fastapi.applications.FastAPI") is Tri.YES
    )


@rule
class FastapiConstructorKwargs(Rule):
    """``FastAPI(openapi_prefix=...)`` (removed 0.145), ``FastAPI(root_path=...)`` (deprecated 0.146), ``FastAPI(**extra)`` (removed 0.145)."""

    id = "fastapi-constructor-kwargs"
    roots = (ast.Call,)
    needles = ("FastAPI",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if not _is_fastapi_app_call(ctx, node):
            return
        version = ctx.version("fastapi")
        for kw in node.keywords:
            if kw.arg == "openapi_prefix":
                ctx.emit(
                    self,
                    node,
                    span=ctx.span(kw),
                    message="`FastAPI(openapi_prefix=...)` was removed in FastAPI 0.145 (`TypeError`): mount the sub-application or use `root_path` / a reverse proxy",
                )
            elif kw.arg == "root_path" and (version is None or version >= Version((0, 146))):
                ctx.emit(self, node, span=ctx.span(kw)).check(
                    "`FastAPI(root_path=...)` is deprecated since FastAPI 0.146: run `fastapi run --root-path /api/v1` (or `root_path` in `[tool.fastapi]` / the ASGI server)",
                    verified_by="reading",
                )
            elif kw.arg is None:
                ctx.emit(
                    self,
                    node,
                    span=ctx.span(kw),
                    message="`FastAPI(**extra)` was removed in FastAPI 0.145 (`TypeError`): pass only documented keyword arguments",
                )


@rule
class OrjsonResponseDeprecated(Rule):
    """``from fastapi.responses import ORJSONResponse`` / ``UJSONResponse`` are deprecated since 0.131 (Pydantic serialises JSON in Rust)."""

    id = "orjson-response-deprecated"
    roots = (ast.ImportFrom, ast.Attribute)
    needles = ("JSONResponse",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and node.module in ("fastapi.responses", "fastapi")
        ):
            for alias in node.names:
                if alias.name in ("ORJSONResponse", "UJSONResponse"):
                    ctx.emit(
                        self,
                        node,
                        span=ctx.span(alias),
                        message=f"`{alias.name}` is deprecated since FastAPI 0.131 (`FastAPIDeprecationWarning`): drop it — JSON responses are serialised by Pydantic when a return type or `response_model` exists",
                    )
        elif (
            isinstance(node, ast.Attribute)
            and node.attr in ("ORJSONResponse", "UJSONResponse")
            and ctx.resolves_to(
                node,
                "fastapi.responses.ORJSONResponse",
                "fastapi.responses.UJSONResponse",
                "fastapi.ORJSONResponse",
                "fastapi.UJSONResponse",
            )
            is Tri.YES
        ):
            ctx.emit(
                self,
                node,
                message=f"`{node.attr}` is deprecated since FastAPI 0.131: drop the custom response class",
            )
