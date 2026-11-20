"""Regras de contas: cadastro de cliente e login."""
from app.extensions import db
from app.models import Usuario

SENHA_TAMANHO_MINIMO = 6


def problemas_no_cadastro(nome, email, senha):
    """Devolve a lista do que está errado no cadastro. Lista vazia = pode cadastrar."""
    problemas = []

    if not nome:
        problemas.append("Informe seu nome.")

    if "@" not in email:
        problemas.append("Informe um e-mail válido.")
    elif buscar_por_email(email) is not None:
        problemas.append("Esse e-mail já está cadastrado.")

    if len(senha) < SENHA_TAMANHO_MINIMO:
        problemas.append(f"A senha precisa ter pelo menos {SENHA_TAMANHO_MINIMO} caracteres.")

    return problemas


def cadastrar_cliente(nome, email, senha):
    # Cadastro público sempre cria cliente. Admin e profissional só o admin cria.
    usuario = Usuario(nome=nome, email=email, perfil="cliente")  # type: ignore
    usuario.set_senha(senha)
    db.session.add(usuario)
    db.session.commit()
    return usuario


def autenticar(email, senha):
    """Devolve o usuário se e-mail e senha estiverem certos; senão, None."""
    usuario = buscar_por_email(email)
    if usuario is None or not usuario.checar_senha(senha):
        return None
    return usuario


def buscar_por_email(email):
    consulta = db.select(Usuario).where(Usuario.email == email)
    return db.session.execute(consulta).scalar_one_or_none()
