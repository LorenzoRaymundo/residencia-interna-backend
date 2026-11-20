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

O banco fica em `instance/salao.db`. Depois de atualizar o código, rode `init-db` de novo: ele cria as tabelas novas sem apagar os dados.

## Rotas atuais

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Landing page (lista serviços e profissionais) |
| GET, POST | `/login` | Login |
| GET, POST | `/registro` | Cadastro de cliente |
| POST | `/logout` | Logout |
| GET | `/admin/` | Painel do administrador |
| GET, POST | `/admin/areas` | Lista e cria áreas |
| POST | `/admin/areas/<id>/excluir` | Exclui área sem serviços |
| GET | `/admin/servicos` | Lista serviços |
| GET, POST | `/admin/servicos/novo`, `/admin/servicos/<id>/editar` | Cria / edita serviço |
| GET | `/admin/profissionais` | Lista profissionais |
| GET, POST | `/admin/profissionais/novo`, `/admin/profissionais/<id>/editar` | Cria / edita profissional (e o login dele) |
| GET | `/admin/profissionais/<id>/agenda` | Jornada de trabalho e bloqueios do profissional |
| POST | `/admin/profissionais/<id>/jornada`, `/admin/jornada/<id>/excluir` | Adiciona / remove faixa de trabalho |
| POST | `/admin/profissionais/<id>/bloqueios`, `/admin/bloqueios/<id>/excluir` | Adiciona / remove bloqueio |
| GET | `/agendamentos/` | Lista agendamentos (cliente: os seus; profissional: a sua agenda; admin: todos) |
| GET, POST | `/agendamentos/novo` | Cliente agenda: escolhe serviço, profissional e dia, e clica num horário livre |
| POST | `/agendamentos/<id>/cancelar` | Cancela (dono até 2h antes; admin sempre) |
| POST | `/agendamentos/<id>/status` | Admin confirma ou conclui |

As rotas `/admin` exigem perfil `admin`. Profissionais entram pelo mesmo `/login`, com o e-mail e a senha cadastrados pelo admin.
