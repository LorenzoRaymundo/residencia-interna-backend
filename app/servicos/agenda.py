"""Regras da agenda: jornada de trabalho, bloqueios e cálculo de horários livres."""
from datetime import datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import Agendamento, Bloqueio, Disponibilidade
from app.models.agendamento import STATUS_ATIVOS


class ErroAgenda(Exception):
    """Regra da agenda violada. A mensagem vai direto para o usuário."""


def _sobrepoe(inicio_a, fim_a, inicio_b, fim_b):
    # Mesma regra do conflito de agendamentos: encostar não conta.
    return inicio_a < fim_b and fim_a > inicio_b


# ---------- Jornada ----------

def adicionar_jornada(profissional, dia_semana, hora_inicio, hora_fim):
    if dia_semana not in range(7):
        raise ErroAgenda("Dia da semana inválido.")
    if hora_inicio >= hora_fim:
        raise ErroAgenda("O horário de início precisa ser antes do fim.")
    for faixa in profissional.disponibilidades:
        if faixa.dia_semana == dia_semana and _sobrepoe(
            faixa.hora_inicio, faixa.hora_fim, hora_inicio, hora_fim
        ):
            raise ErroAgenda(
                f"Esse horário bate com a faixa {faixa.hora_inicio:%H:%M}-{faixa.hora_fim:%H:%M} "
                f"já cadastrada ({faixa.dia_nome})."
            )
    faixa = Disponibilidade(dia_semana=dia_semana, hora_inicio=hora_inicio, hora_fim=hora_fim)  # type: ignore
    profissional.disponibilidades.append(faixa)
    db.session.commit()
    return faixa


def dentro_da_jornada(profissional, inicio, fim):
    """O atendimento inteiro cabe em uma faixa da jornada daquele dia?"""
    if inicio.date() != fim.date():
        return False
    return any(
        faixa.dia_semana == inicio.weekday()
        and faixa.hora_inicio <= inicio.time()
        and fim.time() <= faixa.hora_fim
        for faixa in profissional.disponibilidades
    )


# ---------- Bloqueios ----------

def tem_bloqueio(profissional_id, inicio, fim):
    consulta = db.select(Bloqueio).where(
        Bloqueio.profissional_id == profissional_id,
        Bloqueio.inicio < fim,
        Bloqueio.fim > inicio,
    )
    return db.session.execute(consulta).first() is not None


def criar_bloqueio(profissional, inicio, fim, motivo):
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErroAgenda("Informe o motivo do bloqueio.")
    if inicio >= fim:
        raise ErroAgenda("O início do bloqueio precisa ser antes do fim.")
    # Não deixa bloquear por cima de cliente já marcado: o admin decide antes
    # se cancela ou remarca, para ninguém aparecer no salão e dar com a porta fechada.
    ocupado = db.session.execute(
        db.select(Agendamento).where(
            Agendamento.profissional_id == profissional.id,
            Agendamento.status.in_(STATUS_ATIVOS),
            Agendamento.inicio < fim,
            Agendamento.fim > inicio,
        )
    ).first()
    if ocupado:
        raise ErroAgenda(
            "Há agendamentos ativos nesse período. Cancele-os antes de bloquear."
        )
    bloqueio = Bloqueio(inicio=inicio, fim=fim, motivo=motivo)  # type: ignore
    profissional.bloqueios.append(bloqueio)
    db.session.commit()
    return bloqueio


# ---------- Horários livres ----------

def horarios_livres(profissional, servico, data):
    """Lista os horários de início possíveis para o serviço naquele dia.

    Um horário é livre quando: está dentro da jornada, o serviço inteiro cabe
    antes do fim da faixa, não bate em bloqueio nem em outro agendamento
    e está no futuro.
    """
    # Import aqui dentro para evitar import circular (agendamentos importa agenda).
    from app.servicos.agendamentos import tem_conflito

    passo = timedelta(minutes=current_app.config["INTERVALO_HORARIOS_MINUTOS"])
    duracao = timedelta(minutes=servico.duracao_minutos)
    agora = datetime.now()

    livres = []
    for faixa in profissional.disponibilidades:
        if faixa.dia_semana != data.weekday():
            continue
        inicio = datetime.combine(data, faixa.hora_inicio)
        limite = datetime.combine(data, faixa.hora_fim)
        while inicio + duracao <= limite:
            fim = inicio + duracao
            if (
                inicio > agora
                and not tem_bloqueio(profissional.id, inicio, fim)
                and not tem_conflito(profissional.id, inicio, fim)
            ):
                livres.append(inicio)
            inicio += passo
    return sorted(livres)
