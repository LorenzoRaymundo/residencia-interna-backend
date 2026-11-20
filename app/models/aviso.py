from datetime import datetime

from app.extensions import db


class Aviso(db.Model):
    """Mensagem automática para um usuário, como "seu horário foi confirmado".

    Faz o papel de um e-mail de confirmação: o sistema grava a mensagem
    e a pessoa vê na tela de Avisos ou pela API.
    """

    __tablename__ = "avisos"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    agendamento_id = db.Column(db.Integer, db.ForeignKey("agendamentos.id"), nullable=True)
    mensagem = db.Column(db.String(300), nullable=False)
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)
    lido = db.Column(db.Boolean, nullable=False, default=False)

    usuario = db.relationship("Usuario")
    agendamento = db.relationship("Agendamento")
