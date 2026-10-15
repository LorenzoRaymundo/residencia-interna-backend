# Raymundo's Barber

Sistema de agendamento da Raymundo's Barber (Flask + Flask-Login + SQLAlchemy + SQLite). Veja o escopo completo em [PROJECT_DESCRIPTION.md](PROJECT_DESCRIPTION.md).

## Como rodar

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\flask --app app init-db
.venv\Scripts\flask --app app run --debug
```

Acesse http://127.0.0.1:5000.

## Acesso inicial

O comando `init-db` cria as tabelas e um usuário administrador:

- usuário: `admin`
- senha: `admin`

O banco fica em `instance/salao.db`.

## Rotas atuais

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Landing page (incompleta) |
| GET, POST | `/login` | Login |
| POST | `/logout` | Logout |
