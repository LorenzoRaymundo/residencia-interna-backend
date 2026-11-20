from app.extensions import db

DIAS_SEMANA = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")


class Disponibilidade(db.Model):
    """Jornada de trabalho: uma faixa de horário em um dia da semana.

    Um profissional pode ter várias faixas no mesmo dia (ex.: 09:00-12:00 e 13:00-18:00,
    deixando o almoço de fora).
    """

    __tablename__ = "disponibilidades"

    id = db.Column(db.Integer, primary_key=True)
    profissional_id = db.Column(db.Integer, db.ForeignKey("profissionais.id"), nullable=False)
    # 0 = segunda ... 6 = domingo (mesmo padrão do datetime.weekday() do Python).
    dia_semana = db.Column(db.Integer, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fim = db.Column(db.Time, nullable=False)

    profissional = db.relationship("Profissional", back_populates="disponibilidades")

    @property
    def dia_nome(self):
        return DIAS_SEMANA[self.dia_semana]


class Bloqueio(db.Model):
    """Período em que o profissional não atende (folga, consulta médica, manutenção...)."""

    __tablename__ = "bloqueios"

    id = db.Column(db.Integer, primary_key=True)
    profissional_id = db.Column(db.Integer, db.ForeignKey("profissionais.id"), nullable=False)
    inicio = db.Column(db.DateTime, nullable=False)
    fim = db.Column(db.DateTime, nullable=False)
    motivo = db.Column(db.String(120), nullable=False)

    profissional = db.relationship("Profissional", back_populates="bloqueios")
