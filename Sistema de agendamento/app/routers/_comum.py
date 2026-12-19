from fastapi import HTTPException
from sqlalchemy.orm import Session

from .. import models


def obter_oferta(
    db: Session, profissional_id: int, servico_id: int
) -> tuple[models.Profissional, models.Servico]:
    """Valida que o profissional e o serviço existem, estão ativos e que um realiza o outro."""
    profissional = db.get(models.Profissional, profissional_id)
    if not profissional or not profissional.ativo:
        raise HTTPException(404, "Profissional não encontrado")
    servico = db.get(models.Servico, servico_id)
    if not servico or not servico.ativo:
        raise HTTPException(404, "Serviço não encontrado")
    if servico.id not in {s.id for s in profissional.servicos}:
        raise HTTPException(422, "Este profissional não realiza o serviço escolhido")
    return profissional, servico
