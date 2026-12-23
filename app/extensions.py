from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()

login_manager = LoginManager()
setattr(login_manager, "login_view", "auth.login")
login_manager.login_message = "Faça login para acessar esta página."
login_manager.login_message_category = "erro"

# Proteção contra CSRF: todo formulário (POST) das telas precisa mandar um código
# secreto que só o nosso site conhece. Assim, outro site não consegue enviar um
# formulário "em nome" de quem está logado aqui (ex.: cancelar um horário).
csrf = CSRFProtect()
