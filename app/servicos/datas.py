"""Leitura de datas e horas que chegam do usuário (formulários e API)."""
from datetime import date, datetime


def ler_data_hora(texto):
    """Converte "2026-11-23T10:00" em datetime. Texto inválido -> ValueError.

    O salão guarda tudo no horário local, sem fuso. Um texto com fuso
    (ex.: "2026-11-23T10:00-03:00") é recusado: comparar horário com fuso e sem fuso
    dá erro no Python e derrubaria a página.
    """
    data_hora = datetime.fromisoformat(texto or "")
    if data_hora.tzinfo is not None:
        raise ValueError("Data e hora com fuso horário não são aceitas.")
    return data_hora


def ler_data(texto):
    """Converte "2026-11-23" em date. Texto inválido -> ValueError."""
    return date.fromisoformat(texto or "")
