"""Erros da API, sempre no mesmo formato: {"erro": "mensagem"} com o código HTTP certo.

    400 = dados errados ou regra de negócio não cumprida
    401 = precisa fazer login
    403 = está logado, mas não tem permissão
    404 = não existe
    500 = erro inesperado no servidor (a mensagem não mostra detalhes internos)
"""
from flask import jsonify, request

from app.api import bp
from app.servicos.erros import RegraViolada

MENSAGEM_PADRAO = {
    400: "Requisição inválida.",
    401: "Faça login para continuar.",
    403: "Você não tem permissão para isso.",
    404: "Não encontrado.",
    405: "Método não permitido nesta rota.",
    500: "Erro interno. Tente de novo em instantes.",
}


def resposta_de_erro(mensagem, codigo_http, detalhes=None):
    corpo = {"erro": mensagem}
    if detalhes:
        corpo["detalhes"] = detalhes
    return jsonify(corpo), codigo_http


@bp.errorhandler(RegraViolada)
def regra_violada(erro):
    return resposta_de_erro(str(erro), 400)


@bp.app_errorhandler(400)
@bp.app_errorhandler(401)
@bp.app_errorhandler(403)
@bp.app_errorhandler(404)
@bp.app_errorhandler(405)
@bp.app_errorhandler(500)
def erro_http(erro):
    # Só quem chamou /api/... recebe JSON. As telas continuam com a página de erro normal.
    if not request.path.startswith("/api/"):
        return erro
    return resposta_de_erro(MENSAGEM_PADRAO[erro.code], erro.code)
