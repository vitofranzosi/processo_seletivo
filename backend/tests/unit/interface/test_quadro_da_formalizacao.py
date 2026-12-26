"""O quadro do setor, sem banco (218): o grupo aberto, colunas, sinais, busca e vizinhas."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.formalizacao.application import situacao as s
from processo_seletivo.formalizacao.application.conjunto import Documento, Pessoa
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.interface import quadro_da_formalizacao as q

AGORA = datetime(2026, 12, 24, 12, tzinfo=UTC)
EDITAL = SimpleNamespace(id="11111111-1111-1111-1111-111111111111")


def documento(n, situacao=nomes.INCLUIDO, origem=nomes.ORIGEM_APRESENTACAO):
    return Documento(
        requisito_id=f"r{n}",
        chave=f"doc-{n}",
        nome=f"Documento {n}",
        momento=nomes.DA_CONVOCACAO,
        ordem=n,
        situacao=situacao,
        origem=origem,
        objeto_id=f"o{n}",
    )


def pessoa(n, *documentos, perfil="p1"):
    return Pessoa(
        inscricao_id=f"00000000-0000-0000-0000-{n:012d}",
        protocolo=f"INS-{n}",
        nome=f"Pessoa {n}",
        perfil_id=perfil,
        perfil_nome=f"Perfil {perfil}",
        perfil_ordem=0,
        convocacao_id="c",
        chamada_id="c",
        chamada=1,
        desfecho=None,
        documentos=list(documentos),
        convocada_em=AGORA,
        perfil_localidade="Campus Serra",
    )


def leitura(situacoes, saidas=()):
    return s.Leitura(
        edital=EDITAL,
        definicao=object(),
        exportacoes=[],
        pessoas=[p for p, _ in situacoes],
        situacoes={p.inscricao_id: situacao for p, situacao in situacoes},
        saidas=list(saidas),
    )


def saida(n):
    return s.Saida(
        f"s{n}", f"INS-S{n}", f"Saiu {n}", "p1", "Perfil", 0, "desistência expressa", AGORA, AGORA,
        "Renata", 0,
    )  # fmt: skip


@pytest.mark.parametrize(
    ("situacoes", "saidas", "aberto"),
    [
        ([s.JA_EXPORTADAS, s.A_EXPORTAR], 0, s.A_EXPORTAR),
        ([s.JA_EXPORTADAS, s.SEM_DOCUMENTO], 1, s.JA_EXPORTADAS),
        ([s.SEM_DOCUMENTO], 1, s.SEM_DOCUMENTO),
        ([], 1, s.DEIXARAM),
        ([], 0, s.A_EXPORTAR),
    ],
)
def test_abre_o_primeiro_grupo_com_gente(situacoes, saidas, aberto):
    """FR-12210."""
    lida = leitura(
        [(pessoa(n), x) for n, x in enumerate(situacoes)], [saida(n) for n in range(saidas)]
    )
    assert q.grupo_aberto(lida) == aberto
    assert q.grupo_aberto(lida, "nao-existe") == aberto
    assert q.grupo_aberto(lida, s.DEIXARAM) == s.DEIXARAM


def test_o_grupo_sem_documento_so_aparece_com_gente():
    """FR-12203."""
    com = q.montar(leitura([(pessoa(1), s.SEM_DOCUMENTO)]))
    sem = q.montar(leitura([(pessoa(1, documento(1)), s.A_EXPORTAR)]))
    assert [g["codigo"] for g in com.grupos] == list(s.SITUACOES)
    assert s.SEM_DOCUMENTO not in [g["codigo"] for g in sem.grupos]


@pytest.mark.parametrize(("quantos", "em_matriz"), [(1, True), (7, True), (8, False), (0, False)])
def test_acima_de_sete_documentos_a_matriz_da_lugar_a_relacao(quantos, em_matriz):
    """FR-12211."""
    alguem = pessoa(1, *(documento(n) for n in range(quantos)))
    quadro = q.montar(leitura([(alguem, s.A_EXPORTAR)]))
    assert quadro.em_matriz is em_matriz
    assert len(quadro.colunas) == quantos


def test_o_documento_que_nao_se_aplica_a_ninguem_nao_vira_coluna():
    """FR-12211: a coluna é de quem se aplica a alguém da relação."""
    um = pessoa(1, documento(1), documento(2, nomes.NAO_SE_APLICA))
    outro = pessoa(2, documento(1), documento(3, nomes.NAO_APRESENTADO))
    quadro = q.montar(leitura([(um, s.A_EXPORTAR), (outro, s.A_EXPORTAR)]))
    assert [c.requisito_id for c in quadro.colunas] == ["r1", "r3"]
    (perfil,) = quadro.perfis
    assert perfil.linhas[0].celulas[1]["sinal"] is q.NAO_SE_APLICA
    assert perfil.linhas[1].celulas[1]["sinal"] is q.NAO_APRESENTADO


def test_o_aceito_e_so_do_que_a_comissao_conferiu():
    """FR-12212: cada situação tem um sinal, e o ✓ é de um só."""
    da_inscricao = documento(1, origem=nomes.ORIGEM_DOCUMENTO)
    assert q.sinal(documento(1)).marca == "✓"
    assert q.sinal(da_inscricao) is q.SEM_CONFERENCIA
    for situacao in nomes.SITUACOES:
        if situacao in (nomes.INCLUIDO, *nomes.QUE_EXCLUEM):
            continue
        assert q.sinal(documento(1, situacao)).marca != "✓"
    # O oitavo é o do Requerimento de Matrícula, que a comissão não confere (221, UX-3752).
    declarado = documento(1, origem=nomes.ORIGEM_REQUERIMENTO)
    declarado.gerado = True
    assert q.sinal(declarado) is q.DECLARADO
    assert q.DECLARADO.marca != "✓"
    assert len(set(q.LEGENDA)) == 8


def test_a_busca_atravessa_os_grupos_e_diz_a_situacao():
    """FR-12214."""
    lida = leitura(
        [(pessoa(1, documento(1)), s.A_EXPORTAR), (pessoa(2, documento(1)), s.JA_EXPORTADAS)],
        [saida(1)],
    )
    achada = q.montar(lida, busca=" ins-2 ")
    (perfil,) = achada.perfis
    assert [x.titulo_da_situacao for x in perfil.linhas] == ["Já exportadas"]
    assert "ins-2" not in perfil.linhas[0].url.casefold()
    assert not any(g["aberto"] for g in achada.grupos)
    assert [x.nome for x in q.montar(lida, busca="saiu").saidas] == ["Saiu 1"]
    assert q.montar(lida, busca="ninguém").quantas == 0
    # Sem acento dos dois lados: "Informática" se acha por "informatica".
    com_acento = pessoa(3, documento(1))
    com_acento.nome = "Cecília Prado"
    assert q.montar(leitura([(com_acento, s.A_EXPORTAR)]), busca="cecilia").quantas == 1


def test_as_vizinhas_sao_as_do_grupo_e_a_proxima_nao_recomeca():
    """FR-12233: quem saiu do grupo depois de exportado segue da posição em que estava."""
    pessoas = [pessoa(n) for n in range(4)]
    lida = leitura(
        [
            (pessoas[0], s.A_EXPORTAR),
            (pessoas[1], s.JA_EXPORTADAS),
            (pessoas[2], s.A_EXPORTAR),
            (pessoas[3], s.A_EXPORTAR),
        ]
    )
    dentro = q.vizinhas(lida, pessoas[2].inscricao_id, grupo=s.A_EXPORTAR)
    assert (dentro["posicao"], dentro["total"]) == (2, 3)
    assert (dentro["anterior"]["nome"], dentro["proxima"]["nome"]) == ("Pessoa 0", "Pessoa 3")

    saiu = q.vizinhas(lida, pessoas[1].inscricao_id, grupo=s.A_EXPORTAR, perfil="p1")
    assert saiu["posicao"] is None
    assert saiu["proxima"]["nome"] == "Pessoa 2"
    assert "grupo=a_exportar&perfil=p1" in saiu["proxima"]["url"]
    assert saiu["volta"].endswith("?grupo=a_exportar&perfil=p1#relacao")

    todas = q.vizinhas(lida, pessoas[3].inscricao_id, grupo=s.DEIXARAM)
    assert (todas["posicao"], todas["total"], todas["proxima"]) == (4, 4, None)
