"""Contrato de salida del pipeline de extracción de entidades técnicas."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class NivelCriticidad(str, Enum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"


class AnalisisTecnico(BaseModel):
    """Entidades técnicas extraídas de un texto."""

    model_config = ConfigDict(str_strip_whitespace=True)

    tecnologias: list[str] = Field(
        min_length=1,
        description="Tecnologías mencionadas explícitamente en el texto.",
    )
    nivel_de_criticidad: NivelCriticidad = Field(
        description="Criticidad de la situación descrita: baja, media o alta."
    )
    resumen_tecnico: str = Field(
        min_length=10,
        max_length=500,
        description="Resumen técnico del texto en una o dos oraciones.",
    )

    @field_validator("tecnologias")
    @classmethod
    def limpiar_tecnologias(cls, valores: list[str]) -> list[str]:
        """Quita vacíos y duplicados (sin distinguir mayúsculas)."""
        unicas: dict[str, str] = {}
        for valor in valores:
            if valor.strip():
                unicas.setdefault(valor.strip().casefold(), valor.strip())
        if not unicas:
            raise ValueError("la lista de tecnologías no puede estar vacía")
        return list(unicas.values())
