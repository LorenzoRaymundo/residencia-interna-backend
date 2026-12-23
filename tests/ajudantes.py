"""Funções pequenas que vários testes usam."""
from datetime import date, datetime, time, timedelta

from app.extensions import db
from app.models import Usuario


def criar_usuario(nome, email, perfil, senha="senha123"):
    usuario = Usuario(nome=nome, email=email, perfil=perfil)  # type: ignore
    usuario.set_senha(senha)
    db.session.add(usuario)
    db.session.commit()
    return usuario


def amanha_as(hora, minuto=0):
    """Ex.: amanha_as(10) -> amanhã às 10:00. Sempre no futuro, em qualquer dia que o teste rodar."""
    return datetime.combine(date.today() + timedelta(days=1), time(hora, minuto))


# ---------- Login ----------

def entrar(navegador, usuario, senha="senha123"):
    """Faz login pela API (é o mesmo login das telas)."""
    resposta = navegador.post("/api/auth/login", json={"email": usuario.email, "senha": senha})
    assert resposta.status_code == 200
