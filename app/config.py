import os

CHAVE_DE_DESENVOLVIMENTO = "dev-troque-esta-chave"


class Config:
    # Em produção, defina a variável de ambiente SECRET_KEY com um valor longo e aleatório.
    # Quem conhece essa chave consegue forjar o login de qualquer pessoa.
    SECRET_KEY = os.environ.get("SECRET_KEY", CHAVE_DE_DESENVOLVIMENTO)
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///salao.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Cookies de login: o JavaScript da página não consegue ler (HttpOnly) e o navegador
    # não manda o cookie quando outro site tenta enviar um formulário para cá (SameSite).
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # Cliente só pode cancelar até essa antecedência (admin pode sempre).
    CANCELAMENTO_HORAS_MINIMAS = 2
    # De quantos em quantos minutos os horários livres são oferecidos ao cliente.
    INTERVALO_HORARIOS_MINUTOS = 30


class TestConfig(Config):
    """Configuração usada pelos testes automatizados (pasta tests/)."""

    TESTING = True
    SECRET_KEY = "chave-dos-testes"
    # "sqlite://" sem arquivo = banco na memória. Cada teste começa com o banco vazio.
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    # Nos testes o código CSRF atrapalharia todo POST. Um teste próprio liga ele de novo
    # para conferir que a proteção funciona (tests/test_seguranca.py).
    WTF_CSRF_ENABLED = False
