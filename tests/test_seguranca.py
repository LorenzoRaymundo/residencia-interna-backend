"""Revisão de segurança da Sprint 5: cada teste prova que uma proteção funciona."""
import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from tests.ajudantes import amanha_as, criar_usuario, entrar


# ---------- Telas protegidas ----------

@pytest.mark.parametrize("rota", ["/admin/", "/admin/servicos", "/admin/profissionais", "/agendamentos/", "/avisos/"])
def test_sem_login_vai_para_a_tela_de_login(navegador, rota):
    resposta = navegador.get(rota)

    assert resposta.status_code == 302
    assert "/login" in resposta.headers["Location"]


@pytest.mark.parametrize("rota", ["/admin/", "/admin/areas", "/admin/servicos/novo", "/admin/profissionais/novo"])
def test_cliente_nao_entra_no_painel_do_admin(navegador, cliente, rota):
    entrar(navegador, cliente)
    assert navegador.get(rota).status_code == 403


def test_cliente_nao_abre_detalhe_de_agendamento_alheio(navegador, cliente, outro_cliente, barbeiro, servico):
    from app.servicos.agendamentos import criar_agendamento

    agendamento = criar_agendamento(outro_cliente, servico.id, barbeiro.id, amanha_as(10))
    entrar(navegador, cliente)

    assert navegador.get(f"/agendamentos/{agendamento.id}").status_code == 403
    assert navegador.post(f"/agendamentos/{agendamento.id}/cancelar").status_code == 403


# ---------- Redirecionamento depois do login ----------

@pytest.mark.parametrize("destino_malicioso", [
    "https://site-falso.com",
    "//site-falso.com",
    "/\\site-falso.com",     # o navegador lê como //site-falso.com
    "javascript:alert(1)",
])
def test_login_nao_manda_para_outro_site(navegador, cliente, destino_malicioso):
    resposta = navegador.post(
        "/login", query_string={"next": destino_malicioso},
        data={"email": cliente.email, "senha": "senha123"},
    )

    assert resposta.status_code == 302
    assert resposta.headers["Location"] == "/"


def test_login_volta_para_a_pagina_que_o_cliente_queria(navegador, cliente):
    resposta = navegador.post(
        "/login", query_string={"next": "/agendamentos/novo"},
        data={"email": cliente.email, "senha": "senha123"},
    )
    assert resposta.headers["Location"] == "/agendamentos/novo"


# ---------- CSRF ----------

class ConfigComCSRF(TestConfig):
    WTF_CSRF_ENABLED = True


@pytest.fixture
def navegador_com_csrf():
    app = create_app(ConfigComCSRF)
    with app.app_context():
        db.create_all()
        criar_usuario("Carla Cliente", "carla@teste.com", "cliente")
        yield app.test_client()
        db.drop_all()


def test_formulario_sem_codigo_csrf_e_recusado(navegador_com_csrf):
    # Simula outro site enviando o formulário de login escondido.
    resposta = navegador_com_csrf.post("/login", data={"email": "carla@teste.com", "senha": "senha123"})

    assert resposta.status_code == 302
    with navegador_com_csrf.session_transaction() as sessao:
        assert "_user_id" not in sessao   # não fez login


def test_formulario_com_codigo_csrf_funciona(navegador_com_csrf):
    import re

    pagina = navegador_com_csrf.get("/login").get_data(as_text=True)
    codigo = re.search(r'name="csrf_token" value="([^"]+)"', pagina).group(1)

    resposta = navegador_com_csrf.post(
        "/login", data={"email": "carla@teste.com", "senha": "senha123", "csrf_token": codigo},
    )

    assert resposta.status_code == 302
    with navegador_com_csrf.session_transaction() as sessao:
        assert "_user_id" in sessao


def test_api_continua_funcionando_sem_codigo_csrf(navegador_com_csrf):
    resposta = navegador_com_csrf.post("/api/auth/login", json={"email": "carla@teste.com", "senha": "senha123"})
    assert resposta.status_code == 200


# ---------- Cookies e senha ----------

def test_cookie_de_login_e_protegido(app):
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"


def test_cadastro_pela_tela_nao_cria_admin(navegador):
    # Mesmo que alguém mande "perfil=admin" escondido no formulário.
    navegador.post("/registro", data={
        "nome": "Esperto", "email": "esperto@teste.com", "senha": "123456", "perfil": "admin",
    })

    from app.servicos.usuarios import buscar_por_email
    assert buscar_por_email("esperto@teste.com").perfil == "cliente"


def test_preco_infinito_e_recusado(navegador, admin, servico):
    entrar(navegador, admin)

    resposta = navegador.post(f"/admin/servicos/{servico.id}/editar", data={
        "nome": "Corte", "area_id": servico.area_id, "duracao_minutos": 30, "preco": "Infinity", "ativo": "1",
    })

    assert resposta.status_code == 400
    assert "Preço inválido." in resposta.get_data(as_text=True)
