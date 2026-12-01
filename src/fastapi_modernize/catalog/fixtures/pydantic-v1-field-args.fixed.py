from pydantic import BaseModel, Field


class Item(BaseModel):
    tags: list = Field(min_length=1, max_length=5)
    code: str = Field(pattern="^[a-z]+$")
    kind: str = Field(const=True)
    title: str = Field(min_length=1)
