"""Como os dados entram (leitura do JSON recebido) e saem (objeto -> dicionário JSON)."""
from flask import request

from app.servicos.datas import ler_data, ler_data_hora
from app.servicos.erros import RegraViolada

# ---------- Entrada ----------


def corpo_json():
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise RegraViolada("Envie um JSON (objeto) no corpo, com Content-Type: application/json.")
    return dados


def campo_texto(dados, nome):
    valor = dados.get(nome, "")
    return valor if isinstance(valor, str) else ""


def campo_inteiro(dados, nome):
    valor = dados.get(nome)
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise RegraViolada(f"O campo '{nome}' precisa ser um número inteiro.")
    return valor


def campo_data_hora(dados, nome):
    try:
        return ler_data_hora(campo_texto(dados, nome))
    except ValueError:
        raise RegraViolada(f"O campo '{nome}' precisa ser data e hora no formato AAAA-MM-DDTHH:MM, sem fuso horário.")


def parametro_data(nome):
    try:
        return ler_data(request.args.get(nome))
    except ValueError:
        raise RegraViolada(f"Informe '{nome}' na URL no formato AAAA-MM-DD.")


def parametro_inteiro(nome, obrigatorio=False):
    valor = request.args.get(nome, type=int)
    if valor is None and obrigatorio:
        raise RegraViolada(f"Informe '{nome}' na URL (número inteiro).")
    return valor


# ---------- Saída ----------


def _data_hora(valor):
    return valor.isoformat(timespec="minutes")


def usuario_json(usuario):
    return {
        "id": usuario.id,
        "nome": usuario.nome,
        "email": usuario.email,
        "perfil": usuario.perfil,
    }


def area_json(area):
    return {"id": area.id, "nome": area.nome}


def servico_json(servico):
    return {
        "id": servico.id,
        "nome": servico.nome,
        "area": area_json(servico.area),
        "duracao_minutos": servico.duracao_minutos,
        # Texto ("35.00") e não número, para não perder centavos no caminho.
        "preco": str(servico.preco),
    }


def profissional_json(profissional):
    return {
        "id": profissional.id,
        "nome": profissional.nome,
        "servicos": [{"id": s.id, "nome": s.nome} for s in profissional.servicos if s.ativo],
    }


def agendamento_json(agendamento, com_historico=False):
    resultado = {
        "id": agendamento.id,
        "status": agendamento.status,
        "inicio": _data_hora(agendamento.inicio),
        "fim": _data_hora(agendamento.fim),
        "servico": {"id": agendamento.servico.id, "nome": agendamento.servico.nome},
        "profissional": {"id": agendamento.profissional.id, "nome": agendamento.profissional.nome},
        "cliente": {"id": agendamento.cliente.id, "nome": agendamento.cliente.nome},
        "criado_em": _data_hora(agendamento.criado_em),
    }
    if com_historico:
        resultado["historico"] = [historico_json(registro) for registro in agendamento.historico]
    return resultado


def historico_json(registro):
    return {
        "status_anterior": registro.status_anterior,
        "status_novo": registro.status_novo,
        "alterado_em": _data_hora(registro.alterado_em),
        "alterado_por": registro.alterado_por.nome if registro.alterado_por else None,
    }


def bloqueio_json(bloqueio):
    return {
        "id": bloqueio.id,
        "profissional_id": bloqueio.profissional_id,
        "inicio": _data_hora(bloqueio.inicio),
        "fim": _data_hora(bloqueio.fim),
        "motivo": bloqueio.motivo,
    }


def aviso_json(aviso):
    return {
        "id": aviso.id,
        "mensagem": aviso.mensagem,
        "agendamento_id": aviso.agendamento_id,
        "criado_em": _data_hora(aviso.criado_em),
        "lido": aviso.lido,
    }
