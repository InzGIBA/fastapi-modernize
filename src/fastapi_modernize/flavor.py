"""The ``fastapi-modernize`` flavor: FastAPI 0.95 – 0.165 as the primary axis, Python as secondary."""

from python_modernize.engine.flavor import PYTHON_AXIS, ToolFlavor, VersionAxis
from python_modernize.engine.version import Version

FASTAPI_COVERS = (Version((0, 95)), Version((0, 165)))

FLAVOR = ToolFlavor(
    name="fastapi-modernize",
    package="fastapi_modernize",
    version="0.1.0",
    subject="FastAPI",
    primary_axis=VersionAxis(
        "fastapi", "FastAPI", "framework", "fastapi", "--assume-fastapi-version", FASTAPI_COVERS
    ),
    secondary_axes=(PYTHON_AXIS,),
    guidelines_title="fastapi-modern-guidelines",
    docs_url="https://github.com/inzgiba/fastapi-modernize",
    code_prefix="fastapi_modernize",
)

__all__ = ["FASTAPI_COVERS", "FLAVOR"]
