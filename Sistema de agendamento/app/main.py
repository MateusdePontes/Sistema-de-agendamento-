from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .database import Base, engine
from .routers import (
    agendamentos,
    auth,
    bloqueios,
    clientes,
    disponibilidade,
    lembretes,
    profissionais,
    servicos,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Sistema de Agendamento",
    description=(
        "Clientes, profissionais, serviços, disponibilidade semanal, bloqueio de datas, "
        "agendamentos e lembretes. Faça login em `/auth/login` e use o botão **Authorize**."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

for modulo in (
    auth,
    clientes,
    servicos,
    profissionais,
    disponibilidade,
    bloqueios,
    agendamentos,
    lembretes,
):
    app.include_router(modulo.router)


@app.get("/", tags=["Status"])
def raiz():
    return {"status": "ok", "docs": "/docs", "interface": "/app/"}


app.mount(
    "/app", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="interface"
)
