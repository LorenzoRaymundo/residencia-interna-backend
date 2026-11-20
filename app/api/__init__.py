"""API REST: as mesmas regras das telas, mas recebendo e devolvendo JSON."""
from flask import Blueprint

bp = Blueprint("api", __name__, url_prefix="/api")

from app.api import agendamentos, auth, avisos, bloqueios, catalogo, erros  # noqa: E402,F401
