#//@ python: 3.9
#//@ fastapi: 0.131
from fastapi import FastAPI
from fastapi.responses import ORJSONResponse, UJSONResponse  #~ orjson-response-deprecated #~ orjson-response-deprecated
import orjson

app = FastAPI()


@app.get("/items", response_class=ORJSONResponse)
def items():
    return []
