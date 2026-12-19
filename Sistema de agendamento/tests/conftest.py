import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.notificacoes import obter_notificador

ADMIN = {"nome": "Admin", "email": "admin@exemplo.com", "senha": "senha-forte-123"}


@pytest.fixture()
def anon():
    """Cliente HTTP sem login, com banco SQLite em memória isolado."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    Sessao = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override():
        db = Sessao()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def token_de(http, email, senha):
    r = http.post("/auth/login", data={"username": email, "password": senha})
    assert r.status_code == 200
    return r.json()["access_token"]


@pytest.fixture()
def client(anon):
    """Cliente HTTP autenticado como administrador."""
    assert anon.post("/auth/registrar", json=ADMIN).status_code == 201
    c = TestClient(app)
    c.headers["Authorization"] = "Bearer " + token_de(anon, ADMIN["email"], ADMIN["senha"])
    return c


class NotificadorFalso:
    def __init__(self):
        self.enviados = []
        self.falhar = False

    def enviar(self, destinatario, assunto, mensagem):
        if self.falhar:
            raise RuntimeError("smtp fora do ar")
        self.enviados.append((destinatario, assunto, mensagem))


@pytest.fixture()
def falso(client):
    notificador = NotificadorFalso()
    app.dependency_overrides[obter_notificador] = lambda: notificador
    return notificador
