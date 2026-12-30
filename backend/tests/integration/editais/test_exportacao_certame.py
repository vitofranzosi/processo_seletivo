"""O certame conduzido duas vezes: no Edital ensaiado e no importado do arquivo dele (253, SC-8651).

O roteiro é o de `test_verificacao_antes_da_analise_nos_modelos.py`, pelos comandos da aplicação:
comissão, inscrições, ordem (por títulos ou por sorteio), corte, verificação da autodeclaração com
um indeferimento e uma ausência, análise documental, apuração e faixa seguinte. Corre uma vez no
Edital publicado a partir do modelo do GPS e outra no Edital que nasceu do arquivo exportado do
primeiro, com as mesmas pessoas, as mesmas notas e as mesmas decisões.

**O que se compara, e o que não.** Nos títulos, o retrato inteiro tem de ser igual, pessoa a
pessoa. No sorteio a ordem não pode ser prometida: a chave leva a identidade do Perfil e da lista
(`sorteios/domain/chave.py`), que o Edital importado tem novas — o ensaio não antecipa o sorteio
real. Ali se comparam o tamanho das ordens e as garantias do roteiro, que valem nos dois; o que
depende de quem caiu em que lugar — a vaga da ampla, as filas — é de cada certame.

**A extração não se reusa.** O certame importado declara outra: observada a do ensaio, a relação
do segundo é congelada depois dela, e o GPS recusa o sorteio (`occurrence_precedes_freeze`). É a
regra de não aplicar a extração da origem (FR-15724) vista pelo lado de quem tentasse reusá-la.
"""

from datetime import timedelta
from functools import partial

import pytest
from django.utils import timezone

from processo_seletivo.editais.application import exportacao as servico
from processo_seletivo.processos.models import Edital
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import ELABORADORA, _criar_edital, aplicar_referencia
from tests.fixtures.publicacao import encerrar_inscricoes, levar_a_publicacao
from tests.fixtures.sorteio import METODO
from tests.integration.editais import test_verificacao_antes_da_analise_nos_modelos as roteiro

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

EXTRACAO_DO_IMPORTADO = {**METODO, "occurrence": "5901"}


class CertameImportado(roteiro.Certame):
    """O mesmo roteiro, com chaves de idempotência e extração próprias: é outro certame."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passos = 5000

    def _sortear(self):
        from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
        from processo_seletivo.sorteios.application.relacao import publicar_relacao
        from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
        from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste

        relacoes = [
            self._ato(publicar_relacao, edital_id=self.edital.id, **self._recorte(lista))["relacao"]
            for lista in (None, "PPI")
        ]
        ocorrencia = self._ato(
            observar_ocorrencia,
            fonte=EXTRACAO_DO_IMPORTADO["source"],
            referencia=EXTRACAO_DO_IMPORTADO["occurrence"],
            fonte_externa=FonteDeTeste(),
        )["ocorrencia"]
        for relacao in relacoes:
            self._ato(
                constituir_sorteio,
                edital_id=self.edital.id,
                relacao_id=relacao,
                ocorrencia_id=ocorrencia,
            )


def _declarar_a_extracao(edital):
    """O importado chega sem a extração do sorteio, e a publicação a cobra: declara-se a dele."""
    edital.refresh_from_db()
    if edital.metodo_de_sorteio_comum:
        Edital.objects.filter(pk=edital.pk).update(metodo_de_sorteio_comum=EXTRACAO_DO_IMPORTADO)


def _retrato(certame, indeferida, ausente):
    """O que aconteceu, dito pela posição de cada pessoa na lista de inscrições."""
    lugar = {inscricao.id: indice for indice, inscricao in enumerate(certame.inscricoes)}

    def lugares(pessoas):
        return [lugar[p.id] for p in pessoas]

    return {
        "ordem_da_ampla": lugares(certame.ordem(None)),
        "ordem_da_PPI": lugares(certame.ordem("PPI")),
        "indeferida_na_verificacao": lugar[indeferida.id],
        "ausente_na_verificacao": lugar[ausente.id],
        "ocupadas_na_ampla": certame.ocupadas(None),
        "ocupadas_na_PPI": certame.ocupadas("PPI"),
        "fila_da_PPI": lugares(certame.fila("PPI")),
        "fila_da_ampla": lugares(certame.fila(None)),
    }


def _conduzir(certame, chave):
    indeferida, ausente, seguintes = roteiro._ate_a_verificacao(certame)
    antes = _retrato(certame, indeferida, ausente)
    if chave == roteiro.TITULOS:
        certame.chamar_a_faixa_seguinte("PPI", 4)
        certame.chamar_a_faixa_seguinte(None, 2)
    certame.avaliar(certame.verificacao, dict.fromkeys(seguintes[:4], "FAVORAVEL"))
    certame.analisar_quem_participa()
    certame.apurar("A faixa seguinte e a verificação dela.")
    # As garantias do roteiro original, que têm de valer nos dois certames.
    assert certame.fila("PPI")[: roteiro.QUADRO["PPI"]] == seguintes[: roteiro.QUADRO["PPI"]]
    assert not {indeferida, ausente} & set(certame.fila("PPI"))
    return {
        "depois_da_verificacao": antes,
        "depois_da_faixa_seguinte": _retrato(certame, indeferida, ausente),
    }


@pytest.mark.parametrize("chave", (roteiro.TITULOS, roteiro.SORTEIO))
def test_o_importado_se_conduz_como_o_ensaiado(
    chave, vazio_sem_publicado, gestor, api_client, raiz_de_arquivos, monkeypatch
):
    elaboradora = ator_institucional(*ELABORADORA)
    # O ensaio: do modelo do GPS à publicação, com as inscrições abertas há cinco dias.
    aplicar_referencia(
        vazio_sem_publicado,
        elaboradora,
        chave=chave,
        ancora=timezone.localdate() - timedelta(days=5),
    )
    ensaiado = levar_a_publicacao(
        api_client,
        vazio_sem_publicado,
        regravar_rascunho=False,
        antes_de_submeter=roteiro._reduzir_o_quadro,
    )

    # A exportação, com as inscrições ainda abertas, e a importação noutro Edital.
    exportado = servico.exportar_edital(actor=elaboradora, edital_id=ensaiado.id)
    destino = _criar_edital(api_client, "cefor", "PS-2027-EXP", "202", "253-certame-destino-0001")
    servico.importar_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=exportado.dados,
        idempotency_key="253-certame-importar-0001",
    )
    importado = levar_a_publicacao(
        api_client,
        destino,
        regravar_rascunho=False,
        antes_de_submeter=_declarar_a_extracao,
        chave="publication-key-0002",
    )

    # Os dois certames, com as mesmas pessoas e as mesmas decisões.
    fim = timezone.now() - timedelta(days=1)
    ensaiado = encerrar_inscricoes(api_client, ensaiado, fim, suffix="enc")
    importado = encerrar_inscricoes(api_client, importado, fim, suffix="imp")
    primeiro = _conduzir(roteiro.Certame(ensaiado, gestor, quantos_ppi=8), chave)
    # As mesmas pessoas, com outro protocolo: o protocolo é único em toda a instalação.
    monkeypatch.setattr(roteiro, "inscrever", partial(roteiro.inscrever, primeiro=101))
    segundo = _conduzir(CertameImportado(importado, gestor, quantos_ppi=8), chave)

    if chave == roteiro.TITULOS:
        # Por pontuação, nada depende da identidade: igual, pessoa a pessoa.
        assert primeiro == segundo
    else:
        # **Só o que não depende de quem caiu em que lugar.** A ordem de cada certame é a dele, e
        # com ela mudam a pessoa da vaga da ampla, as filas e quantas vagas estão ocupadas: a
        # versão anterior deste trecho comparava essas quantidades entre os dois certames, e
        # falhava uma vez em algumas execuções, com `0 == 1` — a identidade do Perfil é sorteada a
        # cada execução. Fica o tamanho das ordens, que é o das inscrições, e as garantias do
        # roteiro, conferidas em cada certame: as de `_conduzir` e as duas abaixo.
        for momento in primeiro:
            for ordem in ("ordem_da_ampla", "ordem_da_PPI"):
                assert len(primeiro[momento][ordem]) == len(segundo[momento][ordem])
        for certame in (primeiro, segundo):
            # Indeferida uma e ausente a outra, ninguém ocupa a reservada antes da faixa seguinte.
            assert certame["depois_da_verificacao"]["ocupadas_na_PPI"] == 0
            for retrato in certame.values():
                assert retrato["ocupadas_na_ampla"] <= roteiro.QUADRO[None]
                assert retrato["ocupadas_na_PPI"] <= roteiro.QUADRO["PPI"]
