"""Senhas (PBKDF2) e tokens JWT."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import config, models
from .database import get_db

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)
_ITERACOES = 200_000
_NAO_AUTENTICADO = {"WWW-Authenticate": "Bearer"}


def hash_senha(senha: str) -> str:
    sal = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, _ITERACOES)
    return f"{_ITERACOES}${sal.hex()}${h.hex()}"


def verificar_senha(senha: str, armazenado: str) -> bool:
    try:
        iteracoes, sal, esperado = armazenado.split("$")
        calculado = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(sal), int(iteracoes))
    except ValueError:
        return False
    return hmac.compare_digest(calculado.hex(), esperado)


def criar_token(usuario: models.Usuario) -> str:
    expira = datetime.now(timezone.utc) + timedelta(minutes=config.TOKEN_EXPIRA_MINUTOS)
    return jwt.encode({"sub": str(usuario.id), "exp": expira}, config.SECRET_KEY, algorithm=config.ALGORITHM)


def usuario_opcional(
    token: str | None = Depends(oauth2), db: Session = Depends(get_db)
) -> models.Usuario | None:
    """Devolve o usuário do token, ou None se não houver token. Token inválido = 401."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, config.SECRET_KEY, algorithms=[config.ALGORITHM])
        usuario = db.get(models.Usuario, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        usuario = None
    if not usuario or not usuario.ativo:
        raise HTTPException(401, "Token inválido ou expirado", headers=_NAO_AUTENTICADO)
    return usuario


def exigir_login(usuario: models.Usuario | None = Depends(usuario_opcional)) -> models.Usuario:
    if not usuario:
        raise HTTPException(401, "Autenticação necessária", headers=_NAO_AUTENTICADO)
    return usuario


def exigir_admin(usuario: models.Usuario = Depends(exigir_login)) -> models.Usuario:
    if not usuario.admin:
        raise HTTPException(403, "Apenas administradores podem fazer isso")
    return usuario
