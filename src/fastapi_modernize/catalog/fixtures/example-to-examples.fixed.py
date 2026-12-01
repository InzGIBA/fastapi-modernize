from fastapi import FastAPI, Query

app = FastAPI()


@app.get("/items/")
def read_items(q: str = Query(None, examples=["foo"])):
    return q


def unrelated(example="x"):
    return example


def both(q: str = Query(None, example="a", examples=[{"value": "b"}])):
    return q
