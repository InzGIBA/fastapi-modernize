#//@ python: 3.10
#//@ fastapi: 0.146
from fastapi import FastAPI

app = FastAPI(openapi_prefix="/api", root_path="/v1")  #~ fastapi-constructor-kwargs #~ fastapi-constructor-kwargs
api = FastAPI(**settings)  #~ fastapi-constructor-kwargs
plain = FastAPI(title="ok")


class NotFastAPI:
    def __init__(self, openapi_prefix=""):
        pass


x = NotFastAPI(openapi_prefix="/api")
