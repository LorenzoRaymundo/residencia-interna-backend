class RegraViolada(Exception):
    """Uma regra de negócio não foi cumprida (ex.: "esse horário já está ocupado").

    A mensagem é escrita para o usuário final: as telas mostram ela num aviso
    vermelho e a API devolve ela no campo "erro" do JSON.
    """
