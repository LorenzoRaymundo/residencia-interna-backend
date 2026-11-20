from urllib.parse import urlsplit

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_login.utils import login_url

from app.auth import bp
from app.extensions import login_manager
from app.servicos.usuarios import autenticar, cadastrar_cliente, problemas_no_cadastro


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.landing"))

    if request.method == "GET":
        return render_template("auth/login.html")

    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")
    usuario = autenticar(email, senha)

    if usuario is None:
        flash("E-mail ou senha inválidos.", "erro")
        return render_template("auth/login.html", email=email), 401

    lembrar = bool(request.form.get("lembrar"))
    login_user(usuario, remember=lembrar)
    return redirect(_destino_seguro(request.args.get("next")))


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("main.landing"))

    if request.method == "GET":
        return render_template("auth/registro.html")

    nome = request.form.get("nome", "").strip()
    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")

    problemas = problemas_no_cadastro(nome, email, senha)
    if problemas:
        for problema in problemas:
            flash(problema, "erro")
        return render_template("auth/registro.html", nome=nome, email=email), 400

    usuario = cadastrar_cliente(nome, email, senha)
    login_user(usuario)
    flash("Conta criada. Bem-vindo!", "info")
    return redirect(url_for("main.landing"))


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.landing"))


@login_manager.unauthorized_handler
def quando_precisa_de_login():
    # A API responde com erro 401 em JSON; as telas mandam para a página de login.
    if request.path.startswith("/api/"):
        abort(401)

    flash(login_manager.login_message, "erro")
    return redirect(login_url("auth.login", next_url=request.url))


def _destino_seguro(destino):
    # Só aceita caminhos do próprio site, para ninguém usar o login para mandar o usuário a outro site.
    if destino and destino.startswith("/") and not urlsplit(destino).netloc:
        return destino
    return url_for("main.landing")
