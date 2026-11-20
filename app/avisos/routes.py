from flask import render_template
from flask_login import current_user, login_required

from app.avisos import bp
from app.servicos.avisos import avisos_do_usuario, marcar_todos_como_lidos, quantidade_de_avisos_nao_lidos


@bp.route("/")
@login_required
def lista():
    avisos = avisos_do_usuario(current_user)
    # Guarda quais eram novos (para destacar na tela) antes de marcar tudo como lido.
    ids_dos_novos = [aviso.id for aviso in avisos if not aviso.lido]
    marcar_todos_como_lidos(current_user)
    return render_template("avisos/lista.html", avisos=avisos, ids_dos_novos=ids_dos_novos)


@bp.app_context_processor
def contador_de_avisos():
    # Deixa "avisos_nao_lidos" disponível em todas as páginas, para o menu do topo.
    if not current_user.is_authenticated:
        return {"avisos_nao_lidos": 0}
    return {"avisos_nao_lidos": quantidade_de_avisos_nao_lidos(current_user)}
