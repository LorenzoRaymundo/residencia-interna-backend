"""Rotas públicas do catálogo: áreas, serviços, profissionais e horários livres."""
from flask import abort, jsonify

from app.api import bp
from app.api.formatos import (
    area_json,
    parametro_data,
    parametro_inteiro,
    profissional_json,
    servico_json,
)
from app.extensions import db
from app.models import Area, Profissional, Servico, Usuario
from app.servicos.agenda import horarios_livres
from app.servicos.erros import RegraViolada


@bp.get("/areas")
def listar_areas():
    areas = db.session.execute(db.select(Area).order_by(Area.nome)).scalars().all()
    return jsonify([area_json(area) for area in areas])


@bp.get("/servicos")
def listar_servicos():
    """Serviços ativos. Opcional: ?area_id= para filtrar por área."""
    consulta = db.select(Servico).where(Servico.ativo.is_(True)).order_by(Servico.nome)

    area_id = parametro_inteiro("area_id")
    if area_id is not None:
        consulta = consulta.where(Servico.area_id == area_id)

    servicos = db.session.execute(consulta).scalars().all()
    return jsonify([servico_json(servico) for servico in servicos])


@bp.get("/profissionais")
def listar_profissionais():
    """Profissionais ativos. Opcional: ?servico_id= para ver só quem faz o serviço."""
    consulta = (
        db.select(Profissional)
        .join(Profissional.usuario)
        .where(Profissional.ativo.is_(True))
        .order_by(Usuario.nome)
    )

    servico_id = parametro_inteiro("servico_id")
    if servico_id is not None:
        consulta = consulta.where(Profissional.servicos.any(Servico.id == servico_id))

    profissionais = db.session.execute(consulta).scalars().all()
    return jsonify([profissional_json(profissional) for profissional in profissionais])


@bp.get("/profissionais/<int:profissional_id>/horarios")
def listar_horarios_livres(profissional_id):
    """Horários livres. Exemplo: /api/profissionais/1/horarios?data=2026-11-23&servico_id=2"""
    profissional = db.session.get(Profissional, profissional_id)
    if profissional is None or not profissional.ativo:
        abort(404)

    data = parametro_data("data")
    servico = db.session.get(Servico, parametro_inteiro("servico_id", obrigatorio=True))
    if servico is None or not servico.ativo:
        raise RegraViolada("Serviço indisponível.")
    if servico not in profissional.servicos:
        raise RegraViolada(f"{profissional.nome} não faz {servico.nome}.")

    horarios = horarios_livres(profissional, servico, data)
    return jsonify({
        "profissional_id": profissional.id,
        "servico_id": servico.id,
        "data": data.isoformat(),
        "horarios": [horario.strftime("%H:%M") for horario in horarios],
    })
