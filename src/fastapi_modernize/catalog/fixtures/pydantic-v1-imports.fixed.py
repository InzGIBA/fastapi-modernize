from pydantic import BaseModel, Extra, GenericModel, validator
from pydantic_settings import BaseSettings
from pydantic.utils import lenient_issubclass


class Settings(BaseSettings):
    env: str = "dev"


from pydantic import ValidationError  # modern name: silence
