#//@ python: 3.8
#//@ fastapi: 0.100
from pydantic import BaseModel, root_validator, validator


class User(BaseModel):
    name: str

    @validator("name")  #~ pydantic-v1-validators
    def strip(cls, v):
        return v.strip()

    @validator("age", pre=True, allow_reuse=True)  #~ pydantic-v1-validators
    def check(cls, v):
        return v

    @root_validator  #~ pydantic-v1-validators
    def both(cls, values):
        return values

    @validator("email")  #~ pydantic-v1-validators
    @classmethod
    def norm(cls, v):
        return v.lower()


class V2Style(BaseModel):
    @field_validator("name")
    def strip(cls, v):
        return v
