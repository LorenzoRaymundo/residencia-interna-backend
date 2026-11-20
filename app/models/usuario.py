from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(255), nullable=False)
    # "cliente", "profissional" ou "admin"
    perfil = db.Column(db.String(20), nullable=False, default="cliente")

    # uselist=False: um usuário tem no máximo um registro de profissional (1:1).
    profissional = db.relationship("Profissional", back_populates="usuario", uselist=False)

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def checar_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    @property
    def is_cliente(self):
        return self.perfil == "cliente"

    @property
    def is_admin(self):
        return self.perfil == "admin"

    @property
    def is_profissional(self):
        return self.perfil == "profissional"


@login_manager.user_loader
def carregar_usuario(usuario_id):
    return db.session.get(Usuario, int(usuario_id))
