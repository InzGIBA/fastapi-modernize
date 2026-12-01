#//@ python: 3.8
#//@ fastapi: 0.100
from pydantic import BaseModel, Field


class Item(BaseModel):
    tags: list = Field(min_items=1, max_items=5)  #~ pydantic-v1-field-args
    code: str = Field(regex="^[a-z]+$")  #~ pydantic-v1-field-args
    kind: str = Field(const=True)  #~ pydantic-v1-field-args
    title: str = Field(min_length=1)
