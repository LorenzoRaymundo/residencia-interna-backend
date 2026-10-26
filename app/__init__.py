import click
from flask import Flask

from app.config import Config
from app.extensions import db, login_manager

# cria o app, inicializa o banco de dados e o login manager, registra os blueprints e adiciona o comando init-db
def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from app.admin import bp as admin_bp
    from app.agendamentos import bp as agendamentos_bp
    from app.auth import bp as auth_bp
    from app.main import bp as main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(agendamentos_bp)

    app.cli.add_command(init_db)

    return app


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
