import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-troque-esta-chave")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///salao.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Cliente só pode cancelar até essa antecedência (admin pode sempre).
    CANCELAMENTO_HORAS_MINIMAS = 2
