from datetime import date

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.agendamentos import bp
from app.auth.decorators import admin_required
from app.extensions import db
from app.models import Agendamento, Servico
from app.models.agendamento import STATUS_QUE_OCUPAM_HORARIO
from app.servicos.agenda import horarios_livres
from app.servicos.agendamentos import (
    agendamentos_visiveis_para,
    cancelar,
    criar_agendamento,
    mudar_status,
    pode_cancelar,
    pode_ver,
)
from app.servicos.datas import ler_data, ler_data_hora
from app.servicos.erros import RegraViolada


@bp.route("/")
@login_required
def lista():
    agendamentos = agendamentos_visiveis_para(current_user)
    return render_template("agendamentos/lista.html", agendamentos=agendamentos)


@bp.route("/<int:agendamento_id>")
@login_required
def detalhe(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    if not pode_ver(current_user, agendamento):
        abort(403)
    # A regra de quem pode cancelar fica em um lugar só (servicos/agendamentos.py), não no HTML.
    ainda_esta_ativo = agendamento.status in STATUS_QUE_OCUPAM_HORARIO
    mostrar_botao_cancelar = ainda_esta_ativo and pode_cancelar(current_user, agendamento)

    return render_template(
        "agendamentos/detalhe.html",
        agendamento=agendamento,
        mostrar_botao_cancelar=mostrar_botao_cancelar,
    )


@bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo():
    if not current_user.is_cliente:
        flash("Só clientes podem agendar.", "erro")
        return redirect(url_for("agendamentos.lista"))

    # A tela tem 3 passos. Cada passo recarrega a página levando o que já foi escolhido:
    #   1. serviço  ->  2. profissional e dia  ->  3. clicar num horário livre
    servico = _servico_escolhido()
    profissionais = servico.profissionais_ativos if servico else []
    profissional = _profissional_escolhido(profissionais)
    dia = _dia_escolhido()

    if request.method == "POST":
        try:
            inicio = ler_data_hora(request.form.get("inicio"))
            criar_agendamento(
                cliente=current_user,
                servico_id=request.form.get("servico_id", type=int),
                profissional_id=request.form.get("profissional_id", type=int),
                inicio=inicio,
            )
        except ValueError:
            flash("Data e hora inválidas.", "erro")
        except RegraViolada as erro:
            # A tela só mostra horários livres, mas alguém pode ter marcado
            # o mesmo horário enquanto a página estava aberta.
            flash(str(erro), "erro")
        else:
            flash("Pedido enviado! Você vai receber um aviso quando o salão confirmar.", "info")
            return redirect(url_for("agendamentos.lista"))

    horarios = None
    if servico and profissional and dia:
        horarios = horarios_livres(profissional, servico, dia)

    servicos = db.session.execute(
        db.select(Servico).where(Servico.ativo.is_(True)).order_by(Servico.nome)
    ).scalars().all()

    return render_template(
        "agendamentos/novo.html",
        servicos=servicos,
        servico=servico,
        profissionais=profissionais,
        profissional=profissional,
        dia=dia,
        livres=horarios,
        hoje=date.today(),
    )


def _servico_escolhido():
    servico_id = request.values.get("servico_id", type=int)
    if servico_id is None:
        return None
    return db.session.get(Servico, servico_id)


def _profissional_escolhido(profissionais_do_servico):
    profissional_id = request.values.get("profissional_id", type=int)
    for profissional in profissionais_do_servico:
        if profissional.id == profissional_id:
            return profissional
    return None


def _dia_escolhido():
    try:
        return ler_data(request.values.get("data"))
    except ValueError:
        return None


@bp.route("/<int:agendamento_id>/cancelar", methods=["POST"])
@login_required
def cancelar_agendamento(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    if not pode_cancelar(current_user, agendamento):
        abort(403)

    try:
        cancelar(agendamento, current_user)
        flash("Agendamento cancelado.", "info")
    except RegraViolada as erro:
        flash(str(erro), "erro")
    return redirect(url_for("agendamentos.lista"))


@bp.route("/<int:agendamento_id>/status", methods=["POST"])
@admin_required
def alterar_status(agendamento_id):
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    novo_status = request.form.get("status", "")

    try:
        mudar_status(agendamento, novo_status, alterado_por=current_user)
        flash("Status atualizado.", "info")
    except RegraViolada as erro:
        flash(str(erro), "erro")
    return redirect(url_for("agendamentos.lista"))
