"""Preparação comum a todos os testes.

O pytest lê este arquivo sozinho. Cada função com @pytest.fixture vira um "ingrediente"
que o teste pede pelo nome nos parâmetros. Exemplo:

    def test_algo(cliente, servico):   # o pytest cria o cliente e o serviço antes
        ...

Cada teste roda com um banco novo, na memória, então um teste não interfere no outro.
"""
from datetime import time
from decimal import Decimal

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Area, Disponibilidade, Profissional, Servico
from tests.ajudantes import criar_usuario


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def navegador(app):
    """Faz requisições HTTP de mentira para o app, como se fosse um navegador."""
    return app.test_client()


# ---------- Pessoas ----------

@pytest.fixture
def cliente(app):
    return criar_usuario("Carla Cliente", "carla@teste.com", "cliente")


@pytest.fixture
def outro_cliente(app):
    return criar_usuario("Otávio Outro", "otavio@teste.com", "cliente")


@pytest.fixture
def admin(app):
    return criar_usuario("Ana Admin", "admin@teste.com", "admin")


# ---------- Catálogo ----------

@pytest.fixture
def servico(app):
    """Corte de 30 minutos."""
    area = Area(nome="Cabelo")  # type: ignore
    corte = Servico(area=area, nome="Corte", duracao_minutos=30, preco=Decimal("45.00"))  # type: ignore
    db.session.add(corte)
    db.session.commit()
    return corte


@pytest.fixture
def barbeiro(app, servico):
    """Barbeiro que faz o corte e trabalha das 09:00 às 18:00, todos os dias."""
    usuario = criar_usuario("Bruno Barbeiro", "bruno@teste.com", "profissional")
    profissional = Profissional(usuario=usuario, servicos=[servico])  # type: ignore
    for dia in range(7):
        profissional.disponibilidades.append(
            Disponibilidade(dia_semana=dia, hora_inicio=time(9), hora_fim=time(18))  # type: ignore
        )
    db.session.add(profissional)
    db.session.commit()
    return profissional
