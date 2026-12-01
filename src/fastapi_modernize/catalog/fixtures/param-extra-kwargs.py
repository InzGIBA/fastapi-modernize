#//@ python: 3.10
#//@ fastapi: 0.155
from fastapi import FastAPI, Query

app = FastAPI()


@app.get("/items")
def items(q: str = Query(None, **options)):  #~ param-extra-kwargs
    return q


def f(x=other(**opts)):
    return x
