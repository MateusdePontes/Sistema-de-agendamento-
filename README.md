# 📅 Sistema de Agendamento

Sistema completo de agendamento: **clientes, profissionais, serviços com durações diferentes, disponibilidade semanal, bloqueio de datas, agendamentos e lembretes por e-mail**, com login (JWT) e interface web. Garante que nunca existam dois atendimentos no mesmo horário para o mesmo profissional.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![JWT](https://img.shields.io/badge/auth-JWT-000000?logo=jsonwebtokens&logoColor=white)
![Testes](https://img.shields.io/badge/testes-pytest-0A9EDC?logo=pytest&logoColor=white)
![Licença](https://img.shields.io/badge/licença-MIT-green)

---

## 📌 Sobre o projeto

Clínicas, salões, consultórios e profissionais autônomos costumam controlar a agenda por WhatsApp, papel ou planilha. Isso gera horários em duplicidade, marcações fora do expediente, atendimentos em feriados e clientes que esquecem o compromisso.

Este projeto centraliza tudo em um único sistema: o administrador configura serviços, profissionais e horários de atendimento; a recepção marca os atendimentos; e o sistema só aceita marcações válidas e avisa o cliente antes do horário.

## 🖼️ Demonstração

Interface web (`/app/`):

![Interface web](docs/img/interface.png)

Documentação interativa da API (`/docs`):

![Documentação da API](docs/img/swagger.png)

Tentativa de agendar um horário já ocupado (`409 Conflict`):

![Conflito de horário](docs/img/conflito.png)

## 🎯 Problemas que o projeto resolve

### Problemas de negócio

| Problema | Como foi resolvido |
|---|---|
| **Dois clientes no mesmo horário com o mesmo profissional** | Antes de salvar, o sistema checa se o intervalo se sobrepõe a outro agendamento ativo **do mesmo profissional** e responde `409`. Pega sobreposição parcial (09:30–10:00 conflita com 09:45–10:15). Profissionais diferentes podem atender ao mesmo tempo. |
| **Serviços com durações diferentes** | Cada serviço tem sua duração. O agendamento calcula o horário de término a partir do serviço, e os horários livres já saem na medida certa (30 min, 60 min etc.). |
| **Profissional marcado para algo que não faz** | Cada profissional é vinculado aos serviços que realiza. Combinações inválidas são recusadas. |
| **Marcações fora do expediente** | Só é possível agendar dentro das janelas semanais do profissional. Um atendimento que começa no expediente mas termina depois dele também é recusado. |
| **Atendimento em feriado, férias ou folga** | Bloqueios de período, por profissional ou gerais (feriado vale para todos). Horários bloqueados somem da lista de livres e não aceitam agendamento. |
| **Bloquear um período que já tem clientes marcados** | O bloqueio é recusado (`409`) informando quantos agendamentos ativos existem, para que sejam cancelados antes e ninguém seja pego de surpresa. |
| **Clientes que esquecem o horário** | Lembretes por e-mail para quem tem atendimento nas próximas horas. Cada agendamento é avisado uma única vez, e falhas de envio são tentadas de novo na execução seguinte. |
| **Qualquer pessoa mexendo na agenda** | Login com JWT. Atendentes cuidam de clientes e agendamentos; só administradores alteram serviços, profissionais, horários, bloqueios e usuários. |
| **Não saber o que ainda está livre** | `/disponibilidade/slots` mostra os horários vagos por profissional, serviço e data, descontando agendamentos, bloqueios e horários que já passaram. |
| **Agendamento no passado, cadastro duplicado, perda de histórico** | Marcações no passado são recusadas, o e-mail do cliente é único e clientes com histórico não podem ser removidos. Cancelar libera o horário sem apagar o registro. |

### Problemas técnicos

| Problema | Decisão tomada |
|---|---|
| Regras de negócio misturadas com HTTP | Regras em `services.py` e `notificacoes.py`, sem dependência do framework web. As rotas validam, chamam os serviços e traduzem o resultado em status HTTP. |
| Senhas e acesso | Senhas guardadas com PBKDF2-SHA256 (200 mil iterações, sal aleatório, comparação em tempo constante). Tokens JWT com expiração. Mensagem de login idêntica para e-mail inexistente e senha errada. |
| Primeiro acesso sem usuário | O primeiro cadastro vira administrador automaticamente. Depois disso, só administradores criam usuários. |
| Canal de lembrete preso a um provedor | O envio é uma interface (`Notificador`). Há implementação SMTP e uma de log (padrão, sem configuração). Trocar ou adicionar canal não mexe nas regras. |
| Dados inválidos chegando ao banco | Toda entrada passa por modelos Pydantic (e-mail, dia da semana 0–6, duração 1–480 min, fim maior que início, tamanhos máximos). |
| Testes lentos ou que sujam o banco real | A conexão é injetada (`Depends(get_db)`). Os testes usam SQLite em memória, isolado a cada teste, e um notificador falso. |
| Dependência de um banco específico | `DATABASE_URL` define o banco. SQLite por padrão; PostgreSQL ou MySQL trocando só a variável. |
| Regressões ao evoluir | 21 testes automatizados e GitHub Actions em Python 3.10 e 3.12 a cada push e pull request. |

## 🛠️ Tecnologias utilizadas

| Tecnologia | Uso no projeto | Por que foi escolhida |
|---|---|---|
| **Python 3.10+** | Linguagem principal | Legível e com tipagem moderna. |
| **FastAPI** | API REST | Validação automática, código enxuto e documentação interativa em `/docs`. |
| **SQLAlchemy 2.0** | ORM | Consultas em Python e portabilidade entre bancos. |
| **SQLite** | Banco padrão | Zero configuração: clonar e rodar. |
| **Pydantic v2** | Validação e serialização | Só dados válidos entram e saem da API. |
| **PyJWT** | Tokens de acesso | Autenticação sem estado, padrão de mercado. |
| **hashlib (PBKDF2)** | Hash de senhas | Biblioteca padrão do Python, sem dependências extras. |
| **smtplib** | Envio de e-mail | Biblioteca padrão; funciona com qualquer provedor SMTP. |
| **HTML + CSS + JavaScript puro** | Interface web | Sem build e sem dependências: servida pela própria API em `/app/`. |
| **Uvicorn** | Servidor ASGI | Servidor padrão do FastAPI. |
| **Pytest + HTTPX** | Testes | Testes de ponta a ponta sobre a API, com banco isolado. |
| **GitHub Actions** | Integração contínua | Roda os testes a cada alteração. |

## 🚀 Como rodar

```bash
git clone https://github.com/SEU-USUARIO/agendamento.git
cd agendamento

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

- Interface web: http://127.0.0.1:8000/app/
- Documentação da API: http://127.0.0.1:8000/docs

No **primeiro acesso**, a interface pede para criar a conta de administrador. Depois, cadastre serviços, profissionais e horários de atendimento na aba **Configuração** e já pode agendar.

> **Atualizando da versão 1?** O modelo de dados mudou (profissionais, serviços, usuários). Apague o arquivo `agendamento.db` antes de subir; o sistema recria as tabelas.

### Configuração (variáveis de ambiente)

Veja `.env.example`. Em produção, **defina sempre `SECRET_KEY`**.

| Variável | Padrão | Descrição |
|---|---|---|
| `SECRET_KEY` | valor de desenvolvimento | Chave que assina os tokens JWT. Gere com `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `TOKEN_EXPIRA_MINUTOS` | `480` | Validade do login. |
| `DATABASE_URL` | `sqlite:///./agendamento.db` | Ex.: `postgresql+psycopg://user:senha@host/db`. |
| `LEMBRETE_ANTECEDENCIA_HORAS` | `24` | Quantas horas antes avisar o cliente. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | vazio / `587` | Servidor de e-mail. Sem `SMTP_HOST`, os lembretes só aparecem no log. |

## 🔔 Lembretes por e-mail

Dois jeitos de disparar:

```bash
# 1. Pela API (administrador)
curl -X POST "localhost:8000/lembretes/enviar" -H "Authorization: Bearer $TOKEN"

# 2. Por linha de comando, ideal para agendar no cron
python -m app.cli_lembretes
```

Exemplo de cron (a cada hora):

```
0 * * * * cd /caminho/agendamento && .venv/bin/python -m app.cli_lembretes
```

Só recebem lembrete agendamentos **ativos**, dentro da janela de antecedência e ainda não avisados.

## 🔎 Exemplo de uso pela API

```bash
# Primeiro acesso: cria o administrador e faz login
curl -X POST localhost:8000/auth/registrar -H "Content-Type: application/json" \
  -d '{"nome": "Admin", "email": "admin@exemplo.com", "senha": "senha-forte-123"}'
TOKEN=$(curl -s -X POST localhost:8000/auth/login \
  -d "username=admin@exemplo.com&password=senha-forte-123" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
H="Authorization: Bearer $TOKEN"; J="Content-Type: application/json"

# Serviço, profissional (que faz esse serviço) e horário de atendimento (0 = segunda)
curl -X POST localhost:8000/servicos -H "$H" -H "$J" -d '{"nome": "Consulta", "duracao_minutos": 30}'
curl -X POST localhost:8000/profissionais -H "$H" -H "$J" -d '{"nome": "Dra. Bia", "servico_ids": [1]}'
curl -X POST localhost:8000/disponibilidade -H "$H" -H "$J" \
  -d '{"profissional_id": 1, "dia_semana": 0, "hora_inicio": "09:00", "hora_fim": "12:00"}'

# Cliente, horários livres e agendamento
curl -X POST localhost:8000/clientes -H "$H" -H "$J" -d '{"nome": "Ana Souza", "email": "ana@exemplo.com"}'
curl "localhost:8000/disponibilidade/slots?profissional_id=1&servico_id=1&data=2027-01-04"
curl -X POST localhost:8000/agendamentos -H "$H" -H "$J" \
  -d '{"cliente_id": 1, "profissional_id": 1, "servico_id": 1, "inicio": "2027-01-04T09:30:00"}'

# Bloquear o Natal para todos
curl -X POST localhost:8000/bloqueios -H "$H" -H "$J" \
  -d '{"inicio": "2027-12-25T00:00", "fim": "2027-12-26T00:00", "motivo": "Natal"}'
```

## 📚 Endpoints

Acesso: 🌐 público · 🔑 qualquer usuário logado · 🛡️ administrador

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| GET | `/auth/status` | 🌐 | Informa se falta criar o primeiro administrador |
| POST | `/auth/registrar` | 🌐 / 🛡️ | Primeiro usuário (admin); depois só admin cria usuários |
| POST | `/auth/login` | 🌐 | Devolve o token JWT (`username` = e-mail) |
| GET | `/auth/eu` | 🔑 | Dados do usuário logado |
| POST / GET | `/clientes` | 🔑 | Criar / listar (`?busca=`) |
| GET / PUT / DELETE | `/clientes/{id}` | 🔑 | Consultar / editar / remover |
| GET | `/servicos` | 🌐 | Listar serviços |
| POST / PUT | `/servicos`, `/servicos/{id}` | 🛡️ | Criar / editar (inclui `ativo`) |
| GET | `/profissionais` | 🌐 | Listar (`?servico_id=`) |
| POST / PUT | `/profissionais`, `/profissionais/{id}` | 🛡️ | Criar / editar nome e `ativo` |
| PUT | `/profissionais/{id}/servicos` | 🛡️ | Definir os serviços que realiza |
| GET | `/disponibilidade` | 🌐 | Janelas semanais (`?profissional_id=`) |
| POST / DELETE | `/disponibilidade`, `/disponibilidade/{id}` | 🛡️ | Criar / remover janela |
| GET | `/disponibilidade/slots` | 🌐 | Horários livres (`?profissional_id=&servico_id=&data=`) |
| GET | `/bloqueios` | 🔑 | Listar bloqueios |
| POST / DELETE | `/bloqueios`, `/bloqueios/{id}` | 🛡️ | Criar / remover bloqueio |
| POST / GET | `/agendamentos` | 🔑 | Criar / listar (`?data=&cliente_id=&profissional_id=&status=`) |
| GET | `/agendamentos/{id}` | 🔑 | Consultar |
| POST | `/agendamentos/{id}/cancelar` | 🔑 | Cancelar |
| POST | `/lembretes/enviar` | 🛡️ | Enviar lembretes pendentes (`?antecedencia_horas=`) |

### Códigos de resposta

| Código | Quando acontece |
|---|---|
| `401` | Sem token, token inválido/expirado ou login incorreto |
| `403` | Usuário sem permissão de administrador |
| `404` | Cliente, profissional, serviço, agendamento ou janela inexistente |
| `409` | Horário ocupado ou bloqueado, e-mail duplicado, janela sobreposta, bloqueio sobre agendamentos ativos, cliente com histórico |
| `422` | Dados inválidos, horário no passado, fora da disponibilidade ou profissional que não faz o serviço |

## 🧪 Testes

```bash
pytest -v
```

Os 21 testes cobrem: cadastro de clientes, serviços e profissionais, janelas por profissional, geração de horários pela duração do serviço, conflitos (e a ausência deles entre profissionais diferentes), cancelamento, bloqueios individuais e gerais, lembretes (sem repetição, com retentativa e ignorando cancelados), envio SMTP, datas com fuso horário, primeiro acesso, login, token expirado, permissões e hash de senha.

## 🗂️ Estrutura

```
app/
├── main.py             # aplicação FastAPI, rotas e interface web
├── config.py           # variáveis de ambiente
├── database.py         # conexão e sessão
├── models.py           # tabelas (SQLAlchemy)
├── schemas.py          # validação de entrada e saída (Pydantic)
├── security.py         # hash de senha, JWT e permissões
├── services.py         # regras: conflitos, disponibilidade, bloqueios, horários livres
├── notificacoes.py     # lembretes e canais de envio (SMTP / log)
├── cli_lembretes.py    # comando para rodar no cron
├── routers/            # auth, clientes, servicos, profissionais,
│                       # disponibilidade, bloqueios, agendamentos, lembretes
└── static/index.html   # interface web
tests/                  # testes automatizados
.github/workflows/      # integração contínua
```

## ⚠️ Limitações conhecidas

- **Concorrência:** a verificação de conflito é feita na aplicação. Duas requisições simultâneas para o mesmo horário podem, em tese, passar juntas. Em produção, reforce com constraint no banco (ex.: PostgreSQL com `EXCLUDE`).
- **Fuso horário:** horários locais do servidor, sem timezone.
- **Login sem limite de tentativas:** em produção, coloque a API atrás de um proxy com rate limit.
- **Token no navegador:** a interface guarda o JWT em `localStorage`. Sirva sempre por HTTPS.
- **Lembretes só por e-mail**, e disparados por cron ou pela rota. Não há agendador interno.
- **Sem migrações:** mudanças no modelo exigem recriar o banco ou usar Alembic.
- **Sem portal do cliente:** quem agenda é a equipe, não o cliente final.

## 🔭 Próximos passos

- [ ] Lembretes por WhatsApp (basta implementar um novo `Notificador`)
- [ ] Remarcação de agendamentos
- [ ] Autoagendamento pelo cliente
- [ ] Migrações com Alembic
- [ ] Limite de tentativas de login
