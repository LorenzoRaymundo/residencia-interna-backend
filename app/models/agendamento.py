from datetime import datetime

from app.extensions import db

STATUS = ("pendente", "confirmado", "cancelado", "concluido")

# Cancelado e concluído liberam o horário; os outros dois ainda ocupam a agenda.
STATUS_QUE_OCUPAM_HORARIO = ("pendente", "confirmado")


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
    historico = db.relationship(
        "HistoricoAgendamento", back_populates="agendamento", order_by="HistoricoAgendamento.id",
    )


class HistoricoAgendamento(db.Model):
    """Uma linha para cada mudança de status: quem mudou, de quê para quê e quando."""

    __tablename__ = "historico_agendamentos"

    id = db.Column(db.Integer, primary_key=True)
    agendamento_id = db.Column(db.Integer, db.ForeignKey("agendamentos.id"), nullable=False)
    # Fica vazio na primeira linha, que é a criação do agendamento.
    status_anterior = db.Column(db.String(20), nullable=True)
    status_novo = db.Column(db.String(20), nullable=False)
    alterado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)
    alterado_por_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=True)

    agendamento = db.relationship("Agendamento", back_populates="historico")
    alterado_por = db.relationship("Usuario")
