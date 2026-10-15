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


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Você saiu da sua conta.", "info")
    return redirect(url_for("main.landing"))
