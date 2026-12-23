"""Jornada de trabalho, bloqueios e horários livres (app/servicos/agenda.py)."""
from datetime import date, datetime, time, timedelta

import pytest

from app.servicos.agenda import adicionar_jornada, criar_bloqueio, dentro_da_jornada, horarios_livres
from app.servicos.agendamentos import criar_agendamento
from app.servicos.erros import RegraViolada
from tests.ajudantes import amanha_as


# ---------- Jornada ----------

def test_faixas_do_mesmo_dia_nao_podem_se_sobrepor(barbeiro):
    # O barbeiro já trabalha das 09:00 às 18:00 todos os dias.
    with pytest.raises(RegraViolada, match="bate com a faixa"):
        adicionar_jornada(barbeiro, 0, time(17), time(19))


def test_faixa_encostada_e_permitida(barbeiro):
    faixa = adicionar_jornada(barbeiro, 0, time(18), time(20))
    assert faixa.id is not None


def test_faixa_com_inicio_depois_do_fim_e_recusada(barbeiro):
    with pytest.raises(RegraViolada, match="antes do fim"):
        adicionar_jornada(barbeiro, 0, time(20), time(19))


def test_dia_da_semana_invalido_e_recusado(barbeiro):
    with pytest.raises(RegraViolada, match="Dia da semana"):
        adicionar_jornada(barbeiro, 7, time(8), time(9))


def test_dentro_da_jornada(barbeiro):
    assert dentro_da_jornada(barbeiro, amanha_as(9), amanha_as(9, 30))
    assert dentro_da_jornada(barbeiro, amanha_as(17, 30), amanha_as(18))
    assert not dentro_da_jornada(barbeiro, amanha_as(8, 30), amanha_as(9))
    assert not dentro_da_jornada(barbeiro, amanha_as(17, 45), amanha_as(18, 15))


# ---------- Bloqueios ----------

def test_bloqueio_precisa_de_motivo_e_periodo_valido(barbeiro):
    with pytest.raises(RegraViolada, match="motivo"):
        criar_bloqueio(barbeiro, amanha_as(10), amanha_as(11), "   ")
    with pytest.raises(RegraViolada, match="antes do fim"):
        criar_bloqueio(barbeiro, amanha_as(11), amanha_as(10), "Folga")


def test_nao_bloqueia_por_cima_de_cliente_marcado(cliente, barbeiro, servico):
    criar_agendamento(cliente, servico.id, barbeiro.id, amanha_as(10))

    with pytest.raises(RegraViolada, match="agendamentos ativos"):
        criar_bloqueio(barbeiro, amanha_as(9), amanha_as(12), "Médico")


def test_nao_deixa_agendar_durante_bloqueio(cliente, barbeiro, servico):
    criar_bloqueio(barbeiro, amanha_as(14), amanha_as(16), "Médico")

    with pytest.raises(RegraViolada, match="não estará disponível"):
        criar_agendamento(cliente, servico.id, barbeiro.id, amanha_as(15))


# ---------- Horários livres ----------

def amanha():
    return date.today() + timedelta(days=1)


def test_horarios_livres_de_um_dia_vazio(barbeiro, servico):
    livres = horarios_livres(barbeiro, servico, amanha())

    # 09:00 até 17:30 (o último corte termina 18:00), de 30 em 30 minutos = 18 horários.
    assert len(livres) == 18
    assert livres[0] == amanha_as(9)
    assert livres[-1] == amanha_as(17, 30)


def test_horarios_livres_pulam_agendamentos_e_bloqueios(cliente, barbeiro, servico):
    criar_agendamento(cliente, servico.id, barbeiro.id, amanha_as(10))
    criar_bloqueio(barbeiro, amanha_as(14), amanha_as(15), "Reunião")

    livres = horarios_livres(barbeiro, servico, amanha())

    assert amanha_as(10) not in livres
    assert amanha_as(14) not in livres
    assert amanha_as(14, 30) not in livres
    assert amanha_as(9, 30) in livres     # termina 10:00, encostado no agendamento
    assert amanha_as(15) in livres        # o bloqueio acabou


def test_bloqueio_de_varios_dias_tira_o_dia_inteiro(barbeiro, servico):
    # Férias: de ontem até depois de amanhã.
    ontem = datetime.combine(date.today() - timedelta(days=1), time(0))
    criar_bloqueio(barbeiro, ontem, ontem + timedelta(days=3), "Férias")

    assert horarios_livres(barbeiro, servico, amanha()) == []


def test_servico_longo_nao_aparece_se_nao_cabe_no_fim_do_dia(barbeiro, servico):
    servico.duracao_minutos = 90
    livres = horarios_livres(barbeiro, servico, amanha())

    assert livres[-1] == amanha_as(16, 30)  # 16:30 + 1h30 = 18:00


def test_horarios_que_ja_passaram_nao_aparecem(barbeiro, servico):
    ontem = date.today() - timedelta(days=1)
    assert horarios_livres(barbeiro, servico, ontem) == []
