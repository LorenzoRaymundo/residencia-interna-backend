from flask import abort, jsonify

from app.api import bp
from app.api.formatos import bloqueio_json, campo_data_hora, campo_inteiro, campo_texto, corpo_json
from app.auth.decorators import admin_required
from app.extensions import db
from app.models import Profissional
from app.servicos.agenda import criar_bloqueio


@bp.post("/bloqueios")
@admin_required
def novo_bloqueio():
    """Corpo: {"profissional_id": 1, "inicio": "2026-11-24T14:00", "fim": "2026-11-24T16:00", "motivo": "Médico"}"""
    dados = corpo_json()

    profissional = db.session.get(Profissional, campo_inteiro(dados, "profissional_id"))
    if profissional is None:
        abort(404)

    bloqueio = criar_bloqueio(
        profissional,
        inicio=campo_data_hora(dados, "inicio"),
        fim=campo_data_hora(dados, "fim"),
        motivo=campo_texto(dados, "motivo"),
    )
    return jsonify(bloqueio_json(bloqueio)), 201
