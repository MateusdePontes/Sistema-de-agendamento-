"""Lembretes de agendamento. O canal é plugável: basta implementar `Notificador`."""
import logging
import smtplib
from datetime import datetime, timedelta
from email.message import EmailMessage
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, models

log = logging.getLogger("agendamento.notificacoes")


class Notificador(Protocol):
    def enviar(self, destinatario: str, assunto: str, mensagem: str) -> None: ...


class NotificadorConsole:
    """Padrão quando não há SMTP configurado: só registra no log."""

    def enviar(self, destinatario: str, assunto: str, mensagem: str) -> None:
        log.warning("[lembrete simulado] para=%s | %s\n%s", destinatario, assunto, mensagem)


class NotificadorSMTP:
    def enviar(self, destinatario: str, assunto: str, mensagem: str) -> None:
        msg = EmailMessage()
        msg["From"] = config.SMTP_FROM
        msg["To"] = destinatario
        msg["Subject"] = assunto
        msg.set_content(mensagem)
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as servidor:
            servidor.starttls()
            if config.SMTP_USER:
                servidor.login(config.SMTP_USER, config.SMTP_PASSWORD or "")
            servidor.send_message(msg)


def obter_notificador() -> Notificador:
    return NotificadorSMTP() if config.SMTP_HOST else NotificadorConsole()


def enviar_lembretes(
    db: Session,
    notificador: Notificador,
    antecedencia_horas: int | None = None,
    agora: datetime | None = None,
) -> dict[str, int]:
    """Envia lembrete dos agendamentos ativos que começam nas próximas N horas.

    Cada agendamento só é marcado como lembrado se o envio der certo,
    então falhas são tentadas de novo na próxima execução.
    """
    horas = antecedencia_horas or config.LEMBRETE_ANTECEDENCIA_HORAS
    agora = agora or datetime.now()
    stmt = (
        select(models.Agendamento)
        .where(
            models.Agendamento.status == models.STATUS_AGENDADO,
            models.Agendamento.lembrete_enviado_em.is_(None),
            models.Agendamento.inicio > agora,
            models.Agendamento.inicio <= agora + timedelta(hours=horas),
        )
        .order_by(models.Agendamento.inicio)
    )
    enviados = falhas = 0
    for ag in db.scalars(stmt).all():
        cliente = db.get(models.Cliente, ag.cliente_id)
        profissional = db.get(models.Profissional, ag.profissional_id)
        servico = db.get(models.Servico, ag.servico_id)
        mensagem = (
            f"Olá, {cliente.nome}!\n\n"
            f"Lembrete do seu atendimento: {servico.nome} com {profissional.nome} "
            f"em {ag.inicio:%d/%m/%Y} às {ag.inicio:%H:%M}.\n\n"
            "Se precisar remarcar ou cancelar, entre em contato com a gente."
        )
        try:
            notificador.enviar(cliente.email, f"Lembrete: {servico.nome} em {ag.inicio:%d/%m às %H:%M}", mensagem)
        except Exception:
            log.exception("Falha ao enviar lembrete do agendamento %s", ag.id)
            falhas += 1
            continue
        ag.lembrete_enviado_em = agora
        enviados += 1
    db.commit()
    return {"enviados": enviados, "falhas": falhas}
