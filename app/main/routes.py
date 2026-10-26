from flask import render_template

from app.extensions import db
from app.main import bp
from app.models import Area, Profissional, Usuario


@bp.route("/")
def landing():
    areas = db.session.execute(db.select(Area).order_by(Area.nome)).scalars().all()
    profissionais = db.session.execute(
        db.select(Profissional).filter_by(ativo=True).join(Profissional.usuario).order_by(Usuario.nome)
    ).scalars().all()
    return render_template("landing.html", areas=areas, profissionais=profissionais)
