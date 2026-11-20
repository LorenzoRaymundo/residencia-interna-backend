"""Regras dos agendamentos: quem vê o quê, criar, mudar status e cancelar."""
from datetime import datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import Agendamento, HistoricoAgendamento, Profissional, Servico
from app.servicos.agenda import dentro_da_jornada, tem_agendamento_no_periodo, tem_bloqueio_no_periodo
from app.servicos.avisos import avisar_mudanca_de_status
from app.servicos.erros import RegraViolada

# Para onde cada status pode ir. O que não está aqui é proibido.
PROXIMOS_STATUS_PERMITIDOS = {
    "pendente": {"confirmado", "cancelado"},
    "confirmado": {"concluido", "cancelado"},
    "cancelado": set(),
    "concluido": set(),
}


# ---------- Quem vê e quem mexe ----------

def agendamentos_visiveis_para(usuario):
    """Admin vê todos, profissional vê a própria agenda e cliente vê os seus."""
    consulta = db.select(Agendamento).order_by(Agendamento.inicio.desc())

    if usuario.is_profissional:
        consulta = consulta.where(Agendamento.profissional_id == usuario.profissional.id)
    elif usuario.is_cliente:
        consulta = consulta.where(Agendamento.cliente_id == usuario.id)

    return db.session.execute(consulta).scalars().all()


def pode_ver(usuario, agendamento):
    if usuario.is_admin:
        return True
    if usuario.is_profissional:
        return agendamento.profissional_id == usuario.profissional.id
    return agendamento.cliente_id == usuario.id


def pode_cancelar(usuario, agendamento):
    return usuario.is_admin or agendamento.cliente_id == usuario.id


# ---------- Criar ----------

def criar_agendamento(cliente, servico_id, profissional_id, inicio):
    if not cliente.is_cliente:
        raise RegraViolada("Só clientes podem agendar.")

    servico = _buscar_servico_ativo(servico_id)
    profissional = _buscar_profissional_ativo(profissional_id)
    if servico not in profissional.servicos: # type: ignore
        raise RegraViolada(f"{profissional.nome} não faz {servico.nome}.")

    fim = inicio + timedelta(minutes=servico.duracao_minutos)
    _garantir_que_o_horario_esta_livre(profissional, inicio, fim)

    agendamento = Agendamento(
        cliente=cliente, profissional=profissional, servico=servico,  # type: ignore
        inicio=inicio, fim=fim, status="pendente",  # type: ignore
    )
    db.session.add(agendamento)
    _registrar_no_historico(agendamento, status_anterior=None, alterado_por=cliente)
    avisar_mudanca_de_status(agendamento)
    db.session.commit()
    return agendamento


def _buscar_servico_ativo(servico_id):
    servico = db.session.get(Servico, servico_id) if servico_id else None
    if servico is None or not servico.ativo:
        raise RegraViolada("Serviço indisponível.")
    return servico


def _buscar_profissional_ativo(profissional_id):
    profissional = db.session.get(Profissional, profissional_id) if profissional_id else None
    if profissional is None or not profissional.ativo:
        raise RegraViolada("Profissional indisponível.")
    return profissional


def _garantir_que_o_horario_esta_livre(profissional, inicio, fim):
    if inicio <= datetime.now():
        raise RegraViolada("Escolha um horário no futuro.")
    if not dentro_da_jornada(profissional, inicio, fim):
        raise RegraViolada(f"{profissional.nome} não atende nesse horário.")
    if tem_bloqueio_no_periodo(profissional.id, inicio, fim):
        raise RegraViolada(f"{profissional.nome} não estará disponível nesse horário.")
    if tem_agendamento_no_periodo(profissional.id, inicio, fim):
        raise RegraViolada("Esse horário já está ocupado. Escolha outro.")


# ---------- Mudar status e cancelar ----------

def mudar_status(agendamento, novo_status, alterado_por):
    status_anterior = agendamento.status
    if novo_status not in PROXIMOS_STATUS_PERMITIDOS[status_anterior]:
        raise RegraViolada(f"Não dá para mudar de '{status_anterior}' para '{novo_status}'.")

    agendamento.status = novo_status
    _registrar_no_historico(agendamento, status_anterior, alterado_por)
    avisar_mudanca_de_status(agendamento)
    db.session.commit()


def cancelar(agendamento, usuario):
    # O admin cancela a qualquer momento; o cliente só até X horas antes.
    if not usuario.is_admin:
        _garantir_antecedencia_para_cancelar(agendamento)
    mudar_status(agendamento, "cancelado", alterado_por=usuario)


def _garantir_antecedencia_para_cancelar(agendamento):
    horas_minimas = current_app.config["CANCELAMENTO_HORAS_MINIMAS"]
    tempo_ate_o_horario = agendamento.inicio - datetime.now()
    if tempo_ate_o_horario < timedelta(hours=horas_minimas):
        raise RegraViolada(f"Cancelamento só é permitido até {horas_minimas} horas antes do horário.")


def _registrar_no_historico(agendamento, status_anterior, alterado_por):
    registro = HistoricoAgendamento(
        status_anterior=status_anterior,  # type: ignore
        status_novo=agendamento.status,  # type: ignore
        alterado_por=alterado_por,  # type: ignore
    )
    agendamento.historico.append(registro)
