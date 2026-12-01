#//@ python: 3.8
#//@ fastapi: 0.100
from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()


@app.get("/items")
def items(q: str = Query(None, regex="^[a-z]+$")):  #~ regex-to-pattern
    return q


class M(BaseModel):
    code: str = Field(default=None, regex="^[a-z]+$")  #~ regex-to-pattern


def grep(pattern, regex=None):
    return pattern


grep(regex="x")
