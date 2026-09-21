from fastapi import FastAPI

from account.routeur import router as account_router
from conversations.routeur import router as conversations_router

app = FastAPI(
    title="Vauban AI API",
    description="API de recherche et de chat",
    version="0.0.0",
)


# Route d'accueil simple pour vérifier que l'API tourne
@app.get("/")
async def root():
    return {"message": "Bienvenue sur l'API Vauban"}


# Routeurs
app.include_router(account_router, prefix="/api")
app.include_router(conversations_router, prefix="/api")