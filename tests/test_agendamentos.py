"""Regras de agendamento (app/servicos/agendamentos.py), testadas sem passar pelas telas."""
from datetime import datetime, timedelta

import pytest

from app.extensions import db
from app.models import Aviso
from app.servicos.agendamentos import cancelar, criar_agendamento, mudar_status, pode_cancelar, pode_ver
from app.servicos.erros import RegraViolada
from tests.ajudantes import amanha_as, criar_usuario


def agendar(cliente, barbeiro, servico, inicio):
    return criar_agendamento(cliente, servico.id, barbeiro.id, inicio)


# ---------- Criar ----------

def test_cria_agendamento_pendente_com_fim_calculado(cliente, barbeiro, servico):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))

    assert agendamento.status == "pendente"
    assert agendamento.fim == amanha_as(10, 30)  # corte dura 30 minutos


def test_nao_deixa_marcar_horario_que_ja_esta_ocupado(cliente, outro_cliente, barbeiro, servico):
    agendar(cliente, barbeiro, servico, amanha_as(10))

    with pytest.raises(RegraViolada, match="ocupado"):
        agendar(outro_cliente, barbeiro, servico, amanha_as(10, 15))


def test_horarios_encostados_sao_permitidos(cliente, outro_cliente, barbeiro, servico):
    agendar(cliente, barbeiro, servico, amanha_as(10))           # 10:00 às 10:30
    segundo = agendar(outro_cliente, barbeiro, servico, amanha_as(10, 30))  # começa quando o outro termina

    assert segundo.id is not None


def test_horario_cancelado_fica_livre_de_novo(cliente, outro_cliente, barbeiro, servico):
    primeiro = agendar(cliente, barbeiro, servico, amanha_as(10))
    cancelar(primeiro, cliente)

    segundo = agendar(outro_cliente, barbeiro, servico, amanha_as(10))
    assert segundo.status == "pendente"


def test_nao_deixa_marcar_no_passado(cliente, barbeiro, servico):
    ontem = datetime.now() - timedelta(days=1)

    with pytest.raises(RegraViolada, match="futuro"):
        agendar(cliente, barbeiro, servico, ontem)


def test_nao_deixa_marcar_fora_da_jornada(cliente, barbeiro, servico):
    # A jornada vai até 18:00; um corte às 17:45 terminaria 18:15.
    with pytest.raises(RegraViolada, match="não atende"):
        agendar(cliente, barbeiro, servico, amanha_as(17, 45))


def test_nao_deixa_marcar_servico_que_o_profissional_nao_faz(cliente, barbeiro, servico):
    from app.models import Servico

    barba = Servico(area=servico.area, nome="Barba", duracao_minutos=20, preco=30)  # type: ignore
    db.session.add(barba)
    db.session.commit()

    with pytest.raises(RegraViolada, match="não faz"):
        criar_agendamento(cliente, barba.id, barbeiro.id, amanha_as(10))


def test_nao_deixa_marcar_com_servico_ou_profissional_inativo(cliente, barbeiro, servico):
    servico.ativo = False
    db.session.commit()
    with pytest.raises(RegraViolada, match="Serviço indisponível"):
        agendar(cliente, barbeiro, servico, amanha_as(10))

    servico.ativo = True
    barbeiro.ativo = False
    db.session.commit()
    with pytest.raises(RegraViolada, match="Profissional indisponível"):
        agendar(cliente, barbeiro, servico, amanha_as(10))


def test_so_cliente_pode_agendar(admin, barbeiro, servico):
    with pytest.raises(RegraViolada, match="Só clientes"):
        agendar(admin, barbeiro, servico, amanha_as(10))


# ---------- Histórico e avisos (confirmações automáticas) ----------

def test_criar_grava_historico_e_avisa_cliente_e_barbeiro(cliente, barbeiro, servico):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))

    assert len(agendamento.historico) == 1
    assert agendamento.historico[0].status_anterior is None
    assert agendamento.historico[0].status_novo == "pendente"

    avisos = db.session.execute(db.select(Aviso)).scalars().all()
    quem_recebeu = {aviso.usuario_id for aviso in avisos}
    assert quem_recebeu == {cliente.id, barbeiro.usuario_id}


def test_cada_mudanca_de_status_vira_uma_linha_no_historico(cliente, admin, barbeiro, servico):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))
    mudar_status(agendamento, "confirmado", alterado_por=admin)
    mudar_status(agendamento, "concluido", alterado_por=admin)

    caminho = [(h.status_anterior, h.status_novo) for h in agendamento.historico]
    assert caminho == [(None, "pendente"), ("pendente", "confirmado"), ("confirmado", "concluido")]
    assert agendamento.historico[-1].alterado_por == admin


# ---------- Mudar status ----------

@pytest.mark.parametrize("de, para", [
    ("pendente", "concluido"),     # precisa confirmar antes
    ("cancelado", "confirmado"),   # cancelado é final
    ("concluido", "cancelado"),    # concluído é final
    ("pendente", "inventado"),     # status que não existe
])
def test_transicoes_de_status_proibidas(cliente, admin, barbeiro, servico, de, para):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))
    agendamento.status = de
    db.session.commit()

    with pytest.raises(RegraViolada):
        mudar_status(agendamento, para, alterado_por=admin)


# ---------- Cancelar ----------

def test_cliente_nao_cancela_em_cima_da_hora(cliente, barbeiro, servico):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))
    # Puxa o horário para daqui a 1 hora (menos que as 2 horas mínimas).
    agendamento.inicio = datetime.now() + timedelta(hours=1)
    db.session.commit()

    with pytest.raises(RegraViolada, match="2 horas"):
        cancelar(agendamento, cliente)


def test_admin_cancela_a_qualquer_momento(cliente, admin, barbeiro, servico):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))
    agendamento.inicio = datetime.now() + timedelta(minutes=10)
    db.session.commit()

    cancelar(agendamento, admin)
    assert agendamento.status == "cancelado"


# ---------- Quem vê e quem mexe ----------

def test_permissoes_de_ver_e_cancelar(cliente, outro_cliente, admin, barbeiro, servico):
    agendamento = agendar(cliente, barbeiro, servico, amanha_as(10))
    outro_barbeiro_usuario = criar_usuario("Outro Barbeiro", "ob@teste.com", "profissional")
    from app.models import Profissional
    outro_barbeiro = Profissional(usuario=outro_barbeiro_usuario)  # type: ignore
    db.session.add(outro_barbeiro)
    db.session.commit()

    assert pode_ver(cliente, agendamento)
    assert pode_ver(barbeiro.usuario, agendamento)
    assert pode_ver(admin, agendamento)
    assert not pode_ver(outro_cliente, agendamento)
    assert not pode_ver(outro_barbeiro_usuario, agendamento)

    assert pode_cancelar(cliente, agendamento)
    assert pode_cancelar(admin, agendamento)
    assert not pode_cancelar(outro_cliente, agendamento)
    assert not pode_cancelar(barbeiro.usuario, agendamento)
