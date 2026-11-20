from datetime import datetime, time
from decimal import Decimal, InvalidOperation

from flask import flash, redirect, render_template, request, url_for

from app.admin import bp
from app.auth.decorators import admin_required
from app.extensions import db
from app.models import Area, Bloqueio, Disponibilidade, Profissional, Servico, Usuario
from app.models.agenda import DIAS_SEMANA
from app.servicos.agenda import adicionar_jornada, criar_bloqueio
from app.servicos.erros import RegraViolada


@bp.route("/")
@admin_required
def painel():
    return render_template("admin/painel.html")


# ---------- Áreas ----------

@bp.route("/areas", methods=["GET", "POST"])
@admin_required
def areas():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        if not nome:
            flash("Informe o nome da área.", "erro")
        elif db.session.execute(db.select(Area).filter_by(nome=nome)).scalar_one_or_none():
            flash("Já existe uma área com esse nome.", "erro")
        else:
            db.session.add(Area(nome=nome))  # type: ignore
            db.session.commit()
            flash("Área criada.", "info")
        return redirect(url_for("admin.areas"))

    lista = db.session.execute(db.select(Area).order_by(Area.nome)).scalars().all()
    return render_template("admin/areas.html", areas=lista)


@bp.route("/areas/<int:area_id>/excluir", methods=["POST"])
@admin_required
def excluir_area(area_id):
    area = db.get_or_404(Area, area_id)
    # Área com serviços não pode sumir: os serviços ficariam sem área.
    if area.servicos:
        flash("Esta área tem serviços. Mova ou exclua os serviços antes.", "erro")
    else:
        db.session.delete(area)
        db.session.commit()
        flash("Área excluída.", "info")
    return redirect(url_for("admin.areas"))


# ---------- Serviços ----------

def _ler_servico(form):
    """Valida o formulário de serviço. Retorna (dados, erros)."""
    erros = []
    dados = {
        "nome": form.get("nome", "").strip(),
        "area_id": form.get("area_id", type=int),
        "duracao_minutos": form.get("duracao_minutos", type=int),
        "ativo": bool(form.get("ativo")),
    }

    if not dados["nome"]:
        erros.append("Informe o nome do serviço.")
    if not dados["area_id"] or db.session.get(Area, dados["area_id"]) is None:
        erros.append("Escolha uma área válida.")
    if not dados["duracao_minutos"] or dados["duracao_minutos"] <= 0:
        erros.append("A duração deve ser um número de minutos maior que zero.")

    # Aceita "35,50" ou "35.50". Decimal evita os erros de arredondamento do float.
    try:
        dados["preco"] = Decimal(form.get("preco", "").replace(",", "."))
        if dados["preco"] < 0:
            erros.append("O preço não pode ser negativo.")
    except InvalidOperation:
        erros.append("Preço inválido.")

    return dados, erros


def _todas_areas():
    return db.session.execute(db.select(Area).order_by(Area.nome)).scalars().all()


@bp.route("/servicos")
@admin_required
def servicos():
    lista = db.session.execute(
        db.select(Servico).join(Servico.area).order_by(Area.nome, Servico.nome)
    ).scalars().all()
    return render_template("admin/servicos.html", servicos=lista)


@bp.route("/servicos/novo", methods=["GET", "POST"])
@bp.route("/servicos/<int:servico_id>/editar", methods=["GET", "POST"])
@admin_required
def servico_form(servico_id=None):
    servico = db.get_or_404(Servico, servico_id) if servico_id else None
    areas = _todas_areas()
    if not areas:
        flash("Cadastre uma área antes de criar serviços.", "erro")
        return redirect(url_for("admin.areas"))

    if request.method == "POST":
        dados, erros = _ler_servico(request.form)
        if erros:
            for erro in erros:
                flash(erro, "erro")
            return render_template("admin/servico_form.html", servico=servico, areas=areas, dados=request.form), 400

        if servico is None:
            servico = Servico()
            db.session.add(servico)
        for campo, valor in dados.items():
            setattr(servico, campo, valor)
        db.session.commit()
        flash("Serviço salvo.", "info")
        return redirect(url_for("admin.servicos"))

    return render_template("admin/servico_form.html", servico=servico, areas=areas, dados=None)


# ---------- Profissionais ----------

def _todos_servicos():
    # Inclui os inativos: se sumissem do formulário, salvar desmarcaria eles sem querer.
    return db.session.execute(db.select(Servico).order_by(Servico.nome)).scalars().all()


@bp.route("/profissionais")
@admin_required
def profissionais():
    lista = db.session.execute(
        db.select(Profissional).join(Profissional.usuario).order_by(Usuario.nome)
    ).scalars().all()
    return render_template("admin/profissionais.html", profissionais=lista)


@bp.route("/profissionais/novo", methods=["GET", "POST"])
@bp.route("/profissionais/<int:profissional_id>/editar", methods=["GET", "POST"])
@admin_required
def profissional_form(profissional_id=None):
    profissional = db.get_or_404(Profissional, profissional_id) if profissional_id else None
    servicos = _todos_servicos()

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")
        ids = request.form.getlist("servicos", type=int)

        erros = []
        if not nome:
            erros.append("Informe o nome.")
        if not email:
            erros.append("Informe o e-mail.")
        else:
            dono = db.session.execute(db.select(Usuario).filter_by(email=email)).scalar_one_or_none()
            if dono and (profissional is None or dono.id != profissional.usuario_id):
                erros.append("Esse e-mail já está em uso.")
        # Senha é obrigatória só na criação; na edição, vazio = manter a atual.
        if profissional is None and len(senha) < 6:
            erros.append("A senha precisa ter pelo menos 6 caracteres.")
        if profissional is not None and senha and len(senha) < 6:
            erros.append("A nova senha precisa ter pelo menos 6 caracteres.")

        if erros:
            for erro in erros:
                flash(erro, "erro")
            return render_template(
                "admin/profissional_form.html", profissional=profissional,
                servicos=servicos, dados=request.form, marcados=set(ids),
            ), 400

        if profissional is None:
            # Cria o login (Usuario) e o registro de profissional juntos.
            usuario = Usuario(perfil="profissional")  # type: ignore
            profissional = Profissional(usuario=usuario)  # type: ignore
            db.session.add(profissional)
        usuario = profissional.usuario
        usuario.nome = nome
        usuario.email = email
        if senha:
            usuario.set_senha(senha)
        profissional.ativo = bool(request.form.get("ativo"))
        profissional.servicos = [s for s in servicos if s.id in ids]
        db.session.commit()
        flash("Profissional salvo.", "info")
        return redirect(url_for("admin.profissionais"))

    marcados = {s.id for s in profissional.servicos} if profissional else set()
    return render_template(
        "admin/profissional_form.html", profissional=profissional,
        servicos=servicos, dados=None, marcados=marcados,
    )


# ---------- Agenda do profissional (jornada e bloqueios) ----------

@bp.route("/profissionais/<int:profissional_id>/agenda")
@admin_required
def agenda(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    # Bloqueios que já passaram não interessam mais na tela.
    bloqueios = [b for b in profissional.bloqueios if b.fim > datetime.now()]
    return render_template(
        "admin/agenda.html", profissional=profissional, bloqueios=bloqueios, dias=DIAS_SEMANA,
    )


@bp.route("/profissionais/<int:profissional_id>/jornada", methods=["POST"])
@admin_required
def adicionar_faixa(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    try:
        hora_inicio = time.fromisoformat(request.form.get("hora_inicio", ""))
        hora_fim = time.fromisoformat(request.form.get("hora_fim", ""))
        dia = request.form.get("dia_semana", type=int)
        adicionar_jornada(profissional, dia, hora_inicio, hora_fim)
        flash("Horário de trabalho adicionado.", "info")
    except ValueError:
        flash("Horário inválido.", "erro")
    except RegraViolada as erro:
        flash(str(erro), "erro")
    return redirect(url_for("admin.agenda", profissional_id=profissional.id))


@bp.route("/jornada/<int:faixa_id>/excluir", methods=["POST"])
@admin_required
def excluir_faixa(faixa_id):
    faixa = db.get_or_404(Disponibilidade, faixa_id)
    profissional_id = faixa.profissional_id
    db.session.delete(faixa)
    db.session.commit()
    flash("Horário de trabalho removido.", "info")
    return redirect(url_for("admin.agenda", profissional_id=profissional_id))


@bp.route("/profissionais/<int:profissional_id>/bloqueios", methods=["POST"])
@admin_required
def adicionar_bloqueio(profissional_id):
    profissional = db.get_or_404(Profissional, profissional_id)
    try:
        inicio = datetime.fromisoformat(request.form.get("inicio", ""))
        fim = datetime.fromisoformat(request.form.get("fim", ""))
        criar_bloqueio(profissional, inicio, fim, request.form.get("motivo"))
        flash("Bloqueio criado.", "info")
    except ValueError:
        flash("Data ou hora inválida.", "erro")
    except RegraViolada as erro:
        flash(str(erro), "erro")
    return redirect(url_for("admin.agenda", profissional_id=profissional.id))


@bp.route("/bloqueios/<int:bloqueio_id>/excluir", methods=["POST"])
@admin_required
def excluir_bloqueio(bloqueio_id):
    bloqueio = db.get_or_404(Bloqueio, bloqueio_id)
    profissional_id = bloqueio.profissional_id
    db.session.delete(bloqueio)
    db.session.commit()
    flash("Bloqueio removido.", "info")
    return redirect(url_for("admin.agenda", profissional_id=profissional_id))
