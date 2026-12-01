#//@ python: 3.8
#//@ fastapi: 0.100
from pydantic import BaseModel, parse_obj_as


class User(BaseModel):
    name: str


user = User(name="x")
data = user.dict()  #~ pydantic-v1-methods
raw = user.json()  #~ pydantic-v1-methods
clone = user.copy()  #~ pydantic-v1-methods
loaded = User.parse_obj({"name": "y"})  #~ pydantic-v1-methods
other = loaded.dict(exclude_none=True)  #~ pydantic-v1-methods
rebuilt = User.construct(name="z")  #~ pydantic-v1-methods
stranger.dict()
User.schema()  #~ pydantic-v1-methods
User.schema_json()  #~ pydantic-v1-methods
User.model_dump()
orm_user = User.from_orm(row)  #~ pydantic-v1-methods
fields = User.__fields__  #~ pydantic-v1-methods
items = parse_obj_as(list, payload)  #~ pydantic-v1-methods
