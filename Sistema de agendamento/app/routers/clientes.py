from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import exigir_login

router = APIRouter(prefix="/clientes", tags=["Clientes"], dependencies=[Depends(exigir_login)])


def _obter(db: Session, cliente_id: int) -> models.Cliente:
    cliente = db.get(models.Cliente, cliente_id)
    if not cliente:
        raise HTTPException(404, "Cliente não encontrado")
    return cliente


def _email_em_uso(db: Session, email: str, ignorar_id: int | None = None) -> bool:
    stmt = select(models.Cliente.id).where(models.Cliente.email == email)
    if ignorar_id:
        stmt = stmt.where(models.Cliente.id != ignorar_id)
    return db.execute(stmt).first() is not None


@router.post("", response_model=schemas.ClienteOut, status_code=status.HTTP_201_CREATED)
def criar(dados: schemas.ClienteCreate, db: Session = Depends(get_db)):
    if _email_em_uso(db, dados.email):
        raise HTTPException(409, "Já existe um cliente com este e-mail")
    cliente = models.Cliente(**dados.model_dump())
    db.add(cliente)
    db.commit()
    return cliente


@router.get("", response_model=list[schemas.ClienteOut])
def listar(
    busca: str | None = Query(default=None, description="Filtra por nome ou e-mail"),
    db: Session = Depends(get_db),
):
    stmt = select(models.Cliente).order_by(models.Cliente.nome)
    if busca:
        termo = f"%{busca}%"
        stmt = stmt.where(or_(models.Cliente.nome.ilike(termo), models.Cliente.email.ilike(termo)))
    return list(db.scalars(stmt))


@router.get("/{cliente_id}", response_model=schemas.ClienteOut)
def detalhar(cliente_id: int, db: Session = Depends(get_db)):
    return _obter(db, cliente_id)


@router.put("/{cliente_id}", response_model=schemas.ClienteOut)
def atualizar(cliente_id: int, dados: schemas.ClienteCreate, db: Session = Depends(get_db)):
    cliente = _obter(db, cliente_id)
    if _email_em_uso(db, dados.email, ignorar_id=cliente_id):
        raise HTTPException(409, "Já existe um cliente com este e-mail")
    for campo, valor in dados.model_dump().items():
        setattr(cliente, campo, valor)
    db.commit()
    return cliente


@router.delete("/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover(cliente_id: int, db: Session = Depends(get_db)):
    cliente = _obter(db, cliente_id)
    tem_historico = db.execute(
        select(models.Agendamento.id).where(models.Agendamento.cliente_id == cliente_id)
    ).first()
    if tem_historico:
        raise HTTPException(409, "Cliente possui agendamentos e não pode ser removido")
    db.delete(cliente)
    db.commit()
