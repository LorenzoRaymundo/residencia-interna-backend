from datetime import datetime

from app.extensions import db

STATUS = ("pendente", "confirmado", "cancelado", "concluido")
# Status que ainda ocupam o horário do profissional.
STATUS_ATIVOS = ("pendente", "confirmado")


class Agendamento(db.Model):
    __tablename__ = "agendamentos"

    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey("profissionais.id"), nullable=False)
    servico_id = db.Column(db.Integer, db.ForeignKey("servicos.id"), nullable=False)
    # Horários no fuso local do salão (sem fuso gravado): o salão só atende num lugar.
    inicio = db.Column(db.DateTime, nullable=False)
    # Guardado (e não calculado) para o agendamento não mudar se a duração do serviço mudar.
    fim = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pendente")
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)

    cliente = db.relationship("Usuario")
    profissional = db.relationship("Profissional")
    servico = db.relationship("Servico")
