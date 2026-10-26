from urllib.parse import urlsplit

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth import bp
from app.extensions import db
from app.models import Usuario


def _destino_seguro(destino):
    # Só aceita caminhos relativos, para evitar open redirect.
    if destino and destino.startswith("/") and not urlsplit(destino).netloc:
        return destino
    return url_for("main.landing")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.landing"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")
        usuario = db.session.execute(
            db.select(Usuario).filter_by(email=email)
        ).scalar_one_or_none()

        if usuario is None or not usuario.checar_senha(senha):
            flash("E-mail ou senha inválidos.", "erro")
            return render_template("auth/login.html", email=email), 401

        login_user(usuario, remember=bool(request.form.get("lembrar")))
        return redirect(_destino_seguro(request.args.get("next")))

    return render_template("auth/login.html")


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    # Cadastro público: sempre cria cliente. Admin e profissional só o admin cria.
    if current_user.is_authenticated:
        return redirect(url_for("main.landing"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")

        erros = []
        if not nome:
            erros.append("Informe seu nome.")
        if "@" not in email:
            erros.append("Informe um e-mail válido.")
        elif db.session.execute(db.select(Usuario).filter_by(email=email)).scalar_one_or_none():
            erros.append("Esse e-mail já está cadastrado.")
        if len(senha) < 6:
            erros.append("A senha precisa ter pelo menos 6 caracteres.")

        if erros:
            for erro in erros:
                flash(erro, "erro")
            return render_template("auth/registro.html", nome=nome, email=email), 400

        usuario = Usuario(nome=nome, email=email, perfil="cliente")  # type: ignore
        usuario.set_senha(senha)
        db.session.add(usuario)
        db.session.commit()
        login_user(usuario)
        flash("Conta criada. Bem-vindo!", "info")
        return redirect(url_for("main.landing"))

    return render_template("auth/registro.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.landing"))
