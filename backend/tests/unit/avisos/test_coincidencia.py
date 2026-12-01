from processo_seletivo.coincidencias.application.avisos import DECISAO, SOLICITACAO, _texto


def test_textos_sao_neutros_e_nao_carregam_credencial_ou_documento():
    proibidos = ("cpf", "123.456", "outra pessoa", "token", "documento anexado")
    for evento in (SOLICITACAO, DECISAO):
        assunto, corpo = _texto(evento)
        mensagem = f"{assunto} {corpo}".lower()
        assert all(item not in mensagem for item in proibidos)
        assert "área do candidato" in mensagem
