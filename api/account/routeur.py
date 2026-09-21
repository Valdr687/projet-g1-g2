from uuid import uuid4
from fastapi import APIRouter
from .schemas import UserLoginRequest, UserProfile

router = APIRouter(
    prefix="/account",  # Toutes les routes ci-dessous commenceront par /account
    tags=["Compte Utilisateur"],  # Regroupe ces routes ensemble dans la doc interactive
)


@router.get("/me", response_model=UserProfile)
async def get_my_profile():
    return {
        "id": uuid5(),
        "name": "Thomas",
        "surname": "Dupont",
        "email": "thomas@example.com",
        "role": "admin",
        "quota": {
            "limit": 100,
            "utilisation": 15,
            "history": [
                {"date": "2026-09-19", "utilisation": 10},
                {"date": "2026-09-20", "utilisation": 5},
            ],
        },
    }


@router.post("/login")
async def login(credentials: UserLoginRequest):
    return {"message": f"Tentative de connexion pour {credentials.email}"}