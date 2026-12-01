from typing import Annotated

from fastapi import Body, Depends, FastAPI, Query

app = FastAPI()


def current_user(token: Annotated[str, Depends(get_token)]):
    return token


@app.get("/items/")
def read_items(q: Annotated[str, Query()] = "x", limit: Annotated[int, Query(ge=1)] = ...):
    return {"q": q, "limit": limit}


@app.post("/items/")
def create_item(item: Annotated[dict, Body()], user=Depends(current_user)):
    return item


@app.get("/mixed")
def mixed(q: str = "x", token: Annotated[str, Depends(get_token)] = ...):
    return token


@app.get("/kw")
def kw_only(*, q: Annotated[str, Query(alias="q")] = "x"):
    return q


def plain(q: str = "x"):
    return q
