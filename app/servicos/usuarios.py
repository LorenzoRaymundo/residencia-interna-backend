"""Regras de contas: cadastro de cliente, cadastro de profissional e login."""
from app.extensions import db
from app.models import Usuario

SENHA_TAMANHO_MINIMO = 6


def normalizar_email(email):
    # "Joao@Gmail.com " e "joao@gmail.com" são o mesmo e-mail: guardamos sempre do mesmo jeito.
    return (email or "").strip().lower()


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


def problemas_no_profissional(nome, email, senha, profissional_atual=None):
    """Mesma ideia, para o formulário de profissional do admin.

    profissional_atual é None quando o admin está criando um profissional novo.
    Na edição, a senha pode ficar vazia (mantém a atual).
    """
    problemas = []
    criando = profissional_atual is None

    if not nome:
        problemas.append("Informe o nome.")

    if not email:
        problemas.append("Informe o e-mail.")
    else:
        dono_do_email = buscar_por_email(email)
        email_e_de_outra_pessoa = dono_do_email is not None and (
            criando or dono_do_email.id != profissional_atual.usuario_id
        )
        if email_e_de_outra_pessoa:
            problemas.append("Esse e-mail já está em uso.")

    senha_curta = len(senha) < SENHA_TAMANHO_MINIMO
    if criando and senha_curta:
        problemas.append(f"A senha precisa ter pelo menos {SENHA_TAMANHO_MINIMO} caracteres.")
    if not criando and senha and senha_curta:
        problemas.append(f"A nova senha precisa ter pelo menos {SENHA_TAMANHO_MINIMO} caracteres.")

    return problemas


def cadastrar_cliente(nome, email, senha):
    # Cadastro público sempre cria cliente. Admin e profissional só o admin cria.
    usuario = Usuario(nome=nome, email=normalizar_email(email), perfil="cliente")  # type: ignore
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
    # Compara em minúsculas dos dois lados, para achar também contas antigas
    # que foram gravadas com letra maiúscula antes desta regra existir.
    consulta = db.select(Usuario).where(db.func.lower(Usuario.email) == normalizar_email(email))
    return db.session.execute(consulta).scalar_one_or_none()
