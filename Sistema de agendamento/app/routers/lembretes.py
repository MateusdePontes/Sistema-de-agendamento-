from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import notificacoes, schemas
from ..database import get_db
from ..security import exigir_admin

router = APIRouter(prefix="/lembretes", tags=["Lembretes"], dependencies=[Depends(exigir_admin)])


@router.post("/enviar", response_model=schemas.LembretesOut)
def enviar(
    antecedencia_horas: int | None = Query(
        default=None, gt=0, le=720, description="Padrão: LEMBRETE_ANTECEDENCIA_HORAS (24)"
    ),
    db: Session = Depends(get_db),
    notificador: notificacoes.Notificador = Depends(notificacoes.obter_notificador),
):
    """Envia lembrete dos agendamentos que começam nas próximas horas e ainda não foram avisados."""
    return notificacoes.enviar_lembretes(db, notificador, antecedencia_horas)
