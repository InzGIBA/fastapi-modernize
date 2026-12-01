from pydantic import BaseModel, ConfigDict


class User(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, frozen=True)


class NotPydantic:
    class Config:
        orm_mode = True


class V2Style(BaseModel):
    model_config = {"from_attributes": True}
