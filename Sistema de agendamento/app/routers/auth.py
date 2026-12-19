from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..security import criar_token, exigir_login, hash_senha, usuario_opcional, verificar_senha

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def _total_usuarios(db: Session) -> int:
    return db.scalar(select(func.count(models.Usuario.id))) or 0


@router.get("/status")
def situacao(db: Session = Depends(get_db)):
    """Indica se o sistema ainda não tem nenhum usuário (primeiro acesso)."""
    return {"precisa_criar_admin": _total_usuarios(db) == 0}


@router.post("/registrar", response_model=schemas.UsuarioOut, status_code=status.HTTP_201_CREATED)
def registrar(
    dados: schemas.UsuarioCreate,
    db: Session = Depends(get_db),
    atual: models.Usuario | None = Depends(usuario_opcional),
):
    """O primeiro usuário vira administrador. Depois disso, só administradores criam usuários."""
    primeiro = _total_usuarios(db) == 0
    if not primeiro and not (atual and atual.admin):
        raise HTTPException(403, "Apenas administradores podem criar usuários")
    email = dados.email.lower()
    if db.execute(select(models.Usuario.id).where(models.Usuario.email == email)).first():
        raise HTTPException(409, "Já existe um usuário com este e-mail")
    usuario = models.Usuario(
        nome=dados.nome, email=email, senha_hash=hash_senha(dados.senha), admin=primeiro or dados.admin
    )
    db.add(usuario)
    db.commit()
    return usuario


@router.post("/login", response_model=schemas.TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """`username` é o e-mail. Compatível com o botão Authorize do /docs."""
    usuario = db.scalar(select(models.Usuario).where(models.Usuario.email == form.username.lower()))
    if not usuario or not usuario.ativo or not verificar_senha(form.password, usuario.senha_hash):
        raise HTTPException(
            401, "E-mail ou senha incorretos", headers={"WWW-Authenticate": "Bearer"}
        )
    return schemas.TokenOut(access_token=criar_token(usuario))


@router.get("/eu", response_model=schemas.UsuarioOut)
def eu(usuario: models.Usuario = Depends(exigir_login)):
    return usuario
