from pydantic import BaseModel, model_validator, field_validator


class User(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def strip(cls, v):
        return v.strip()

    @field_validator("age", mode="before")
    @classmethod
    def check(cls, v):
        return v

    @model_validator
    @classmethod
    def both(cls, values):
        return values

    @field_validator("email")
    @classmethod
    def norm(cls, v):
        return v.lower()


class V2Style(BaseModel):
    @field_validator("name")
    def strip(cls, v):
        return v
