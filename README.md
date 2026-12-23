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

Se você já tinha o ambiente criado antes da Sprint 5, rode o `pip install -r requirements.txt` de novo: entraram o Flask-WTF (proteção dos formulários) e o pytest (testes).

## Testes

```powershell
.venv\Scripts\python -m pytest
```

Para ver o nome de cada teste: `.venv\Scripts\python -m pytest -v`. Os testes usam um banco na memória e não mexem no `instance/salao.db`.

## Acesso inicial

O comando `init-db` cria as tabelas e um usuário administrador:

- usuário: `admin`
- senha: `admin`

Troque essa senha antes de usar o sistema de verdade, e defina a variável de ambiente `SECRET_KEY` com um valor aleatório.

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
| GET | `/agendamentos/<id>` | Detalhe do agendamento, com o histórico de status |
| GET | `/avisos/` | Avisos automáticos (pedido recebido, confirmado, cancelado...) |

As rotas `/admin` exigem perfil `admin`. Profissionais entram pelo mesmo `/login`, com o e-mail e a senha cadastrados pelo admin.

## API (JSON)

As mesmas funções também existem em JSON, em `/api/...`. A lista completa está na seção 10 do [PROJECT_DESCRIPTION.md](PROJECT_DESCRIPTION.md).

As rotas `GET` dá para abrir direto no navegador (se você estiver logado no site, a API usa o mesmo login). Por exemplo: http://127.0.0.1:5000/api/servicos

Para as outras, no PowerShell, com o servidor rodando:

```powershell
# Guarda o login entre um comando e outro
$s = New-Object Microsoft.PowerShell.Commands.WebRequestSession
$api = "http://127.0.0.1:5000/api"

Invoke-RestMethod "$api/auth/login" -Method Post -WebSession $s -ContentType "application/json" -Body '{"email": "admin", "senha": "admin"}'
Invoke-RestMethod "$api/agendamentos" -WebSession $s
Invoke-RestMethod "$api/agendamentos/1/status" -Method Patch -WebSession $s -ContentType "application/json" -Body '{"status": "confirmado"}'
Invoke-RestMethod "$api/avisos" -WebSession $s
```

Erros voltam como `{"erro": "mensagem"}` com o código HTTP certo (400, 401, 403, 404 ou 500).

## Fontes e fotos

As fontes Bodoni Moda e Jost ficam em `app/static/fonts` (licença SIL Open Font License, livres para uso). As fotos da página inicial são do Unsplash (licença gratuita) e carregam direto de lá, então precisam de internet. Os endereços ficam no topo de `app/templates/landing.html` (`FOTOS`); para usar fotos da sua barbearia, salve em `app/static/img` e troque o endereço por `url_for('static', filename='img/nome.jpg')`.
