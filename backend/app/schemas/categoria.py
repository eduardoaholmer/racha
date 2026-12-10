from datetime import datetime

from pydantic import BaseModel, Field, computed_field, field_validator

from app.models.enums import PapelCategoria, TipoTransacao

ICONES = {
    "home", "key", "building", "zap", "wifi", "credit-card", "droplet", "flame", "car", "shopping-cart",
    "utensils", "heart", "piggy-bank", "graduation-cap", "briefcase", "gift", "plane", "smartphone",
    "hard-hat", "tag", "wallet", "trending-up",
}


class _ComIcone(BaseModel):
    papel: PapelCategoria = PapelCategoria.NENHUM
    icone: str | None = None

    @field_validator("icone")
    @classmethod
    def icone_conhecido(cls, valor: str | None) -> str | None:
        if valor is not None and valor not in ICONES:
            raise ValueError(f"Ícone desconhecido: {valor}")
        return valor


class CategoriaCreate(_ComIcone):
    nome: str = Field(min_length=2, max_length=80)
    tipo: TipoTransacao
    da_casa: bool = False


class CategoriaUpdate(_ComIcone):
    nome: str = Field(min_length=2, max_length=80)


class CategoriaResponse(BaseModel):
    id: int
    nome: str
    tipo: TipoTransacao
    papel: PapelCategoria
    icone: str | None
    lar_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def da_casa(self) -> bool:
        return self.lar_id is not None
