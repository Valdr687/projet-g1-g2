from sqlmodel import Field, SQLModel


# Global configuration of the instance (single row, created on first use)
class ConfigBase(SQLModel):
    name: str = Field(default="Vauban", min_length=1, max_length=100)
    description: str = Field(
        default="Le dernier Agent dont vous aurez besoin pour vos analyses stratégiques.",
        max_length=500,
    )
    icon: str = Field(default="/favicon.svg", max_length=255)  # Path or URL of the icon


class InstanceConfig(ConfigBase, table=True):
    id: int | None = Field(default=1, primary_key=True)


class ConfigPublic(ConfigBase):
    pass


class ConfigUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    icon: str | None = Field(default=None, max_length=255)
