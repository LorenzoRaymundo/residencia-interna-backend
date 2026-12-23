from urllib.parse import urlsplit

import click
from flask import Flask, flash, redirect, request, url_for
from flask_wtf.csrf import CSRFError

from app.config import CHAVE_DE_DESENVOLVIMENTO, Config
from app.extensions import csrf, db, login_manager


def create_app(config_class=Config):
    """Cria o app: carrega a configuração, liga o banco e o login e registra as partes do sistema."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    if app.config["SECRET_KEY"] == CHAVE_DE_DESENVOLVIMENTO:
        app.logger.warning("SECRET_KEY de desenvolvimento em uso. Defina SECRET_KEY antes de publicar o site.")

    # JSON da API mais fácil de ler: mantém a ordem dos campos e os acentos.
    app.json.sort_keys = False  # type: ignore
    app.json.ensure_ascii = False  # type: ignore

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app.admin import bp as admin_bp
    from app.agendamentos import bp as agendamentos_bp
    from app.api import bp as api_bp
    from app.auth import bp as auth_bp
    from app.avisos import bp as avisos_bp
    from app.main import bp as main_bp

    app.register_blueprint(main_bp)       # página inicial
    app.register_blueprint(auth_bp)       # login, cadastro, logout
    app.register_blueprint(admin_bp)      # painel do administrador
    app.register_blueprint(agendamentos_bp)
    app.register_blueprint(avisos_bp)     # confirmações automáticas
    app.register_blueprint(api_bp)        # mesma coisa em JSON, em /api

    # A API não usa o código CSRF porque só aceita corpo JSON (Content-Type: application/json).
    # Um formulário de outro site não consegue mandar esse tipo de corpo, então o ataque não funciona.
    csrf.exempt(api_bp)

    app.register_error_handler(CSRFError, formulario_expirado)
    app.cli.add_command(init_db)

    return app


def formulario_expirado(erro):
    # Acontece quando o código CSRF do formulário falta ou venceu (página aberta há muito tempo).
    flash("O formulário expirou. Tente de novo.", "erro")
    pagina_anterior = request.referrer or ""
    veio_do_nosso_site = urlsplit(pagina_anterior).netloc == request.host
    return redirect(pagina_anterior if veio_do_nosso_site else url_for("main.landing"))


@click.command("init-db")
def init_db():
    """Cria as tabelas e o usuário admin inicial (admin / admin)."""
    from app.models import Usuario

    db.create_all()

    admin = db.session.execute(
        db.select(Usuario).filter_by(email="admin")
    ).scalar_one_or_none()
    if admin:
        click.echo("Banco pronto. Usuário admin já existe.")
        return

    admin = Usuario(nome="Administrador", email="admin", perfil="admin") # type: ignore
    admin.set_senha("admin")
    db.session.add(admin)
    db.session.commit()
    click.echo("Banco criado. Usuário admin criado (login: admin / senha: admin).")
    click.echo("Troque essa senha antes de usar o sistema de verdade.")
