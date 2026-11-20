from flask import jsonify
from flask_login import login_required, login_user, logout_user

from app.api import bp
from app.api.erros import resposta_de_erro
from app.api.formatos import campo_texto, corpo_json, usuario_json
from app.servicos.usuarios import autenticar, cadastrar_cliente, problemas_no_cadastro


@bp.post("/auth/registro")
def registro():
    dados = corpo_json()
    nome = campo_texto(dados, "nome").strip()
    email = campo_texto(dados, "email").strip()
    senha = campo_texto(dados, "senha")

    problemas = problemas_no_cadastro(nome, email, senha)
    if problemas:
        return resposta_de_erro("Cadastro inválido.", 400, detalhes=problemas)

    usuario = cadastrar_cliente(nome, email, senha)
    login_user(usuario)
    return jsonify(usuario_json(usuario)), 201


@bp.post("/auth/login")
def login():
    dados = corpo_json()
    usuario = autenticar(campo_texto(dados, "email").strip(), campo_texto(dados, "senha"))

    if usuario is None:
        return resposta_de_erro("E-mail ou senha inválidos.", 401)

    login_user(usuario)
    return jsonify(usuario_json(usuario))


@bp.post("/auth/logout")
@login_required
def logout():
    logout_user()
    return jsonify({"mensagem": "Você saiu da sua conta."})
