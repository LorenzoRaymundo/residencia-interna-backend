from flask import abort, jsonify
from flask_login import current_user, login_required

from app.api import bp
from app.api.formatos import agendamento_json, campo_data_hora, campo_inteiro, campo_texto, corpo_json
from app.auth.decorators import admin_required
from app.extensions import db
from app.models import Agendamento
from app.servicos.agendamentos import (
    agendamentos_visiveis_para,
    cancelar,
    criar_agendamento,
    mudar_status,
    pode_cancelar,
    pode_ver,
)


@bp.post("/agendamentos")
@login_required
def novo_agendamento():
    """Corpo: {"servico_id": 1, "profissional_id": 1, "inicio": "2026-11-23T10:00"}"""
    dados = corpo_json()
    agendamento = criar_agendamento(
        cliente=current_user,
        servico_id=campo_inteiro(dados, "servico_id"),
        profissional_id=campo_inteiro(dados, "profissional_id"),
        inicio=campo_data_hora(dados, "inicio"),
    )
    return jsonify(agendamento_json(agendamento, com_historico=True)), 201


@bp.get("/agendamentos")
@login_required
def listar_agendamentos():
    agendamentos = agendamentos_visiveis_para(current_user)
    return jsonify([agendamento_json(agendamento) for agendamento in agendamentos])


@bp.get("/agendamentos/<int:agendamento_id>")
@login_required
def detalhar_agendamento(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    if not pode_ver(current_user, agendamento):
        abort(403)
    return jsonify(agendamento_json(agendamento, com_historico=True))


@bp.patch("/agendamentos/<int:agendamento_id>/cancelar")
@login_required
def cancelar_agendamento(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    if not pode_cancelar(current_user, agendamento):
        abort(403)

    cancelar(agendamento, current_user)
    return jsonify(agendamento_json(agendamento, com_historico=True))


@bp.patch("/agendamentos/<int:agendamento_id>/status")
@admin_required
def alterar_status(agendamento_id):
    """Corpo: {"status": "confirmado"} ou {"status": "concluido"}"""
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    novo_status = campo_texto(corpo_json(), "status")

    mudar_status(agendamento, novo_status, alterado_por=current_user)
    return jsonify(agendamento_json(agendamento, com_historico=True))
