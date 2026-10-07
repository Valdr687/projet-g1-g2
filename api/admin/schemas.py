from pydantic import BaseModel, Field
from account.schemas import UserProfile
from datetime import timedelta,timezone

class Users(BaseModel):
    users: list(User)

class Quotas(BaseModel):
    limit: int = Field(example=100)
    reset_period: timedelta

class Config(BaseModel):
    name: str = Field(example="Vauban")
    description: str =  Field(example="Le dernier Agent dont vous aurez besoin pour vos analyses stratégiques.")
    icon: str = Field(example="/path/to/icon")
