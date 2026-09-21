from datetime import datetime
from uuid import UUID, uuid4
from pydantic import BaseModel, Field


# Champs communs au fichier (partagés entre l'API et la base de données)
class FileBase(BaseModel):
    name: str
    size: int = Field(default=0, ge=0, description="Taille du fichier en octets (bytes)")
    icon: str = Field(default="document", description="Nom ou URL de l'icône")
    generated: bool = Field(default=False, description="Généré par le système")


# Schéma complet utilisé dans l'API
class File(FileBase):
    id: UUID = Field(default_factory=uuid4)
    owner: UUID