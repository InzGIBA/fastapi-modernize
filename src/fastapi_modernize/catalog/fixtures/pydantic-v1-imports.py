#//@ python: 3.8
#//@ fastapi: 0.100
from pydantic import BaseSettings, BaseModel, Extra, GenericModel, validator  #~ pydantic-v1-imports #~ pydantic-v1-imports #~ pydantic-v1-imports
from pydantic.utils import lenient_issubclass  #~ pydantic-v1-imports


class Settings(BaseSettings):
    env: str = "dev"


from pydantic import ValidationError  # modern name: silence
