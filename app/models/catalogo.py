from app.extensions import db

# Tabela de associação N:N entre profissionais e serviços.
# Não vira classe porque não guarda nada além das duas chaves.
profissional_servicos = db.Table(
    "profissional_servicos",
    db.Column("profissional_id", db.Integer, db.ForeignKey("profissionais.id"), primary_key=True),
    db.Column("servico_id", db.Integer, db.ForeignKey("servicos.id"), primary_key=True),
)


class Area(db.Model):
    __tablename__ = "areas"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(60), unique=True, nullable=False)

    servicos = db.relationship("Servico", back_populates="area", order_by="Servico.nome")


class Servico(db.Model):
    __tablename__ = "servicos"

    id = db.Column(db.Integer, primary_key=True)
    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"), nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    duracao_minutos = db.Column(db.Integer, nullable=False)
    # Numeric em vez de Float: dinheiro precisa de centavos exatos.
    preco = db.Column(db.Numeric(10, 2), nullable=False)
    # Desativar em vez de apagar, para não quebrar agendamentos antigos.
    ativo = db.Column(db.Boolean, nullable=False, default=True)

    area = db.relationship("Area", back_populates="servicos")
    profissionais = db.relationship(
        "Profissional", secondary=profissional_servicos, back_populates="servicos"
    )

    @property
    def profissionais_ativos(self):
        return [profissional for profissional in self.profissionais if profissional.ativo]


class Profissional(db.Model):
    __tablename__ = "profissionais"

    id = db.Column(db.Integer, primary_key=True)
    # O login (nome, email, senha) fica em Usuario; aqui só o que é do profissional.
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), unique=True, nullable=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)

    usuario = db.relationship("Usuario", back_populates="profissional")
    servicos = db.relationship(
        "Servico", secondary=profissional_servicos, back_populates="profissionais",
        order_by="Servico.nome",
    )
    # Jornada (dias/horários em que trabalha) e bloqueios (folgas, intervalos).
    # cascade: apagar uma faixa ou bloqueio pela lista também apaga do banco.
    disponibilidades = db.relationship(
        "Disponibilidade", back_populates="profissional", cascade="all, delete-orphan",
        order_by="[Disponibilidade.dia_semana, Disponibilidade.hora_inicio]",
    )
    bloqueios = db.relationship(
        "Bloqueio", back_populates="profissional", cascade="all, delete-orphan",
        order_by="Bloqueio.inicio",
    )

    @property
    def nome(self):
        return self.usuario.nome
