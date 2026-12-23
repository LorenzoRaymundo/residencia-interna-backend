# Sistema de Agendamento para Salão de Beleza

> Back-end web em Python (Flask + Flask-Login) com SQLAlchemy sobre banco SQLite3, expondo uma API REST para agendamento online de horários em salão de beleza e estética.

Desafio da Residência de Desenvolvimento de Software.

---

## 1. Contexto e problema

Um salão de beleza e estética realiza seus agendamentos de forma manual, por WhatsApp ou telefone. Esse modelo gera:

- conflitos de horários (dois clientes marcados para o mesmo profissional);
- retrabalho na confirmação e remarcação de horários;
- falta de controle gerencial sobre a agenda, cancelamentos e faltas.

O projeto simula a digitalização desse processo: clientes agendam sozinhos, pelo sistema, e recebem confirmações automáticas, enquanto a administração controla a agenda.

## 2. Objetivo

Desenvolver um sistema back-end web para salão de beleza e estética, com foco em:

- **agendamento online** de horários;
- **catálogo** de serviços e áreas do salão (cabelo, estética facial, manicure, massagens, etc.);
- **profissionais** e sua disponibilidade;
- **confirmações automáticas** de agendamento.

## 3. Objetivos de aprendizagem

Ao final do desafio, o projeto deve demonstrar a capacidade de:

- desenvolver uma aplicação web completa com autenticação e controle de acesso;
- implementar um sistema de agendamento com regras de disponibilidade;
- modelar e estruturar um banco de dados relacional;
- implementar regras de negócio (cancelamentos, bloqueio de horários, confirmação de agendamento);
- organizar, documentar e versionar o código;
- evidenciar a evolução técnica ao longo da residência.

## 4. Tecnologias

| Camada | Tecnologia |
|---|---|
| Linguagem | Python |
| Framework web / API | Flask |
| Autenticação e sessão | Flask-Login |
| ORM | SQLAlchemy (modelos, relacionamentos e consultas) |
| Banco de dados | SQLite 3 |
| Formato da API | REST, JSON |
| Proteção CSRF | Flask-WTF |
| Testes | pytest |
| Versionamento | Git |

## 5. Escopo funcional

### 5.1 Autenticação e controle de acesso

- Cadastro e login de **clientes**.
- Login de **administradores** (gerência/recepção) com permissões ampliadas.
- Proteção das rotas via Flask-Login: cada perfil acessa apenas o que lhe cabe.

### 5.2 Catálogo

- **Áreas** do salão (cabelo, estética facial, manicure, massagens, ...).
- **Serviços**, com duração, preço e área à qual pertencem.
- **Profissionais**, com as áreas/serviços que executam.

### 5.3 Agenda e disponibilidade

- Definição da jornada de trabalho de cada profissional (dias e faixas de horário).
- Cálculo dos horários livres, levando em conta a duração do serviço.
- Bloqueio de horários (folgas, intervalos, manutenção) pelo administrador.
- Prevenção de conflitos: não é possível criar dois agendamentos sobrepostos para o mesmo profissional.

### 5.4 Agendamentos

- Cliente cria, consulta e cancela os próprios agendamentos.
- Administrador visualiza e gerencia todos os agendamentos.
- Estados do agendamento: `pendente`, `confirmado`, `cancelado`, `concluído`.
- Regras de cancelamento (ex.: permitido até X horas antes do horário).

### 5.5 Confirmações

- Ao criar um agendamento, o sistema registra a confirmação e a disponibiliza ao cliente pela API.
- Mudanças de estado geram registro de histórico.

## 6. Requisitos não funcionais

- Senhas armazenadas com hash (nunca em texto puro).
- Validação de entrada em todas as rotas da API.
- Respostas de erro padronizadas em JSON, com código HTTP adequado.
- Código organizado em camadas (rotas, serviços/regras de negócio, acesso a dados via SQLAlchemy).
- Esquema do banco definido por modelos SQLAlchemy

## 7. Modelo de dados (proposta inicial)

Cada tabela abaixo será implementada como uma classe de modelo SQLAlchemy (`db.Model`), com chaves estrangeiras (FOREGIN_KEYS) e relacionamentos (`relationship`) em vez de SQL manual.

| Tabela | Principais campos |
|---|---|
| `usuarios` | id, nome, email (único), senha_hash, perfil (`cliente` / `profissional` / `admin`) |
| `areas` | id, nome (único) |
| `servicos` | id, area_id, nome, duracao_minutos, preco (`Numeric(10,2)`), ativo |
| `profissionais` | id, usuario_id (único), ativo |
| `profissional_servicos` | profissional_id, servico_id |
| `disponibilidades` | id, profissional_id, dia_semana, hora_inicio, hora_fim |
| `bloqueios` | id, profissional_id, inicio, fim, motivo |
| `agendamentos` | id, cliente_id, profissional_id, servico_id, inicio, fim, status, criado_em |
| `historico_agendamentos` | id, agendamento_id, status_anterior, status_novo, alterado_em, alterado_por_id |
| `avisos` | id, usuario_id, agendamento_id, mensagem, criado_em, lido |

Relacionamentos principais: um serviço pertence a uma área; profissionais e serviços se relacionam de muitos para muitos; um agendamento liga um cliente, um profissional e um serviço em um intervalo de tempo.

Decisões de modelagem:

- **Profissional tem login.** Nome, e-mail e senha ficam em `usuarios` (perfil `profissional`); `profissionais` guarda só o que é do profissional e aponta para o usuário (1:1).
- **Preço em `Numeric`, não `Float`**, para não haver erro de arredondamento em centavos.
- **Serviços e profissionais são desativados (`ativo = False`), não apagados**, para não quebrar agendamentos existentes. Uma área só pode ser excluída se não tiver serviços.

## 8. Painel administrativo (telas HTML)

O cadastro do catálogo é feito por telas HTML em `/admin`, acessíveis apenas ao perfil `admin` (sem login → redireciona para `/login`; outro perfil → 403).

| Tela | Rota | O que faz |
|---|---|---|
| Painel | `/admin/` | Links para os cadastros |
| Áreas | `/admin/areas` | Lista e cria áreas; exclui área sem serviços |
| Serviços | `/admin/servicos` | Lista, cria e edita serviços (nome, área, duração, preço, ativo) |
| Profissionais | `/admin/profissionais` | Cria e edita o profissional junto com o login dele (nome, e-mail, senha), os serviços que executa e se está ativo |

Código em `app/admin/routes.py` (blueprint `admin`), telas em `app/templates/admin/` e o decorator `admin_required` em `app/auth/decorators.py`.

## 9. Agendamentos (telas HTML)

| Tela / ação | Rota | Quem |
|---|---|---|
| Criar conta | `/registro` | público (sempre cria `cliente`) |
| Lista | `/agendamentos/` | cliente vê os seus, profissional vê a sua agenda, admin vê todos |
| Agendar | `/agendamentos/novo` | cliente: escolhe o serviço, depois o profissional (só quem faz o serviço) e a data/hora |
| Cancelar | `POST /agendamentos/<id>/cancelar` | dono ou admin |
| Mudar status | `POST /agendamentos/<id>/status` | admin |

Regras (em `app/servicos/agendamentos.py`, fora das rotas):

- `fim = inicio + duração do serviço`, gravado no agendamento.
- **Conflito:** não pode haver outro agendamento `pendente` ou `confirmado` do mesmo profissional cujo intervalo se sobreponha (`inicio_existente < fim_novo` e `fim_existente > inicio_novo`). Horários encostados (um termina 10:30, outro começa 10:30) são permitidos.
- Só no futuro; serviço e profissional precisam estar ativos e o profissional precisa executar o serviço.
- **Transições de status:** `pendente → confirmado | cancelado`, `confirmado → concluido | cancelado`. `cancelado` e `concluido` são finais.
- **Cancelamento:** o cliente só cancela até `CANCELAMENTO_HORAS_MINIMAS` (2 h, em `config.py`) antes; o admin cancela a qualquer momento.

## 9.1 Agenda do profissional: jornada, bloqueios e horários livres (Sprint 3)

| Tela / ação | Rota | Quem |
|---|---|---|
| Agenda do profissional | `/admin/profissionais/<id>/agenda` | admin (link "Agenda" na lista de profissionais) |
| Adicionar / remover faixa de trabalho | `POST /admin/profissionais/<id>/jornada`, `POST /admin/jornada/<id>/excluir` | admin |
| Adicionar / remover bloqueio | `POST /admin/profissionais/<id>/bloqueios`, `POST /admin/bloqueios/<id>/excluir` | admin |
| Agendar (agora em 3 passos) | `/agendamentos/novo` | cliente: serviço → profissional e dia → clica num horário livre |

Regras (em `app/servicos/agenda.py`):

- **Jornada:** cada profissional tem faixas por dia da semana (`disponibilidades`). Pode ter mais de uma por dia (ex.: 09:00–12:00 e 13:00–18:00, deixando o almoço fora). Faixas do mesmo dia não podem se sobrepor. Sem jornada cadastrada, ninguém consegue agendar com o profissional.
- **Bloqueio:** período com início, fim e motivo (folga, consulta, manutenção). Não pode ser criado por cima de agendamento `pendente`/`confirmado`: o admin cancela ou remarca antes.
- **Horários livres:** para o serviço e o dia escolhidos, o sistema percorre cada faixa da jornada de `INTERVALO_HORARIOS_MINUTOS` (30 min, em `config.py`) em 30 min e oferece o horário se o serviço inteiro couber na faixa, não bater em bloqueio nem em outro agendamento e estiver no futuro.
- **Na criação do agendamento** as mesmas regras são checadas de novo (jornada, bloqueio, conflito), porque outra pessoa pode ter marcado o horário enquanto a tela estava aberta.

## 9.2 Histórico e confirmações automáticas (Sprint 4)

| Tela | Rota | Quem |
|---|---|---|
| Detalhe do agendamento, com histórico | `/agendamentos/<id>` (clique no nome do serviço na lista) | dono, profissional do horário ou admin |
| Avisos | `/avisos/` (link "Avisos" no topo, com a quantidade de não lidos) | qualquer usuário logado |

- **Histórico:** toda mudança de status grava uma linha em `historico_agendamentos` com o status anterior, o novo, quando e quem mudou. A criação é a primeira linha (sem status anterior).
- **Confirmações automáticas:** a cada mudança o sistema grava um aviso (`avisos`) para o cliente: pedido recebido, confirmado, cancelado ou concluído. O profissional recebe aviso de agendamento novo e de cancelamento. Faz o papel de um e-mail de confirmação, sem depender de servidor de e-mail.
- O agendamento, a linha do histórico e o aviso são gravados juntos, no mesmo `commit`: ou ficam os três, ou nenhum.
- Regras em `app/servicos/agendamentos.py` (histórico) e `app/servicos/avisos.py` (mensagens).

## 9.3 Testes, segurança e refatoração (Sprint 5)

**Testes automatizados** (pasta `tests/`, rodam com `pytest`): 72 testes, cada um com banco novo na memória.

| Arquivo | O que testa |
|---|---|
| `test_agendamentos.py` | criar, conflito, horários encostados, passado, fora da jornada, serviço/profissional inativo, transições de status, antecedência do cancelamento, histórico e avisos, quem vê e quem cancela |
| `test_agenda.py` | faixas de jornada, bloqueios (inclusive de vários dias) e cálculo dos horários livres |
| `test_usuarios.py` | cadastro, e-mail repetido, hash da senha, login |
| `test_api.py` | códigos HTTP (400, 401, 403, 404), formato `{"erro": ...}`, entrada malformada |
| `test_seguranca.py` | rotas protegidas, redirecionamento depois do login, CSRF, cookies, cadastro que tenta virar admin |

**Revisão de segurança.** Problemas encontrados e corrigidos:

- **CSRF:** os formulários não tinham proteção; outro site podia, por exemplo, cancelar um horário de quem estivesse logado. Agora todo formulário leva um código secreto (Flask-WTF `CSRFProtect`) e os cookies usam `SameSite=Lax`. A API fica de fora porque só aceita corpo JSON, que um formulário de outro site não consegue enviar.
- **Redirecionamento aberto:** `/login?next=/\site-falso.com` mandava o usuário para outro site depois do login. Barras invertidas agora são recusadas.
- **Erro 500 com data com fuso:** `"2026-11-23T10:00-03:00"` derrubava a criação de agendamento. Datas com fuso agora voltam erro 400 com mensagem (`app/servicos/datas.py`).
- **Preço "Infinity":** o formulário de serviço aceitava. Agora só números finitos.
- E-mail passou a ser guardado e comparado em minúsculas (antes `Maria@x.com` e `maria@x.com` viravam duas contas).
- A API devolve erro 500 em JSON, sem mostrar detalhes internos.

Pontos conhecidos que ficam para depois: a `SECRET_KEY` e a senha `admin/admin` de desenvolvimento precisam ser trocadas antes de publicar (o app avisa no terminal), e o login não limita tentativas erradas.

**Refatoração:**

- `horarios_livres` busca os agendamentos e bloqueios do dia uma vez só, em vez de duas consultas por horário testado.
- Validação do formulário de profissional saiu da rota e foi para `app/servicos/usuarios.py`, reaproveitando o tamanho mínimo de senha do cadastro.
- A tela de detalhe usa a regra `pode_cancelar` do serviço, em vez de repetir a regra no HTML.
- Leitura de datas em um lugar só (`app/servicos/datas.py`), usada pelas telas e pela API.

## 10. API REST (JSON)

Implementada na Sprint 4, em `app/api/`. Usa as mesmas regras das telas (`app/servicos/`); só muda a entrada e a saída, que são JSON. O login é por sessão (cookie), o mesmo das telas.

| Método | Rota | Descrição | Acesso |
|---|---|---|---|
| POST | `/api/auth/registro` | Cadastro de cliente (`nome`, `email`, `senha`) | público |
| POST | `/api/auth/login` | Login (`email`, `senha`) | público |
| POST | `/api/auth/logout` | Logout | autenticado |
| GET | `/api/areas` | Lista áreas do salão | público |
| GET | `/api/servicos?area_id=` | Lista serviços ativos (filtro opcional por área) | público |
| GET | `/api/profissionais?servico_id=` | Lista profissionais ativos (filtro opcional por serviço) | público |
| GET | `/api/profissionais/<id>/horarios?data=AAAA-MM-DD&servico_id=` | Horários livres | público |
| POST | `/api/agendamentos` | Cria agendamento (`servico_id`, `profissional_id`, `inicio`) | cliente |
| GET | `/api/agendamentos` | Lista agendamentos (cliente: os seus; profissional: a sua agenda; admin: todos) | autenticado |
| GET | `/api/agendamentos/<id>` | Detalha agendamento, com histórico | dono, profissional ou admin |
| PATCH | `/api/agendamentos/<id>/cancelar` | Cancela agendamento | dono ou admin |
| PATCH | `/api/agendamentos/<id>/status` | Altera status (`{"status": "confirmado"}`) | admin |
| POST | `/api/bloqueios` | Cria bloqueio (`profissional_id`, `inicio`, `fim`, `motivo`) | admin |
| GET | `/api/avisos` | Confirmações automáticas do usuário logado | autenticado |

Erros sempre no formato `{"erro": "mensagem"}` (o cadastro inválido também traz `"detalhes"` com a lista de problemas):

| Código | Quando |
|---|---|
| 400 | dados inválidos ou regra de negócio não cumprida (ex.: horário ocupado) |
| 401 | precisa fazer login |
| 403 | logado, mas sem permissão |
| 404 | não existe |
| 500 | erro inesperado no servidor |

Decisão: o CRUD do catálogo (áreas, serviços, profissionais) **não** foi repetido na API. O painel `/admin` já faz isso e só o administrador usa; a API cobre o que o cliente e a recepção usam no dia a dia.

## 11. Cronograma

| Mês | Sprint | Foco principal | Entregas back-end |
|---|---|---|---|
| 1 | S1 | Introdução / começo do projeto | Entendimento do problema, requisitos iniciais, ambiente de desenvolvimento configurado |
| 1 | S2 | Funcionalidades básicas | Estrutura do projeto, modelos SQLAlchemy sobre SQLite, migrações iniciais, autenticação com Flask-Login, catálogo básico |
| 2 | S3 | Demais funcionalidades | Agenda e disponibilidade, criação/cancelamento de agendamentos, bloqueios, regras de conflito |
| 2 | S4 | Ampliação e integração | Confirmações automáticas, histórico de status, endpoints restantes, integrações necessárias |
| 3 | S5 | Testes | Testes automatizados das regras de negócio, revisão de segurança e refatoração |
| 3 | S6 | Resultados | Documentação final (README e API), versionamento, apresentação do projeto |

## 12. Entregáveis

- Código-fonte versionado em Git, com histórico de commits que mostre a evolução.
- README com instruções de instalação, execução e uso da API.
- Apresentação do projeto na S6.

## 13. Estrutura de pastas sugerida

``` bash
residencia-backend/
├── app/
│   ├── __init__.py          # fábrica da aplicação Flask
│   ├── admin/               # telas de cadastro (áreas, serviços, profissionais)
│   ├── agendamentos/        # telas de agendamento
│   ├── auth/                # login, registro, Flask-Login
│   ├── api/                 # API REST em JSON (formatos.py converte entrada/saída, erros.py padroniza os erros)
│   ├── avisos/              # tela de avisos (confirmações automáticas)
│   ├── extensions.py        # instâncias de SQLAlchemy e Flask-Login
│   ├── models/              # modelos SQLAlchemy (usuarios, agendamentos, ...)
│   ├── servicos/            # regras de negócio: agendamentos.py, agenda.py, avisos.py, usuarios.py e erros.py (RegraViolada)
│   ├── static/              # CSS e fontes (Bodoni Moda e Jost)
│   └── config.py            # configurações (Config) e configuração dos testes (TestConfig)
├── tests/                   # testes automatizados (pytest)
├── requirements.txt         # Flask, Flask-Login, Flask-SQLAlchemy, Flask-WTF, pytest
├── README.md
└── PROJECT_DESCRIPTION.md
```
