#//@ python: 3.8
#//@ fastapi: 0.99
from fastapi import FastAPI, Query

app = FastAPI()


@app.get("/items/")
def read_items(q: str = Query(None, example="foo")):  #~ example-to-examples
    return q


def unrelated(example="x"):
    return example


def both(q: str = Query(None, example="a", examples=[{"value": "b"}])):
    return q
