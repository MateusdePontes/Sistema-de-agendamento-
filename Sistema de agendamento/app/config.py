import os

SECRET_KEY = os.getenv("SECRET_KEY", "dev-inseguro-troque-em-producao")
ALGORITHM = "HS256"
TOKEN_EXPIRA_MINUTOS = int(os.getenv("TOKEN_EXPIRA_MINUTOS", "480"))

LEMBRETE_ANTECEDENCIA_HORAS = int(os.getenv("LEMBRETE_ANTECEDENCIA_HORAS", "24"))
SMTP_HOST = os.getenv("SMTP_HOST") or None
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER") or None
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD") or None
SMTP_FROM = os.getenv("SMTP_FROM") or SMTP_USER or "agendamento@localhost"
