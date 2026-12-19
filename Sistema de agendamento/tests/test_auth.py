from datetime import datetime, timedelta, timezone

import jwt

from app import config, notificacoes
from app.notificacoes import NotificadorSMTP, obter_notificador
from app.security import hash_senha, verificar_senha

from .conftest import ADMIN, token_de


def test_primeiro_usuario_vira_admin(anon):
    assert anon.get("/auth/status").json() == {"precisa_criar_admin": True}
    r = anon.post("/auth/registrar", json=ADMIN)
    assert r.status_code == 201 and r.json()["admin"] is True
    assert "senha" not in r.json() and "senha_hash" not in r.json()
    assert anon.get("/auth/status").json() == {"precisa_criar_admin": False}

    outro = {"nome": "Intruso", "email": "x@exemplo.com", "senha": "senha-forte-123"}
    assert anon.post("/auth/registrar", json=outro).status_code == 403


def test_login(anon):
    anon.post("/auth/registrar", json=ADMIN)
    errada = anon.post("/auth/login", data={"username": ADMIN["email"], "password": "errada-123"})
    assert errada.status_code == 401
    assert anon.post("/auth/login", data={"username": "nao@existe.com", "password": "qualquer-123"}).status_code == 401
    # e-mail não diferencia maiúsculas
    assert anon.post("/auth/login", data={"username": "ADMIN@exemplo.com", "password": ADMIN["senha"]}).status_code == 200


def test_senha_curta_e_email_duplicado(anon):
    assert anon.post("/auth/registrar", json={**ADMIN, "senha": "curta"}).status_code == 422
    anon.post("/auth/registrar", json=ADMIN)
    token = token_de(anon, ADMIN["email"], ADMIN["senha"])
    r = anon.post("/auth/registrar", json=ADMIN, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 409


def test_rotas_protegidas_e_publicas(anon, client):
    assert anon.get("/clientes").status_code == 401
    assert anon.get("/agendamentos").status_code == 401
    assert anon.post("/servicos", json={"nome": "X", "duracao_minutos": 30}).status_code == 401
    assert anon.get("/servicos").status_code == 200
    assert anon.get("/profissionais").status_code == 200
    assert anon.get("/clientes", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_token_expirado(anon, client):
    expirado = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        config.SECRET_KEY,
        algorithm=config.ALGORITHM,
    )
    assert anon.get("/clientes", headers={"Authorization": f"Bearer {expirado}"}).status_code == 401


def test_usuario_comum_atende_mas_nao_administra(anon, client):
    comum = {"nome": "Recepção", "email": "rec@exemplo.com", "senha": "outra-senha-123"}
    r = client.post("/auth/registrar", json=comum)
    assert r.status_code == 201 and r.json()["admin"] is False
    h = {"Authorization": "Bearer " + token_de(anon, comum["email"], comum["senha"])}

    assert anon.post("/servicos", json={"nome": "X", "duracao_minutos": 30}, headers=h).status_code == 403
    assert anon.post("/bloqueios", json={"inicio": "2030-01-01T00:00", "fim": "2030-01-02T00:00"}, headers=h).status_code == 403
    assert anon.post("/lembretes/enviar", headers=h).status_code == 403
    assert anon.post("/clientes", json={"nome": "Cliente", "email": "c@exemplo.com"}, headers=h).status_code == 201


def test_hash_de_senha():
    h = hash_senha("segredo-123")
    assert h != hash_senha("segredo-123")  # sal aleatório
    assert verificar_senha("segredo-123", h)
    assert not verificar_senha("outra", h)
    assert not verificar_senha("segredo-123", "formato-invalido")


def test_notificador_smtp(monkeypatch):
    chamadas = []

    class SMTPFalso:
        def __init__(self, host, port, timeout=None):
            chamadas.append(("conectar", host, port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            chamadas.append(("tls",))

        def login(self, usuario, senha):
            chamadas.append(("login", usuario, senha))

        def send_message(self, msg):
            chamadas.append(("enviar", msg["To"], msg["Subject"], msg["From"]))

    monkeypatch.setattr(notificacoes.smtplib, "SMTP", SMTPFalso)
    monkeypatch.setattr(config, "SMTP_HOST", "smtp.teste.com")
    monkeypatch.setattr(config, "SMTP_USER", "usuario")
    monkeypatch.setattr(config, "SMTP_PASSWORD", "senha")
    monkeypatch.setattr(config, "SMTP_FROM", "agenda@teste.com")

    assert isinstance(obter_notificador(), NotificadorSMTP)
    NotificadorSMTP().enviar("cliente@exemplo.com", "Assunto", "Corpo")
    assert chamadas == [
        ("conectar", "smtp.teste.com", 587),
        ("tls",),
        ("login", "usuario", "senha"),
        ("enviar", "cliente@exemplo.com", "Assunto", "agenda@teste.com"),
    ]
