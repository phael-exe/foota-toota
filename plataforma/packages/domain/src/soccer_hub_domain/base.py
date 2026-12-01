from pydantic import BaseModel, ConfigDict


class DomainModel(BaseModel):
    """Base dos modelos de domínio: imutáveis e sem campos fora do contrato."""

    model_config = ConfigDict(frozen=True, extra="forbid")
