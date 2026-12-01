#//@ python: 3.9
#//@ fastapi: 0.128
import pydantic.v1  #~ pydantic-v1-namespace
from pydantic.v1 import BaseModel  #~ pydantic-v1-namespace
from pydantic import BaseModel as V2Model
import pydantic
