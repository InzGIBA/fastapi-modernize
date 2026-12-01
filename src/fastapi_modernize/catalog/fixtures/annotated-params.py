#//@ python: 3.9
#//@ fastapi: 0.100
from typing import Annotated

from fastapi import Body, Depends, FastAPI, Query

app = FastAPI()


def current_user(token: str = Depends(get_token)):  #~ annotated-params
    return token


@app.get("/items/")
def read_items(q: str = Query("x"), limit: int = Query(..., ge=1)):  #~ annotated-params #~ annotated-params
    return {"q": q, "limit": limit}


@app.post("/items/")
def create_item(item: dict = Body(...), user=Depends(current_user)):  #~ annotated-params
    return item


@app.get("/mixed")
def mixed(q: str = "x", token: str = Depends(get_token)):  #~ annotated-params
    return token


@app.get("/kw")
def kw_only(*, q: str = Query(default="x", alias="q")):  #~ annotated-params
    return q


def plain(q: str = "x"):
    return q
