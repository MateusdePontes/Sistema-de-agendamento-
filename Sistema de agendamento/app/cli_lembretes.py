"""Uso em cron:  python -m app.cli_lembretes"""
from .database import Base, SessionLocal, engine
from .notificacoes import enviar_lembretes, obter_notificador


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        resultado = enviar_lembretes(db, obter_notificador())
    print(f"Lembretes enviados: {resultado['enviados']} | falhas: {resultado['falhas']}")


if __name__ == "__main__":
    main()
