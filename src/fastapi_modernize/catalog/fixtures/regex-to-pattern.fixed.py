from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()


@app.get("/items")
def items(q: str = Query(None, pattern="^[a-z]+$")):
    return q


class M(BaseModel):
    code: str = Field(default=None, pattern="^[a-z]+$")


def grep(pattern, regex=None):
    return pattern


grep(regex="x")
