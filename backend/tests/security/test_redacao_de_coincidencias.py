from processo_seletivo.coincidencias.application.avisos import EVENTOS, _texto
from processo_seletivo.coincidencias.application.participacao import (
    AfericaoDaParticipacao,
    exigir_estavel,
)


def test_avisos_nao_expoem_sentinelas_de_pii_ou_credencial():
    sentinelas = ("12345678909", "01/02/1990", "segredo@example.test", "codigo-123", "token")
    for evento in EVENTOS:
        mensagem = " ".join(_texto(evento)).lower()
        assert all(item.lower() not in mensagem for item in sentinelas)


def test_recusa_do_gate_expoe_contagem_e_caminho_sem_identificador_do_caso():
    afericao = AfericaoDaParticipacao((), (), (), (), (), ("caso-secreto",), "assinatura")
    try:
        exigir_estavel(afericao, operacao="publicar")
    except Exception as erro:
        texto = str(erro)
    assert "1 pendência" in texto
    assert "fila de coincidências" in texto
    assert "caso-secreto" not in texto
