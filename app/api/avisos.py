from flask import jsonify
from flask_login import current_user, login_required

from app.api import bp
from app.api.formatos import aviso_json
from app.servicos.avisos import avisos_do_usuario


@bp.get("/avisos")
@login_required
def listar_avisos():
    """As confirmações automáticas do usuário logado, da mais nova para a mais antiga."""
    avisos = avisos_do_usuario(current_user)
    return jsonify([aviso_json(aviso) for aviso in avisos])
