#//@ python: 3.8
#//@ fastapi: 0.100
from pydantic import BaseModel


class User(BaseModel):
    class Config:  #~ pydantic-v1-config
        orm_mode = True
        allow_population_by_field_name = True
        allow_mutation = False


class NotPydantic:
    class Config:
        orm_mode = True


class V2Style(BaseModel):
    model_config = {"from_attributes": True}
