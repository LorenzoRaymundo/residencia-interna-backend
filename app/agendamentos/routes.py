from datetime import datetime

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.agendamentos import bp
from app.auth.decorators import admin_required
from app.extensions import db
from app.models import Agendamento, Profissional, Servico
from app.servicos.agendamentos import ErroAgendamento, cancelar, criar_agendamento, mudar_status


@bp.route("/")
@login_required
def lista():
    # Cada perfil vê só o que lhe cabe.
    consulta = db.select(Agendamento).order_by(Agendamento.inicio.desc())
    if current_user.is_profissional:
        consulta = consulta.filter_by(profissional_id=current_user.profissional.id)
    elif not current_user.is_admin:
        consulta = consulta.filter_by(cliente_id=current_user.id)
    agendamentos = db.session.execute(consulta).scalars().all()
    return render_template("agendamentos/lista.html", agendamentos=agendamentos)


@bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo():
    if current_user.perfil != "cliente":
        flash("Só clientes podem agendar.", "erro")
        return redirect(url_for("agendamentos.lista"))

    servicos = db.session.execute(
        db.select(Servico).filter_by(ativo=True).order_by(Servico.nome)
    ).scalars().all()

    # Passo 1: escolher o serviço (vem na URL, ?servico_id=).
    # Passo 2: com o serviço escolhido, mostrar só quem faz ele.
    servico_id = request.values.get("servico_id", type=int)
    servico = db.session.get(Servico, servico_id) if servico_id else None
    profissionais = [p for p in servico.profissionais if p.ativo] if servico else []

    if request.method == "POST":
        try:
            inicio = datetime.fromisoformat(request.form.get("inicio", ""))
        except ValueError:
            flash("Data e hora inválidas.", "erro")
        else:
            try:
                criar_agendamento(
                    current_user, servico_id, request.form.get("profissional_id", type=int), inicio
                )
            except ErroAgendamento as erro:
                flash(str(erro), "erro")
            else:
                flash("Agendamento criado! Aguarde a confirmação do salão.", "info")
                return redirect(url_for("agendamentos.lista"))

    return render_template(
        "agendamentos/novo.html", servicos=servicos, servico=servico, profissionais=profissionais,
    )


@bp.route("/<int:agendamento_id>/cancelar", methods=["POST"])
@login_required
def cancelar_agendamento(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    if agendamento.cliente_id != current_user.id and not current_user.is_admin:
        abort(403)
    try:
        cancelar(agendamento, current_user)
        flash("Agendamento cancelado.", "info")
    except ErroAgendamento as erro:
        flash(str(erro), "erro")
    return redirect(url_for("agendamentos.lista"))


@bp.route("/<int:agendamento_id>/status", methods=["POST"])
@admin_required
def alterar_status(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    try:
        mudar_status(agendamento, request.form.get("status", ""))
        flash("Status atualizado.", "info")
    except ErroAgendamento as erro:
        flash(str(erro), "erro")
    return redirect(url_for("agendamentos.lista"))
