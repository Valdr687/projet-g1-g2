from fastapi import APIRouter
from schemas import Users, Quotas, Config

router = APIRouter(
    prefix="/admin",  # Toutes les routes ci-dessous commenceront par /account
    tags=["Gestion admin"],  # Regroupe ces routes ensemble dans la doc interactive
)

# Gestion de la configuration globale
@routeur.get("/config", response_model=Config, status_code=status.HTTP_202)
async def get_config() 

# Gestion de la configuration des quotas (un seul plan pour tous les utilisateurs)
@routeur.get("/quotas")

@routeur.post("/quotas/update")

# Gestion des utilisateurs (valider / supprimer / modifier / réinitialiser les quotas)
@routeur.get("/users")

@routeur.get("/users/{user_id}")

@routeur.post("/users/{user_id}/{action}")