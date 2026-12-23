"""Cadastro e login (app/servicos/usuarios.py)."""
from app.servicos.usuarios import autenticar, cadastrar_cliente, problemas_no_cadastro


def test_cadastro_valido_nao_tem_problemas(app):
    assert problemas_no_cadastro("Maria", "maria@teste.com", "123456") == []


def test_cadastro_invalido_lista_todos_os_problemas(app):
    problemas = problemas_no_cadastro("", "sem-arroba", "123")
    assert len(problemas) == 3


def test_email_repetido_e_recusado_mesmo_com_maiusculas(app):
    cadastrar_cliente("Maria", "maria@teste.com", "123456")

    problemas = problemas_no_cadastro("Outra Maria", "MARIA@Teste.com", "123456")
    assert "Esse e-mail já está cadastrado." in problemas


def test_senha_e_guardada_com_hash(app):
    usuario = cadastrar_cliente("Maria", "maria@teste.com", "minha-senha")

    assert usuario.senha_hash != "minha-senha"
    assert "minha-senha" not in usuario.senha_hash


def test_cadastro_sempre_cria_cliente(app):
    usuario = cadastrar_cliente("Maria", "maria@teste.com", "123456")
    assert usuario.perfil == "cliente"


def test_login_aceita_email_com_maiusculas_e_recusa_senha_errada(app):
    cadastrar_cliente("Maria", "maria@teste.com", "123456")

    assert autenticar("  Maria@Teste.com ", "123456") is not None
    assert autenticar("maria@teste.com", "errada") is None
    assert autenticar("ninguem@teste.com", "123456") is None
