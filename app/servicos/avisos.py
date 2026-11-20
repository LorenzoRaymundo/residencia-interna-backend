"""Avisos automáticos: o sistema "manda" uma mensagem a cada mudança no agendamento.

As funções daqui não fazem commit. Quem chama (criar, mudar status) salva o
agendamento e o aviso juntos: ou os dois ficam gravados, ou nenhum.
"""
from app.extensions import db
from app.models import Aviso

MENSAGEM_PARA_O_CLIENTE = {
    "pendente": "Recebemos seu pedido: {}. Aguarde a confirmação do salão.",
    "confirmado": "Seu horário está confirmado: {}.",
    "cancelado": "Seu agendamento foi cancelado: {}.",
    "concluido": "Obrigado pela visita! Atendimento concluído: {}.",
}

# O profissional só é avisado do que muda a agenda dele: horário novo ou horário liberado.
MENSAGEM_PARA_O_PROFISSIONAL = {
    "pendente": "Novo agendamento: {}.",
    "cancelado": "Agendamento cancelado: {}.",
}


def avisar_mudanca_de_status(agendamento):
    quando = agendamento.inicio.strftime("%d/%m às %H:%M")

    para_o_cliente = f"{agendamento.servico.nome} com {agendamento.profissional.nome}, {quando}"
    mensagem = MENSAGEM_PARA_O_CLIENTE[agendamento.status].format(para_o_cliente)
    _criar_aviso(agendamento.cliente, agendamento, mensagem)

    if agendamento.status in MENSAGEM_PARA_O_PROFISSIONAL:
        para_o_profissional = f"{agendamento.servico.nome} para {agendamento.cliente.nome}, {quando}"
        mensagem = MENSAGEM_PARA_O_PROFISSIONAL[agendamento.status].format(para_o_profissional)
        _criar_aviso(agendamento.profissional.usuario, agendamento, mensagem)


def _criar_aviso(usuario, agendamento, mensagem):
    aviso = Aviso(usuario=usuario, agendamento=agendamento, mensagem=mensagem)  # type: ignore
    db.session.add(aviso)


def avisos_do_usuario(usuario):
    consulta = (
        db.select(Aviso)
        .where(Aviso.usuario_id == usuario.id)
        .order_by(Aviso.criado_em.desc())
    )
    return db.session.execute(consulta).scalars().all()


def quantidade_de_avisos_nao_lidos(usuario):
    consulta = db.select(db.func.count(Aviso.id)).where(
        Aviso.usuario_id == usuario.id,
        Aviso.lido.is_(False),
    )
    return db.session.execute(consulta).scalar_one()


def marcar_todos_como_lidos(usuario):
    db.session.execute(
        db.update(Aviso)
        .where(Aviso.usuario_id == usuario.id, Aviso.lido.is_(False))
        .values(lido=True)
    )
    db.session.commit()
