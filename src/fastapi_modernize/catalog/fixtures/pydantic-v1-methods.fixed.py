from pydantic import BaseModel, TypeAdapter


class User(BaseModel):
    name: str


user = User(name="x")
data = user.model_dump()
raw = user.model_dump_json()
clone = user.model_copy()
loaded = User.model_validate({"name": "y"})
other = loaded.model_dump(exclude_none=True)
rebuilt = User.model_construct(name="z")
stranger.dict()
User.model_json_schema()
User.schema_json()
User.model_dump()
orm_user = User.model_validate(row)
fields = User.model_fields
items = TypeAdapter(list).validate_python(payload)
