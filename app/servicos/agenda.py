"""Regras da agenda: jornada de trabalho, bloqueios e cálculo de horários livres."""
from datetime import datetime, time, timedelta

from flask import current_app

from app.extensions import db
from app.models import Agendamento, Bloqueio, Disponibilidade
from app.models.agendamento import STATUS_QUE_OCUPAM_HORARIO
from app.servicos.erros import RegraViolada


def _periodos_se_sobrepoem(inicio_a, fim_a, inicio_b, fim_b):
    # Um começa antes do outro terminar e termina depois do outro começar.
    # Encostar (um termina 10:30, o outro começa 10:30) não conta como sobreposição.
    return inicio_a < fim_b and fim_a > inicio_b


# ---------- O que já ocupa o horário ----------

def tem_agendamento_no_periodo(profissional_id, inicio, fim):
    consulta = db.select(Agendamento).where(
        Agendamento.profissional_id == profissional_id,
        Agendamento.status.in_(STATUS_QUE_OCUPAM_HORARIO),
        Agendamento.inicio < fim,
        Agendamento.fim > inicio,
    )
    return db.session.execute(consulta).first() is not None


def tem_bloqueio_no_periodo(profissional_id, inicio, fim):
    consulta = db.select(Bloqueio).where(
        Bloqueio.profissional_id == profissional_id,
        Bloqueio.inicio < fim,
        Bloqueio.fim > inicio,
    )
    return db.session.execute(consulta).first() is not None


# ---------- Jornada de trabalho ----------

def adicionar_jornada(profissional, dia_semana, hora_inicio, hora_fim):
    if dia_semana not in range(7):
        raise RegraViolada("Dia da semana inválido.")
    if hora_inicio >= hora_fim:
        raise RegraViolada("O horário de início precisa ser antes do fim.")

    for faixa in profissional.disponibilidades:
        mesmo_dia = faixa.dia_semana == dia_semana
        if mesmo_dia and _periodos_se_sobrepoem(faixa.hora_inicio, faixa.hora_fim, hora_inicio, hora_fim):
            raise RegraViolada(
                f"Esse horário bate com a faixa {faixa.hora_inicio:%H:%M}-{faixa.hora_fim:%H:%M} "
                f"já cadastrada ({faixa.dia_nome})."
            )

    faixa = Disponibilidade(dia_semana=dia_semana, hora_inicio=hora_inicio, hora_fim=hora_fim)  # type: ignore
    profissional.disponibilidades.append(faixa)
    db.session.commit()
    return faixa


def dentro_da_jornada(profissional, inicio, fim):
    """O atendimento inteiro cabe em uma das faixas de trabalho daquele dia?"""
    if inicio.date() != fim.date():
        return False

    for faixa in profissional.disponibilidades:
        mesmo_dia = faixa.dia_semana == inicio.weekday()
        cabe_na_faixa = faixa.hora_inicio <= inicio.time() and fim.time() <= faixa.hora_fim
        if mesmo_dia and cabe_na_faixa:
            return True
    return False


# ---------- Bloqueios ----------

def criar_bloqueio(profissional, inicio, fim, motivo):
    motivo = (motivo or "").strip()
    if not motivo:
        raise RegraViolada("Informe o motivo do bloqueio.")
    if inicio >= fim:
        raise RegraViolada("O início do bloqueio precisa ser antes do fim.")

    # Não deixa bloquear por cima de cliente já marcado: o admin decide antes
    # se cancela ou remarca, para ninguém chegar no salão e não ser atendido.
    if tem_agendamento_no_periodo(profissional.id, inicio, fim):
        raise RegraViolada("Há agendamentos ativos nesse período. Cancele-os antes de bloquear.")

    bloqueio = Bloqueio(inicio=inicio, fim=fim, motivo=motivo)  # type: ignore
    profissional.bloqueios.append(bloqueio)
    db.session.commit()
    return bloqueio


# ---------- Horários livres ----------

def horarios_livres(profissional, servico, data):
    """Lista os horários em que o cliente pode começar o serviço naquele dia.

    Um horário é livre quando o serviço inteiro cabe na jornada, não bate em
    bloqueio nem em outro agendamento e ainda não passou.
    """
    intervalo = timedelta(minutes=current_app.config["INTERVALO_HORARIOS_MINUTOS"])
    duracao = timedelta(minutes=servico.duracao_minutos)
    agora = datetime.now()

    # Busca no banco, uma vez só, tudo o que já ocupa esse dia. Antes eram duas
    # consultas para cada horário testado (umas 40 consultas por dia de agenda).
    periodos_ocupados = _periodos_ocupados_no_dia(profissional.id, data)

    livres = []
    for faixa in profissional.disponibilidades:
        if faixa.dia_semana != data.weekday():
            continue

        inicio = datetime.combine(data, faixa.hora_inicio)
        fim_da_faixa = datetime.combine(data, faixa.hora_fim)

        while inicio + duracao <= fim_da_faixa:
            fim = inicio + duracao
            ja_passou = inicio <= agora
            ocupado = any(
                _periodos_se_sobrepoem(inicio, fim, ocupado_de, ocupado_ate)
                for ocupado_de, ocupado_ate in periodos_ocupados
            )

            if not ja_passou and not ocupado:
                livres.append(inicio)
            inicio += intervalo

    return sorted(livres)


def _periodos_ocupados_no_dia(profissional_id, data):
    """Lista de (início, fim) dos agendamentos ativos e bloqueios que tocam esse dia."""
    comeco_do_dia = datetime.combine(data, time.min)
    comeco_do_dia_seguinte = comeco_do_dia + timedelta(days=1)

    agendamentos = db.session.execute(
        db.select(Agendamento).where(
            Agendamento.profissional_id == profissional_id,
            Agendamento.status.in_(STATUS_QUE_OCUPAM_HORARIO),
            Agendamento.inicio < comeco_do_dia_seguinte,
            Agendamento.fim > comeco_do_dia,
        )
    ).scalars()

    # Um bloqueio pode durar vários dias (ex.: férias), por isso a mesma comparação.
    bloqueios = db.session.execute(
        db.select(Bloqueio).where(
            Bloqueio.profissional_id == profissional_id,
            Bloqueio.inicio < comeco_do_dia_seguinte,
            Bloqueio.fim > comeco_do_dia,
        )
    ).scalars()

    periodos = [(a.inicio, a.fim) for a in agendamentos]
    periodos += [(b.inicio, b.fim) for b in bloqueios]
    return periodos
