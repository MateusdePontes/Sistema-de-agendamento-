from datetime import date, datetime, timedelta


def proxima_segunda() -> date:
    hoje = date.today()
    return hoje + timedelta(days=(7 - hoje.weekday()) % 7 or 7)


def iso(dia: date, hhmm: str) -> str:
    return datetime.combine(dia, datetime.strptime(hhmm, "%H:%M").time()).isoformat()


def criar_cliente(client, email="ana@exemplo.com"):
    r = client.post("/clientes", json={"nome": "Ana Souza", "email": email, "telefone": "21999990000"})
    assert r.status_code == 201
    return r.json()


def criar_servico(client, nome="Consulta", duracao=30):
    r = client.post("/servicos", json={"nome": nome, "duracao_minutos": duracao})
    assert r.status_code == 201
    return r.json()


def criar_profissional(client, nome="Dra. Bia", servicos=()):
    r = client.post("/profissionais", json={"nome": nome, "servico_ids": [s["id"] for s in servicos]})
    assert r.status_code == 201
    return r.json()


def criar_janela(client, prof, ini="09:00:00", fim="11:00:00", dia=0):
    r = client.post(
        "/disponibilidade",
        json={"profissional_id": prof["id"], "dia_semana": dia, "hora_inicio": ini, "hora_fim": fim},
    )
    assert r.status_code == 201
    return r.json()


def cenario(client):
    """Serviço de 30 min, uma profissional que atende segunda 09-11 e uma cliente."""
    servico = criar_servico(client)
    prof = criar_profissional(client, servicos=[servico])
    criar_janela(client, prof)
    return criar_cliente(client), servico, prof


def agendar(client, cliente, prof, servico, inicio):
    return client.post(
        "/agendamentos",
        json={
            "cliente_id": cliente["id"],
            "profissional_id": prof["id"],
            "servico_id": servico["id"],
            "inicio": inicio,
        },
    )


def slots(client, prof, servico, dia):
    return client.get(
        "/disponibilidade/slots",
        params={"profissional_id": prof["id"], "servico_id": servico["id"], "data": dia.isoformat()},
    )


# ---------------- clientes ----------------
def test_cliente_crud_e_email_duplicado(client):
    c = criar_cliente(client)
    assert client.post("/clientes", json={"nome": "Outra", "email": "ana@exemplo.com"}).status_code == 409
    assert client.get(f"/clientes/{c['id']}").json()["nome"] == "Ana Souza"
    assert len(client.get("/clientes", params={"busca": "ana"}).json()) == 1
    r = client.put(f"/clientes/{c['id']}", json={"nome": "Ana Lima", "email": "ana@exemplo.com"})
    assert r.json()["nome"] == "Ana Lima"
    assert client.delete(f"/clientes/{c['id']}").status_code == 204
    assert client.get(f"/clientes/{c['id']}").status_code == 404


def test_email_invalido(client):
    assert client.post("/clientes", json={"nome": "Teste", "email": "invalido"}).status_code == 422


def test_cliente_com_agendamento_nao_pode_ser_removido(client):
    cliente, servico, prof = cenario(client)
    assert agendar(client, cliente, prof, servico, iso(proxima_segunda(), "09:00")).status_code == 201
    assert client.delete(f"/clientes/{cliente['id']}").status_code == 409


# ---------------- serviços e profissionais ----------------
def test_servicos_e_profissionais(client):
    s30 = criar_servico(client, "Consulta", 30)
    s60 = criar_servico(client, "Procedimento", 60)
    assert client.post("/servicos", json={"nome": "Ruim", "duracao_minutos": 0}).status_code == 422

    p = criar_profissional(client, "Dra. Bia", [s30])
    assert [s["nome"] for s in p["servicos"]] == ["Consulta"]
    assert client.post("/profissionais", json={"nome": "Fantasma", "servico_ids": [999]}).status_code == 404

    assert len(client.get("/profissionais", params={"servico_id": s30["id"]}).json()) == 1
    assert client.get("/profissionais", params={"servico_id": s60["id"]}).json() == []

    r = client.put(f"/profissionais/{p['id']}/servicos", json={"servico_ids": [s30["id"], s60["id"]]})
    assert len(r.json()["servicos"]) == 2

    r = client.put(f"/servicos/{s60['id']}", json={"nome": "Procedimento", "duracao_minutos": 90, "ativo": True})
    assert r.json()["duracao_minutos"] == 90

    client.put(f"/profissionais/{p['id']}", json={"nome": "Dra. Bia", "ativo": False})
    assert client.get("/profissionais").json() == []
    assert len(client.get("/profissionais", params={"incluir_inativos": True}).json()) == 1


# ---------------- disponibilidade e slots ----------------
def test_janela_invalida_e_sobreposta_por_profissional(client):
    s = criar_servico(client)
    p1 = criar_profissional(client, "Dra. Bia", [s])
    p2 = criar_profissional(client, "Dr. Caio", [s])

    r = client.post(
        "/disponibilidade",
        json={"profissional_id": p1["id"], "dia_semana": 0, "hora_inicio": "12:00:00", "hora_fim": "09:00:00"},
    )
    assert r.status_code == 422

    criar_janela(client, p1, "09:00:00", "12:00:00")
    r = client.post(
        "/disponibilidade",
        json={"profissional_id": p1["id"], "dia_semana": 0, "hora_inicio": "11:00:00", "hora_fim": "13:00:00"},
    )
    assert r.status_code == 409
    criar_janela(client, p1, "12:00:00", "14:00:00")  # janelas coladas são válidas
    criar_janela(client, p2, "09:00:00", "12:00:00")  # outro profissional, mesmo horário
    r = client.post(
        "/disponibilidade",
        json={"profissional_id": 999, "dia_semana": 0, "hora_inicio": "09:00:00", "hora_fim": "10:00:00"},
    )
    assert r.status_code == 404


def test_slots_usam_a_duracao_do_servico(client):
    cliente, s30, p = cenario(client)  # segunda 09-11
    s60 = criar_servico(client, "Procedimento", 60)
    dia = proxima_segunda()

    assert len(slots(client, p, s30, dia).json()) == 4  # 09:00, 09:30, 10:00, 10:30
    assert slots(client, p, s60, dia).status_code == 422  # profissional não faz esse serviço

    client.put(f"/profissionais/{p['id']}/servicos", json={"servico_ids": [s30["id"], s60["id"]]})
    assert len(slots(client, p, s60, dia).json()) == 2  # 09:00 e 10:00


# ---------------- agendamentos ----------------
def test_agendar_conflito_por_profissional_e_cancelar(client):
    cliente, s, p1 = cenario(client)
    p2 = criar_profissional(client, "Dr. Caio", [s])
    criar_janela(client, p2)
    dia = proxima_segunda()
    inicio = iso(dia, "09:30")

    r = agendar(client, cliente, p1, s, inicio)
    assert r.status_code == 201
    ag = r.json()
    assert ag["fim"] == iso(dia, "10:00")

    assert agendar(client, cliente, p1, s, inicio).status_code == 409
    assert agendar(client, cliente, p2, s, inicio).status_code == 201  # outro profissional

    assert inicio not in [x["inicio"] for x in slots(client, p1, s, dia).json()]

    assert client.post(f"/agendamentos/{ag['id']}/cancelar").json()["status"] == "cancelado"
    assert client.post(f"/agendamentos/{ag['id']}/cancelar").status_code == 409
    assert agendar(client, cliente, p1, s, inicio).status_code == 201


def test_duracao_vem_do_servico(client):
    cliente, s30, p = cenario(client)
    s60 = criar_servico(client, "Procedimento", 60)
    client.put(f"/profissionais/{p['id']}/servicos", json={"servico_ids": [s30["id"], s60["id"]]})
    dia = proxima_segunda()
    r = agendar(client, cliente, p, s60, iso(dia, "09:00"))
    assert r.json()["fim"] == iso(dia, "10:00")
    # 10:30 + 60 min estoura a janela (termina 11:30)
    assert agendar(client, cliente, p, s60, iso(dia, "10:30")).status_code == 422


def test_fora_da_disponibilidade_passado_e_oferta_invalida(client):
    cliente, s, p = cenario(client)
    dia = proxima_segunda()
    assert agendar(client, cliente, p, s, iso(dia, "15:00")).status_code == 422
    assert agendar(client, cliente, p, s, iso(dia, "10:45")).status_code == 422  # termina 11:15
    assert agendar(client, cliente, p, s, (datetime.now() - timedelta(days=1)).isoformat()).status_code == 422

    outro = criar_servico(client, "Outro serviço", 20)
    assert agendar(client, cliente, p, outro, iso(dia, "09:00")).status_code == 422
    assert agendar(client, {"id": 999}, p, s, iso(dia, "09:00")).status_code == 404


# ---------------- bloqueios ----------------
def bloqueio_do_dia(dia, prof=None, motivo="Férias"):
    corpo = {"inicio": iso(dia, "00:00"), "fim": iso(dia + timedelta(days=1), "00:00"), "motivo": motivo}
    if prof:
        corpo["profissional_id"] = prof["id"]
    return corpo


def test_bloqueio_do_profissional_e_geral(client):
    cliente, s, p = cenario(client)
    outra = criar_profissional(client, "Dr. Caio", [s])
    criar_janela(client, outra)
    dia = proxima_segunda()

    r = client.post("/bloqueios", json=bloqueio_do_dia(dia, p))
    assert r.status_code == 201
    bloqueio = r.json()
    assert slots(client, p, s, dia).json() == []
    assert agendar(client, cliente, p, s, iso(dia, "09:00")).status_code == 409
    assert len(slots(client, outra, s, dia).json()) == 4  # não afeta o outro profissional

    assert client.delete(f"/bloqueios/{bloqueio['id']}").status_code == 204
    assert len(slots(client, p, s, dia).json()) == 4

    assert client.post("/bloqueios", json=bloqueio_do_dia(dia, motivo="Feriado")).status_code == 201
    assert slots(client, p, s, dia).json() == []
    assert slots(client, outra, s, dia).json() == []


def test_bloqueio_invalido_e_com_agendamentos_ativos(client):
    cliente, s, p = cenario(client)
    dia = proxima_segunda()
    invertido = {"inicio": iso(dia, "12:00"), "fim": iso(dia, "08:00")}
    assert client.post("/bloqueios", json=invertido).status_code == 422
    assert client.post("/bloqueios", json={**bloqueio_do_dia(dia), "profissional_id": 999}).status_code == 404

    ag = agendar(client, cliente, p, s, iso(dia, "09:00")).json()
    assert client.post("/bloqueios", json=bloqueio_do_dia(dia, p)).status_code == 409
    client.post(f"/agendamentos/{ag['id']}/cancelar")
    assert client.post("/bloqueios", json=bloqueio_do_dia(dia, p)).status_code == 201
    assert len(client.get("/bloqueios").json()) == 1


# ---------------- lembretes ----------------
def test_lembretes(client, falso):
    s = criar_servico(client)
    p = criar_profissional(client, servicos=[s])
    cliente = criar_cliente(client)
    amanha = date.today() + timedelta(days=1)
    criar_janela(client, p, "08:00:00", "18:00:00", dia=amanha.weekday())
    assert agendar(client, cliente, p, s, iso(amanha, "12:00")).status_code == 201

    enviar = lambda **params: client.post("/lembretes/enviar", params=params).json()

    assert enviar(antecedencia_horas=1) == {"enviados": 0, "falhas": 0}  # ainda longe

    falso.falhar = True
    assert enviar(antecedencia_horas=72) == {"enviados": 0, "falhas": 1}
    falso.falhar = False
    assert enviar(antecedencia_horas=72) == {"enviados": 1, "falhas": 0}  # falha é tentada de novo
    destinatario, assunto, mensagem = falso.enviados[0]
    assert destinatario == "ana@exemplo.com"
    assert "12:00" in mensagem and "Consulta" in mensagem

    assert enviar(antecedencia_horas=72) == {"enviados": 0, "falhas": 0}  # não repete

    ag2 = agendar(client, cliente, p, s, iso(amanha, "13:00")).json()
    client.post(f"/agendamentos/{ag2['id']}/cancelar")
    assert enviar(antecedencia_horas=72) == {"enviados": 0, "falhas": 0}  # cancelado não é avisado
