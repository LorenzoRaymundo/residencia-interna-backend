from datetime import datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import Agendamento, Profissional, Servico
from app.models.agendamento import STATUS_ATIVOS
from app.servicos.agenda import dentro_da_jornada, tem_bloqueio

# Para onde cada status pode ir. O que não está aqui é proibido.
TRANSICOES = {
    "pendente": {"confirmado", "cancelado"},
    "confirmado": {"concluido", "cancelado"},
    "cancelado": set(),
    "concluido": set(),
}


class ErroAgendamento(Exception):
    """Regra de negócio violada. A mensagem vai direto para o usuário."""


def tem_conflito(profissional_id, inicio, fim, ignorar_id=None):
    # Dois intervalos se sobrepõem quando um começa antes do outro terminar
    # e termina depois do outro começar. Encostar (fim == inicio) não conflita.
    consulta = db.select(Agendamento).where(
        Agendamento.profissional_id == profissional_id,
        Agendamento.status.in_(STATUS_ATIVOS),
        Agendamento.inicio < fim,
        Agendamento.fim > inicio,
    )
    if ignorar_id:
        consulta = consulta.where(Agendamento.id != ignorar_id)
    return db.session.execute(consulta).first() is not None


def criar_agendamento(cliente, servico_id, profissional_id, inicio):
    servico = db.session.get(Servico, servico_id)
    if servico is None or not servico.ativo:
        raise ErroAgendamento("Serviço indisponível.")

    profissional = db.session.get(Profissional, profissional_id)
    if profissional is None or not profissional.ativo:
        raise ErroAgendamento("Profissional indisponível.")
    if servico not in profissional.servicos:
        raise ErroAgendamento(f"{profissional.nome} não faz {servico.nome}.")

    if inicio <= datetime.now():
        raise ErroAgendamento("Escolha um horário no futuro.")

    fim = inicio + timedelta(minutes=servico.duracao_minutos)
    if not dentro_da_jornada(profissional, inicio, fim):
        raise ErroAgendamento(f"{profissional.nome} não atende nesse horário.")
    if tem_bloqueio(profissional.id, inicio, fim):
        raise ErroAgendamento(f"{profissional.nome} não estará disponível nesse horário.")
    if tem_conflito(profissional.id, inicio, fim):
        raise ErroAgendamento("Esse horário já está ocupado. Escolha outro.")

    agendamento = Agendamento(
        cliente=cliente, profissional=profissional, servico=servico,  # type: ignore
        inicio=inicio, fim=fim, status="pendente",  # type: ignore
    )
    db.session.add(agendamento)
    db.session.commit()
    return agendamento


def mudar_status(agendamento, novo_status):
    if novo_status not in TRANSICOES[agendamento.status]:
        raise ErroAgendamento(
            f"Não dá para mudar de '{agendamento.status}' para '{novo_status}'."
        )
    agendamento.status = novo_status
    db.session.commit()


def cancelar(agendamento, usuario):
    # O admin cancela a qualquer momento; o cliente só até X horas antes.
    if not usuario.is_admin:
        horas = current_app.config["CANCELAMENTO_HORAS_MINIMAS"]
        if agendamento.inicio - datetime.now() < timedelta(hours=horas):
            raise ErroAgendamento(
                f"Cancelamento só é permitido até {horas} horas antes do horário."
            )
    mudar_status(agendamento, "cancelado")
