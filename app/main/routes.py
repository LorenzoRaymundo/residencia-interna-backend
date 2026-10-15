from flask import render_template

from app.main import bp


@bp.route("/")
def landing():
    return render_template("landing.html")
