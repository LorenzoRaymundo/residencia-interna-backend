from flask import Blueprint

bp = Blueprint("avisos", __name__, url_prefix="/avisos")

from app.avisos import routes  # noqa: E402,F401
