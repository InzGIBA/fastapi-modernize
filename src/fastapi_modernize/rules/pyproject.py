"""Structural ``pyproject.toml`` detectors for FastAPI projects (``catalog/pyproject-rules.toml``)."""

from python_modernize.engine.manifest_rules import ManifestEmission
from python_modernize.engine.pep508 import parse_requirement
from python_modernize.engine.version import SpecifierSet, Version

# FastAPI release -> minimum Python (per-version PyPI metadata).
FLOORS: tuple[tuple[Version, Version], ...] = (
    (Version((0, 95)), Version((3, 7))),
    (Version((0, 104)), Version((3, 8))),
    (Version((0, 125)), Version((3, 9))),
    (Version((0, 134)), Version((3, 10))),
    (Version((0, 162, 6)), Version((3, 11))),
)


def _floor_for(version: Version) -> Version:
    floor = FLOORS[0][1]
    for since, py in FLOORS:
        if version >= since:
            floor = py
    return floor


def _req_floor(spec: str) -> tuple[Version | None, Version | None]:
    """(lowest fastapi version allowed, explicit lower bound) from a requirement specifier."""
    low = SpecifierSet.parse(spec).minimum()
    return low, low


def fastapi_python_floor(ctx) -> list[ManifestEmission]:
    """The declared FastAPI range allows a release whose Python floor is above `requires-python`, or vice-versa."""
    requires_key = ctx.index.get("project", "requires-python")
    if requires_key is None:
        return []
    requires_text = ctx.segment(requires_key).strip().strip("\"'")
    py_floor = SpecifierSet.parse(requires_text).minimum()
    if py_floor is None:
        return []
    deps = ctx.table_data("project", "dependencies") or []
    out: list[ManifestEmission] = []
    for raw in deps:
        if not isinstance(raw, str):
            continue
        req = parse_requirement(raw)
        if req is None or req.name != "fastapi":
            continue
        low, _ = _req_floor(str(req.specifier))
        key = ctx.index.get("project", "dependencies")
        if low is None:
            out.append(
                ManifestEmission(
                    (key.value_start, key.value_end)
                    if key
                    else (requires_key.value_start, requires_key.value_end),
                    message=f"`fastapi` requirement `{raw}` has no lower bound; pin `fastapi>=0.x` so the Python floor can be checked",
                    scope_chain="project.dependencies",
                )
            )
            continue
        needed = _floor_for(low)
        if py_floor < needed:
            out.append(
                ManifestEmission(
                    (requires_key.value_start, requires_key.value_end),
                    message=f"`fastapi>={low}` requires Python {needed}+ but `requires-python` is `{requires_text}`: raise the floor or lower the FastAPI range",
                    replacement=f'">={needed}"',
                    edits=_replace_value(requires_key, f'">={needed}"'),
                    check_notes=[
                        "verify dropping the older interpreters is acceptable for this project"
                    ],
                    scope_chain="project.requires-python",
                )
            )
    return out


def _replace_value(key, text: str) -> tuple:
    from python_modernize.engine.rule import Edit

    return (Edit(key.value_start, key.value_end, text, "align requires-python with FastAPI floor"),)


def fastapi_lower_bound(ctx) -> list[ManifestEmission]:
    """Report a `fastapi` requirement without a lower bound."""
    key = ctx.index.get("project", "dependencies")
    if key is None:
        return []
    deps = ctx.table_data("project", "dependencies") or []
    out: list[ManifestEmission] = []
    for raw in deps:
        if not isinstance(raw, str):
            continue
        req = parse_requirement(raw)
        if req is None or req.name != "fastapi":
            continue
        if SpecifierSet.parse(str(req.specifier)).minimum() is None:
            span = ctx.index.get("project", "dependencies")
            out.append(
                ManifestEmission(
                    (span.value_start, span.value_end)
                    if span
                    else (key.value_start, key.value_end),
                    message=f"`fastapi` requirement `{raw}` has no lower bound; declare `fastapi>=0.x` so the supported range is explicit",
                    scope_chain="project.dependencies",
                    sketch=raw,
                )
            )
    return out


DETECTORS = {
    "fastapi_python_floor": fastapi_python_floor,
    "fastapi_lower_bound": fastapi_lower_bound,
}
