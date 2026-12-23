"""API JSON (app/api/): códigos HTTP, formato dos erros e validação da entrada."""
from tests.ajudantes import amanha_as, entrar


def pedir_agendamento(navegador, barbeiro, servico, inicio):
    return navegador.post("/api/agendamentos", json={
        "servico_id": servico.id,
        "profissional_id": barbeiro.id,
        "inicio": inicio,
    })


# ---------- Caminho feliz ----------

def test_cliente_agenda_pela_api(navegador, cliente, barbeiro, servico):
    entrar(navegador, cliente)

    resposta = pedir_agendamento(navegador, barbeiro, servico, amanha_as(10).isoformat())

    assert resposta.status_code == 201
    corpo = resposta.get_json()
    assert corpo["status"] == "pendente"
    assert corpo["historico"][0]["status_novo"] == "pendente"


def test_catalogo_e_horarios_sao_publicos(navegador, barbeiro, servico):
    assert navegador.get("/api/servicos").status_code == 200
    assert navegador.get("/api/profissionais").status_code == 200

    data = amanha_as(9).date().isoformat()
    resposta = navegador.get(f"/api/profissionais/{barbeiro.id}/horarios?data={data}&servico_id={servico.id}")
    assert resposta.status_code == 200
    assert resposta.get_json()["horarios"][0] == "09:00"


def test_preco_sai_como_texto_para_nao_perder_centavos(navegador, servico):
    servico_json = navegador.get("/api/servicos").get_json()[0]
    assert servico_json["preco"] == "45.00"


# ---------- Erros sempre no mesmo formato ----------

def test_sem_login_responde_401_em_json(navegador):
    resposta = navegador.get("/api/agendamentos")

    assert resposta.status_code == 401
    assert resposta.get_json() == {"erro": "Faça login para continuar."}


def test_cliente_em_rota_de_admin_responde_403(navegador, cliente, barbeiro):
    entrar(navegador, cliente)

    resposta = navegador.post("/api/bloqueios", json={
        "profissional_id": barbeiro.id, "inicio": "2030-01-01T10:00", "fim": "2030-01-01T11:00", "motivo": "x",
    })
    assert resposta.status_code == 403
    assert "erro" in resposta.get_json()


def test_agendamento_que_nao_existe_responde_404(navegador, cliente):
    entrar(navegador, cliente)

    resposta = navegador.get("/api/agendamentos/999")
    assert resposta.status_code == 404
    assert resposta.get_json() == {"erro": "Não encontrado."}


def test_regra_violada_responde_400_com_a_mensagem(navegador, cliente, barbeiro, servico):
    entrar(navegador, cliente)
    pedir_agendamento(navegador, barbeiro, servico, amanha_as(10).isoformat())

    resposta = pedir_agendamento(navegador, barbeiro, servico, amanha_as(10).isoformat())

    assert resposta.status_code == 400
    assert resposta.get_json() == {"erro": "Esse horário já está ocupado. Escolha outro."}


# ---------- Entrada malformada não derruba o servidor ----------

def test_corpo_que_nao_e_json_responde_400(navegador, cliente):
    entrar(navegador, cliente)

    resposta = navegador.post("/api/agendamentos", data="isso não é json", content_type="text/plain")
    assert resposta.status_code == 400


def test_id_em_texto_responde_400(navegador, cliente, barbeiro, servico):
    entrar(navegador, cliente)

    resposta = navegador.post("/api/agendamentos", json={
        "servico_id": "1", "profissional_id": barbeiro.id, "inicio": amanha_as(10).isoformat(),
    })
    assert resposta.status_code == 400
    assert "servico_id" in resposta.get_json()["erro"]


def test_data_com_fuso_horario_responde_400_e_nao_500(navegador, cliente, barbeiro, servico):
    # Antes da Sprint 5 isso dava erro 500: o Python não compara horário com fuso e sem fuso.
    entrar(navegador, cliente)

    resposta = pedir_agendamento(navegador, barbeiro, servico, amanha_as(10).isoformat() + "-03:00")

    assert resposta.status_code == 400
    assert "fuso" in resposta.get_json()["erro"]


def test_cadastro_invalido_traz_os_detalhes(navegador):
    resposta = navegador.post("/api/auth/registro", json={"nome": "", "email": "x", "senha": "1"})

    assert resposta.status_code == 400
    assert len(resposta.get_json()["detalhes"]) == 3


# ---------- Permissões ----------

def test_cliente_nao_ve_agendamento_de_outro(navegador, app, cliente, outro_cliente, barbeiro, servico):
    entrar(navegador, cliente)
    agendamento_id = pedir_agendamento(navegador, barbeiro, servico, amanha_as(10).isoformat()).get_json()["id"]
    navegador.post("/api/auth/logout")

    entrar(navegador, outro_cliente)
    assert navegador.get(f"/api/agendamentos/{agendamento_id}").status_code == 403
    assert navegador.patch(f"/api/agendamentos/{agendamento_id}/cancelar").status_code == 403
    assert navegador.get("/api/agendamentos").get_json() == []


def test_cliente_nao_confirma_o_proprio_agendamento(navegador, cliente, barbeiro, servico):
    entrar(navegador, cliente)
    agendamento_id = pedir_agendamento(navegador, barbeiro, servico, amanha_as(10).isoformat()).get_json()["id"]

    resposta = navegador.patch(f"/api/agendamentos/{agendamento_id}/status", json={"status": "confirmado"})
    assert resposta.status_code == 403


def test_resposta_nunca_mostra_a_senha(navegador):
    resposta = navegador.post("/api/auth/registro", json={
        "nome": "Maria", "email": "maria@teste.com", "senha": "segredo123",
    })

    texto = resposta.get_data(as_text=True)
    assert "segredo123" not in texto
    assert "senha" not in resposta.get_json()
