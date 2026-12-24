"""As colunas e as células da relação em matriz (220, FR-12303 e FR-12304).

Os casos em que uma matriz mente com facilidade: dois requisitos de mesmo nome, o arquivo da
inscrição que saiu por um item da convocação, e o documento de quem ficou de fora.
"""

from types import SimpleNamespace

from processo_seletivo.formalizacao.application.conjunto import Documento
from processo_seletivo.formalizacao.application.exportar import (
    Leitura,
    _celulas,
    _colunas_da_relacao,
)
from processo_seletivo.formalizacao.domain import nomes


def _documento(requisito, nome, situacao=nomes.INCLUIDO, *, inscricao=False, ordem=1, fonte=None):
    incluido = situacao == nomes.INCLUIDO
    return Documento(
        requisito_id=requisito,
        chave=requisito,
        nome=nome,
        momento=nomes.DA_INSCRICAO if inscricao else nomes.DA_CONVOCACAO,
        ordem=ordem,
        situacao=situacao,
        origem=(nomes.ORIGEM_DOCUMENTO if inscricao else nomes.ORIGEM_APRESENTACAO)
        if incluido
        else "",
        objeto_id=f"arquivo-{requisito}" if incluido else "",
        fonte=fonte,
    )


def _leitura(*documentos, motivo=None, falhas=None):
    caminhos = (
        {} if motivo else {d.objeto_id: f"pasta/{d.nome}.pdf" for d in documentos if d.incluivel}
    )
    return Leitura(
        pessoa=SimpleNamespace(documentos=list(documentos)),
        motivo=motivo,
        caminhos=caminhos,
        falhas=falhas or {},
    )


def _matriz(*leituras):
    colunas = _colunas_da_relacao(leituras)
    return list(colunas), [_celulas(leitura, colunas) for leitura in leituras]


def test_os_da_inscricao_vem_antes_e_o_que_nao_se_aplica_a_ninguem_nao_vira_coluna():
    colunas, celulas = _matriz(
        _leitura(
            _documento("r3", "Histórico", ordem=3),
            _documento("r2", "Certidão", nomes.NAO_APRESENTADO, ordem=2),
            _documento("r1", "Identidade", inscricao=True, ordem=9),
            _documento("r4", "Laudo", nomes.NAO_SE_APLICA, ordem=4),
        )
    )
    assert colunas == ["Identidade", "Certidão", "Histórico"]
    assert celulas == [["✓ sem conferência", "não apresentado", "✓"]]


def test_o_que_nao_se_pede_a_uma_pessoa_se_escreve():
    _, celulas = _matriz(
        _leitura(_documento("r1", "Laudo")),
        _leitura(_documento("r1", "Laudo", nomes.NAO_SE_APLICA)),
        _leitura(),
    )
    assert celulas == [["✓"], ["não se aplica"], ["não se aplica"]]


def test_dois_requisitos_de_mesmo_nome_dividem_a_coluna():
    """Um por curso: cada pessoa tem o seu, e nenhuma aparece devendo o do outro."""
    colunas, celulas = _matriz(
        _leitura(_documento("a", "Histórico"), _documento("b", "Histórico", nomes.NAO_SE_APLICA)),
        _leitura(_documento("b", "Histórico", nomes.NAO_APRESENTADO)),
        _leitura(_documento("a", "Histórico"), _documento("b", "Histórico", nomes.NAO_CONFERIDO)),
    )
    assert colunas == ["Histórico"]
    assert celulas == [["✓"], ["não apresentado"], ["✓; não conferido"]]


def test_o_arquivo_da_inscricao_aproveitado_aponta_o_documento_em_que_saiu():
    aproveitado = _documento("c", "Diploma", fonte=SimpleNamespace(requirement_id="i"))
    da_inscricao = _documento("i", "Certificado", inscricao=True)
    colunas, celulas = _matriz(_leitura(da_inscricao), _leitura(aproveitado))

    assert colunas == ["Certificado", "Diploma"]
    assert celulas == [["✓ sem conferência", "não se aplica"], ["✓ em “Diploma”", "✓"]]


def test_quem_ficou_de_fora_nao_tem_nenhum_check():
    diploma = _documento("c", "Diploma", fonte=SimpleNamespace(requirement_id="i"))
    historico = _documento("h", "Histórico", ordem=2)
    fora = _leitura(
        diploma,
        historico,
        motivo=nomes.INDISPONIVEL,
        falhas={historico.objeto_id: nomes.INDISPONIVEL},
    )
    _, celulas = _matriz(_leitura(_documento("i", "Certificado", inscricao=True)), fora)
    assert celulas[1] == ["pessoa não incluída", "pessoa não incluída", "arquivo indisponível"]
