from datetime import date
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, model_validator


# Schéma pour un point d'historique de consommation
class UsagePoint(BaseModel):
    date: date
    utilisation: int


# Schéma pour les quotas
class Quota(BaseModel):
    limit: int = Field(gt=0, examples=[100])
    utilisation: int = Field(default=0, ge=0, examples=[5])
    history: list[UsagePoint] = Field(default_factory=list)
    reset_date: date

    @model_validator(mode="after")
    def check_utilisation_not_exceed_limit(self):
        if self.utilisation > self.limit:
            raise ValueError("L'utilisation ne peut pas dépasser la limite.")
        return self


# Propriétés de base d'un utilisateur partagées avec la base de données
class UserBase(BaseModel):
    name: str
    surname: str
    email: EmailStr | str
    role: str = "user"


# Schéma pour la réponse de profil (/me)
class UserProfile(UserBase):
    id: UUID
    quota: Quota


# Schéma pour la requête de connexion (/login)
class UserLoginRequest(BaseModel):
    email: EmailStr | str
    password: str


# Schéma pour la requête d'inscription (/register)
class UserRegisterRequest(UserBase):
    password: str