"""FastAPI parameter / dependency rules (``Annotated`` migration, deprecated keywords, lifespan)."""

import ast

from python_modernize.engine.context import Tri
from python_modernize.engine.rule import Edit, Rule, Suggestion, rule

from fastapi_modernize.rules._util import (
    DEPENDENCY_MARKERS,
    PARAM_MARKERS,
    call_args_text,
    default_for,
    ensure_typing_import,
    has_star,
    is_route_handler,
    keyword_name_edit,
    param_call,
    referenced_as_dependency,
)


def _fix(message: str, edits: tuple[Edit, ...], display: str | None = None) -> Suggestion:
    return Suggestion(message, edits, "expr", (), (), display)


@rule
class AnnotatedParams(Rule):
    """``q: str = Query("x")`` -> ``q: Annotated[str, Query()] = "x`` (FastAPI 0.95, PEP 593)."""

    id = "annotated-params"
    roots = (ast.FunctionDef, ast.AsyncFunctionDef)
    needles = ("import",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        func = node
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return
        relevant = is_route_handler(ctx, func) or referenced_as_dependency(ctx, func)
        if not relevant:
            return
        args = [*func.args.posonlyargs, *func.args.args, *func.args.kwonlyargs]
        found = False
        # Python forbids a positional parameter without a default after one with a default;
        # `Annotated` moves `Query("x")` to `= "x"` and `Depends(...)` to no default at all,
        # so a required positional parameter that follows a defaulted one must keep `= ...`.
        needs_ellipsis: set[ast.arg] = set()
        seen_default = False
        for arg in [*func.args.posonlyargs, *func.args.args]:
            default = default_for(func, arg)
            is_marker = param_call(ctx, default, *PARAM_MARKERS) is not None
            has_default = default is not None and (
                moved_default(ctx, default) is not None if is_marker else True
            )
            if has_default:
                seen_default = True
            elif seen_default:
                needs_ellipsis.add(arg)
        for arg in args:
            default = default_for(func, arg)
            marker = param_call(ctx, default, *PARAM_MARKERS) if default is not None else None
            if marker is None or arg.annotation is None:
                continue
            found = True
            if has_star(default):
                ctx.reject(
                    func,
                    f"`{marker}(...)` uses `*args`/`**kwargs`, so the default cannot be moved into `Annotated`",
                )
                continue
            assert isinstance(default, ast.Call)
            spelling, import_edits = ensure_typing_import(ctx, "Annotated", arg)
            annotation = ctx.segment(arg.annotation)
            note = None
            if marker in DEPENDENCY_MARKERS:
                inner = f"{marker}({call_args_text(ctx, default)})"
                replacement = f"{arg.arg}: {spelling}[{annotation}, {inner}]"
            else:
                default_text = moved_default(ctx, default)
                rest = (
                    call_args_text(ctx, default, drop_first=True)
                    if default.args
                    else call_args_text(ctx, default, drop={"default"})
                )
                inner = f"{marker}({rest})"
                replacement = f"{arg.arg}: {spelling}[{annotation}, {inner}]"
                if default_text is not None:
                    replacement += f" = {default_text}"
                    note = 'verify the moved default (`Query("x")` -> `= "x"`) keeps the same required/optional semantics and that multiple `Body` params stay embedded as before'
            if arg in needs_ellipsis and (
                marker in DEPENDENCY_MARKERS or moved_default(ctx, default) is None
            ):
                replacement += " = ..."
                note = "a required positional parameter after an optional one keeps `= ...` (FastAPI reads Ellipsis as required)"
            start = ctx.span(arg).start.offset
            end = ctx.span(default).end.offset
            edits: tuple[Edit, ...] = (Edit(start, end, replacement), *import_edits)
            builder = ctx.emit(
                self,
                func,
                span=ctx.span(arg),
                suggestion=_fix(
                    "move the marker into `Annotated` and keep the default after `=`",
                    edits,
                    display=replacement,
                ),
            )
            if note:
                builder.check(note, verified_by="build")
        if not found:
            ctx.reject(
                func, "no parameter uses a FastAPI marker (`Query`, `Depends`, ...) as its default"
            )


@rule
class ExampleToExamples(Rule):
    """``Query(example="e")`` -> ``Query(examples=["e"])`` (deprecated since FastAPI 0.99)."""

    id = "example-to-examples"
    roots = (ast.Call,)
    needles = ("example",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        marker = param_call(ctx, node, *PARAM_MARKERS)
        if marker is None:
            return
        for kw in node.keywords:  # type: ignore[attr-defined]
            if kw.arg != "example":
                continue
            if any(k.arg == "examples" for k in node.keywords):  # type: ignore[attr-defined]
                ctx.reject(node, "`examples=` is already present; drop `example=` by hand")
                continue
            span = ctx.span(kw)
            value = ctx.segment(kw.value)
            ctx.emit(
                self,
                node,
                span=span,
                suggestion=_fix(
                    "wrap the single example in a list",
                    (Edit(span.start.offset, span.end.offset, f"examples=[{value}]"),),
                    display=f"examples=[{value}]",
                ),
            )


@rule
class RegexToPattern(Rule):
    """``Query(regex=r"...")`` -> ``Query(pattern=r"...")`` (deprecated since FastAPI 0.100 / Pydantic v2)."""

    id = "regex-to-pattern"
    roots = (ast.Call,)
    needles = ("regex",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if not isinstance(node, ast.Call):
            return
        targets = (
            [f"fastapi.{m}" for m in PARAM_MARKERS]
            + [f"fastapi.params.{m}" for m in PARAM_MARKERS]
            + ["pydantic.Field", "pydantic.fields.Field"]
        )
        if ctx.resolves_to(node.func, *targets) is not Tri.YES:
            return
        for kw in node.keywords:
            if kw.arg == "regex":
                edit = keyword_name_edit(ctx, kw, "pattern")
                ctx.emit(
                    self,
                    node,
                    span=ctx.span(kw),
                    suggestion=_fix(
                        "rename `regex=` to `pattern=`",
                        (edit,),
                        display=f"pattern={ctx.segment(kw.value)}",
                    ),
                )


@rule
class OnEventLifespan(Rule):
    """``@app.on_event("startup")`` -> ``lifespan`` async context manager (deprecated since 0.104)."""

    id = "on-event-lifespan"
    roots = (ast.Call,)
    any_needles = ("on_event", "add_event_handler")

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            return
        # `@app.on_event("startup")` and `app.add_event_handler("startup", fn)` share the fate.
        if node.func.attr not in ("on_event", "add_event_handler"):
            return
        if not node.args or not (
            isinstance(node.args[0], ast.Constant) and node.args[0].value in ("startup", "shutdown")
        ):
            return
        if not _is_app_receiver(ctx, node.func.value):
            return
        kind = node.args[0].value
        ctx.emit(self, node).check(
            f"define `@asynccontextmanager async def lifespan(app: FastAPI):` with the {kind} logic"
            " around `yield` and register it with `FastAPI(lifespan=lifespan)`",
            verified_by="reading",
        )


@rule
class YieldDependencyRethrow(Rule):
    """``except`` around ``yield`` in a dependency must ``raise`` (breaking since 0.110)."""

    id = "yield-dep-rethrow"
    roots = (ast.FunctionDef, ast.AsyncFunctionDef)
    needles = ("yield",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        func = node
        if not isinstance(
            func, (ast.FunctionDef, ast.AsyncFunctionDef)
        ) or not referenced_as_dependency(ctx, func):
            return
        for stmt in ast.walk(func):
            if not isinstance(stmt, ast.Try):
                continue
            yields_in_body = any(
                isinstance(n, ast.Yield)
                for stmt_in_body in stmt.body
                for n in ast.walk(stmt_in_body)
            )
            if not yields_in_body:
                continue
            for handler in stmt.handlers:
                rethrows = False
                for inner in ast.walk(ast.Module(body=handler.body, type_ignores=[])):
                    if isinstance(inner, ast.Raise):
                        rethrows = True
                if not rethrows:
                    ctx.emit(self, handler, span=ctx.span(handler)).check(
                        "re-raise the exception (`except SomeException: ... raise`) or let it propagate so FastAPI can"
                        " forward it to the response; swallowing exceptions after `yield` leaks memory",
                        verified_by="reading",
                    )


@rule
class ParamExtraKwargs(Rule):
    """``Query(default, **options)`` -> `**extra` removed from request parameters (FastAPI 0.155)."""

    id = "param-extra-kwargs"
    roots = (ast.Call,)
    needles = ("**",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if not isinstance(node, ast.Call):
            return
        marker = param_call(ctx, node, "Query", "Body", "Form", "File", "Header", "Cookie", "Path")
        if marker is None or not any(kw.arg is None for kw in node.keywords):
            return
        ctx.emit(self, node).check(
            f"`**extra` was removed from `{marker}` in FastAPI 0.155 (`TypeError`): pass supported keyword arguments explicitly",
            verified_by="build",
        )


def moved_default(ctx, default: ast.AST | None) -> str | None:
    """The default value a FastAPI marker call carries (``Query("x")`` -> ``"x"``; ``Query(...)`` -> ``None``)."""
    if not isinstance(default, ast.Call):
        return None
    if param_call(ctx, default, *DEPENDENCY_MARKERS) is not None:
        return None
    if default.args and not isinstance(default.args[0], ast.Starred):
        first = ctx.segment(default.args[0])
        return None if first == "..." else first
    if default.keywords and default.keywords[0].arg == "default":
        return ctx.segment(default.keywords[0].value)
    return None


def _is_app_receiver(ctx, receiver: ast.AST) -> bool:
    """``app`` / ``router`` / ``api`` by name, or a variable built from ``FastAPI()`` / ``APIRouter()``."""
    base = receiver
    while isinstance(base, ast.Attribute):
        base = base.value
    if not isinstance(base, ast.Name):
        return True
    if base.id in {"app", "router", "api", "application", "api_router", "sub_router"}:
        return True
    for node in ast.walk(ctx.tree.tree):
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == base.id for t in node.targets)
            and isinstance(node.value, ast.Call)
            and ctx.resolves_to(node.value.func, "fastapi.FastAPI", "fastapi.APIRouter") is Tri.YES
        ):
            return True
    return False
