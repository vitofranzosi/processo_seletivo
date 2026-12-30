"""O certame conduzido duas vezes: no Edital ensaiado e no Edital importado do arquivo dele.

**Código do estudo de 30/12/2026, fora do produto.** Para rodar, copie para dentro da suíte — é lá
que estão as fixtures —, rode e apague:

    cp ../doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc/test_poc_certame_equivalente.py \\
       tests/integration/editais/
    POC_SAIDA=<pasta> TEST_DB_ENGINE=postgresql DB_USER=$USER DB_NAME=ps_poc_exp \\
      uv run pytest tests/integration/editais/test_poc_certame_equivalente.py -p no:xdist -q
    rm tests/integration/editais/test_poc_certame_equivalente.py

O roteiro é o de `test_verificacao_antes_da_analise_nos_modelos.py`, pelos comandos da aplicação:
comissão, inscrições, ordem (por títulos ou por sorteio), corte, verificação da autodeclaração com
um indeferimento e uma ausência, análise documental, apuração e faixa seguinte. Corre uma vez no
Edital publicado a partir do modelo e outra no Edital que nasceu do arquivo `.gps` exportado do
primeiro, com as mesmas pessoas, as mesmas notas e as mesmas decisões.

**O que se compara, e o que não.** Nos títulos, a ordem tem de ser a mesma pessoa a pessoa. No
sorteio ela não pode ser prometida: a chave leva a identidade do Perfil e da lista, que o Edital
importado tem novas. Ali se comparam os números — quantos ocupam, quantos ficam na fila — e as
garantias do roteiro, que valem nos dois.
"""

import json
import os
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from django.utils import timezone

from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import ELABORADORA, _criar_edital, aplicar_referencia
from tests.fixtures.publicacao import encerrar_inscricoes, levar_a_publicacao
from tests.fixtures.sorteio import METODO
from tests.integration.editais.test_verificacao_antes_da_analise_nos_modelos import (
    QUADRO,
    SORTEIO,
    TITULOS,
    Certame,
    _ate_a_verificacao,
    _reduzir_o_quadro,
)

POC = Path(__file__).resolve().parents[3].parent / (
    "doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc"
)
if not POC.exists():  # rodando da própria pasta do estudo
    POC = Path(__file__).resolve().parent
sys.path.insert(0, str(POC))

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


#: A extração do certame importado. **Não pode ser a do ensaio**: observada a 5900 no primeiro
#: certame, o segundo congela a relação depois dela, e o GPS recusa o sorteio
#: (`occurrence_precedes_freeze`). A prova esbarrou nisso antes de declarar outra.
EXTRACAO_DO_IMPORTADO = {**METODO, "occurrence": "5901"}


class CertameImportado(Certame):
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
    """O Edital importado chega sem a extração do sorteio, e a publicação a cobra."""
    from processo_seletivo.processos.models import Edital

    _reduzir_o_quadro(edital)  # o quadro já veio reduzido; aqui só repõe o método com a extração
    edital.refresh_from_db()
    if edital.metodo_de_sorteio_comum:
        Edital.objects.filter(pk=edital.pk).update(metodo_de_sorteio_comum=EXTRACAO_DO_IMPORTADO)


def _retrato(certame, indeferida, ausente, seguintes):
    """O que aconteceu, dito pela posição de cada pessoa na lista de inscrições."""
    lugar = {inscricao.id: indice for indice, inscricao in enumerate(certame.inscricoes)}

    def nomes(pessoas):
        return [lugar[p.id] for p in pessoas]

    return {
        "ordem_da_ampla": nomes(certame.ordem(None)),
        "ordem_da_PPI": nomes(certame.ordem("PPI")),
        "indeferida_na_verificacao": lugar[indeferida.id],
        "ausente_na_verificacao": lugar[ausente.id],
        "ocupadas_na_ampla": certame.ocupadas(None),
        "ocupadas_na_PPI": certame.ocupadas("PPI"),
        "fila_da_PPI": nomes(certame.fila("PPI")),
        "fila_da_ampla": nomes(certame.fila(None)),
    }


def _conduzir(certame, chave):
    indeferida, ausente, seguintes = _ate_a_verificacao(certame)
    antes = _retrato(certame, indeferida, ausente, seguintes)
    if chave == TITULOS:
        certame.chamar_a_faixa_seguinte("PPI", 4)
        certame.chamar_a_faixa_seguinte(None, 2)
    certame.avaliar(certame.verificacao, dict.fromkeys(seguintes[:4], "FAVORAVEL"))
    certame.analisar_quem_participa()
    certame.apurar("A faixa seguinte e a verificação dela.")
    depois = _retrato(certame, indeferida, ausente, seguintes)
    # A garantia do roteiro original, que tem de valer nos dois certames.
    assert certame.fila("PPI")[: QUADRO["PPI"]] == seguintes[: QUADRO["PPI"]]
    assert not {indeferida, ausente} & set(certame.fila("PPI"))
    return {"depois_da_verificacao": antes, "depois_da_faixa_seguinte": depois}


@pytest.mark.parametrize("chave", (TITULOS, SORTEIO))
def test_o_importado_se_conduz_como_o_ensaiado(
    chave, vazio_sem_publicado, gestor, api_client, raiz_de_arquivos, monkeypatch
):
    from functools import partial

    import comum

    from tests.integration.editais import (
        test_verificacao_antes_da_analise_nos_modelos as roteiro,
    )

    # --- o ensaio: do modelo do GPS à publicação, com as inscrições abertas há cinco dias
    hoje = timezone.localdate()
    aplicar_referencia(
        vazio_sem_publicado,
        ator_institucional(*ELABORADORA),
        chave=chave,
        ancora=hoje - timedelta(days=5),
    )
    ensaiado = levar_a_publicacao(
        api_client,
        vazio_sem_publicado,
        regravar_rascunho=False,
        antes_de_submeter=_reduzir_o_quadro,
    )

    # --- a exportação, com as inscrições ainda abertas, e a importação noutro Edital
    arquivo = comum.exportar(ensaiado, ambiente="ensaio")
    destino = _criar_edital(api_client, "cefor", "PS-2027-EXP", "202", "poc-exportacao-0001")
    destino, manifesto = comum.importar(destino, arquivo, nome_do_arquivo="ensaio.gps")
    importado = levar_a_publicacao(
        api_client,
        destino,
        regravar_rascunho=False,
        antes_de_submeter=_declarar_a_extracao,
        chave="publication-key-0002",
    )

    # --- os dois certames, com as mesmas pessoas e as mesmas decisões
    fim = timezone.now() - timedelta(days=1)
    ensaiado = encerrar_inscricoes(api_client, ensaiado, fim, suffix="enc")
    importado = encerrar_inscricoes(api_client, importado, fim, suffix="imp")
    primeiro = _conduzir(Certame(ensaiado, gestor, quantos_ppi=8), chave)
    # As mesmas pessoas, com outro protocolo: o protocolo é único em toda a instalação.
    monkeypatch.setattr(roteiro, "inscrever", partial(roteiro.inscrever, primeiro=101))
    segundo = _conduzir(CertameImportado(importado, gestor, quantos_ppi=8), chave)

    if chave == TITULOS:
        # Por pontuação, nada depende da identidade: tem de ser igual, pessoa a pessoa.
        assert primeiro == segundo
    else:
        # No sorteio, a ordem é de cada certame. Os números e as garantias são os mesmos.
        for momento in primeiro:
            for medida in ("ocupadas_na_ampla", "ocupadas_na_PPI"):
                assert primeiro[momento][medida] == segundo[momento][medida]
            for fila in ("fila_da_PPI", "fila_da_ampla", "ordem_da_ampla", "ordem_da_PPI"):
                assert len(primeiro[momento][fila]) == len(segundo[momento][fila])

    saida = os.environ.get("POC_SAIDA")
    if saida:
        Path(saida, f"{chave}.certame.json").write_text(
            json.dumps(
                {
                    "modelo": chave,
                    "arquivo_bytes": len(arquivo),
                    "origem": manifesto["origem"],
                    "ensaiado": primeiro,
                    "importado": segundo,
                    "identicos": primeiro == segundo,
                },
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
