"""O custo de abrir a tela do recorte e o de ler o histórico (019, `SC-088`, `SC-090`).

**O modo de errar aqui é invisível com 40 pessoas e mata com 1.000.** Uma consulta por convocação
não aparece no cenário de teste comum — aparece no certame real, quando a tela que a comissão abre
dez vezes por dia passa a custar segundos. A medição é da **contagem de consultas**, e não só do
relógio: o relógio depende da máquina, e a contagem depende do desenho.

**O precedente está medido.** A tela do corte com 10.000 participantes custou 0,277 s contra teto de
3 s, e a contagem de consultas ficou intacta de 5 a 20.000 (`R-010`). O que se prende aqui é a mesma
propriedade: o custo é do **conjunto**, e não cresce com o número de chamadas praticadas.
"""

import time

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
from tests.fixtures.atendimento import (
    documentos_na_convocacao,
    endereco_da_pessoa,
    semear_comunicadas,
)
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

TETO_EM_SEGUNDOS = 3.0


@pytest.fixture
def cenario(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="perf-019"
    )


def semear(edital, quantas, *, desde=0, vencimento=None):
    """`quantas` convocações praticadas no recorte, gravadas direto.

    **Direto, e não pelo comando**: o que se mede é o custo da **leitura**, e fazer o comando
    percorrer autorização e idempotência mil vezes mediria outra coisa — e levaria minutos.
    """
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.publicacoes.application.selectors import effective_version

    apuracao = apuracao_vigente(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None)
    versao = effective_version(edital_id=edital.id)
    agora = timezone.now()
    inscricoes = [
        Inscricao.objects.create(
            created_at=agora,
            identity_subject=f"cpf:perf-{numero:05d}",
            edital=edital,
            profile_id=PROFILE_ID,
            nome_civil=f"Candidata {numero}",
            email=f"perf{numero}@exemplo.test",
            protocolo=f"INS-2026-P{numero:04d}",
        )
        for numero in range(desde, desde + quantas)
    ]
    Convocacao.objects.bulk_create(
        Convocacao(
            edital=edital,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=None,
            inscricao=inscricao,
            especie="VAGA_INICIAL",
            fundamento="Semeada para medição.",
            apuracao=apuracao,
            ato_de_ordenacao_id=apuracao.ato_id,
            corte_id=apuracao.corte_id,
            versao=versao,
            criado_por="medicao",
            criado_em=agora,
            vencimento=vencimento,
        )
        for inscricao in inscricoes
    )
    return inscricoes


def ler_o_recorte(edital):
    return selectors.leitura_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )


def consultas_para(funcao):
    with CaptureQueriesContext(connection) as capturadas:
        funcao()
    return len(capturadas)


def test_a_contagem_de_consultas_nao_cresce_com_o_numero_de_convocacoes(cenario):
    """`SC-088` e `SC-090`: o custo é do conjunto.

    **É a propriedade, e não o número.** Comparar contra uma constante prenderia a implementação de
    hoje; comparar 5 com 200 prova o que importa — que a curva é plana. Uma consulta por convocação
    faria a segunda medição custar quarenta vezes a primeira.
    """
    edital, _, _ = cenario
    semear(edital, 5)
    poucas = consultas_para(lambda: ler_o_recorte(edital))

    semear(edital, 200, desde=5)
    muitas = consultas_para(lambda: ler_o_recorte(edital))

    assert muitas <= poucas + 2, (
        f"a leitura do recorte passou de {poucas} para {muitas} consultas ao ir de 5 para 205 "
        "convocações: há uma consulta por chamada em algum ponto"
    )


def test_o_historico_responde_por_conjunto(cenario):
    """`SC-088`, `T088b`: o histórico carrega desfechos e comunicações de uma vez."""
    edital, _, _ = cenario
    semear(edital, 5)
    poucas = consultas_para(
        lambda: selectors.convocacoes_do_recorte(
            edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
        )
    )

    semear(edital, 200, desde=5)
    muitas = consultas_para(
        lambda: selectors.convocacoes_do_recorte(
            edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
        )
    )

    assert muitas == poucas, (
        f"o histórico passou de {poucas} para {muitas} consultas: o `prefetch_related` deixou de "
        "cobrir alguma relação"
    )


def test_a_tela_do_recorte_abre_abaixo_do_teto_com_mil_participantes(cenario):
    """`SC-090`: 1.000 participantes, teto de 3 s.

    **O relógio é o piso da garantia, e a contagem de consultas é o teto.** Uma máquina lenta faria
    esta medição falhar sem que o desenho tivesse piorado — por isso ela vem acompanhada da
    asserção de curva plana acima, que é a que de fato prende o defeito.
    """
    edital, _, _ = cenario
    semear(edital, 1000)

    inicio = time.perf_counter()
    leitura = ler_o_recorte(edital)
    decorrido = time.perf_counter() - inicio

    assert leitura["convocadas"] >= 1000
    assert decorrido < TETO_EM_SEGUNDOS, (
        f"a tela do recorte levou {decorrido:.3f}s com 1.000 convocações, contra teto de "
        f"{TETO_EM_SEGUNDOS}s"
    )


def test_as_previas_da_050_nao_crescem_com_as_convocacoes_do_recorte(cenario):
    """`SC-326`, `FR-888`: as prévias dos três gestos custam o mesmo com 5 e com 85 chamadas.

    **85 é o maior recorte do 28/2026.** As prévias saem da mesma leitura do recorte que a tela já
    faz; o que se prende aqui é que nada nelas volte a perguntar ao banco pessoa a pessoa — a
    primeira versão de `previa_das_pendentes` lia a versão de cada convocação, uma a uma.
    """
    from processo_seletivo.convocacao.application import fluxo

    edital, _, _ = cenario

    def custo():
        recorte = {"edital": edital, "perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": None}
        with CaptureQueriesContext(connection) as consultas:
            leitura = selectors.leitura_do_recorte(**recorte)
            fluxo.previa_dos_titulares(**recorte, leitura=leitura)
            fluxo.previa_dos_vencidos(**recorte, leitura=leitura)
            pendentes = fluxo.previa_das_pendentes(**recorte, leitura=leitura)
        return len(consultas), len(pendentes["linhas"])

    semear(edital, 5)
    com_cinco, pendentes_com_cinco = custo()
    semear(edital, 80, desde=5)
    com_oitenta_e_cinco, pendentes_com_oitenta_e_cinco = custo()

    assert (pendentes_com_cinco, pendentes_com_oitenta_e_cinco) == (5, 85)
    assert com_oitenta_e_cinco <= com_cinco + 2, (com_cinco, com_oitenta_e_cinco)


def test_a_correcao_nao_custa_consulta_por_cartao(cenario, client, settings):
    """`FR-3855`, `SC-1147` da `120`: a tela com 1 e com 20 chamadas que se corrigem custa o mesmo.

    **A tela inteira, e não só a prévia**: o cartão também cita a convocação anterior e o motivo, e
    uma relação lida no template — `convocacao_anterior` em vez de `convocacao_anterior_id` — seria
    uma consulta por cartão que a prévia sozinha não mostraria. A folga de duas é a deste arquivo.
    """
    from datetime import timedelta

    from django.urls import reverse

    from tests.interface.conftest import identificar

    settings.INTERFACE_SELETOR_IDENTIDADE = True
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])
    endereco = reverse("interface:convocacao", args=[edital.id, MARCO])
    vencimento = timezone.now() + timedelta(days=3)

    # Desde a `216` o formulário mora na página da pessoa, e as duas telas leem o recorte inteiro.
    def custo(url):
        with CaptureQueriesContext(connection) as consultas:
            pagina = client.get(url).content.decode()
        return len(consultas), pagina.count("data-correcao ")

    semear(edital, 1, vencimento=vencimento)
    da_pessoa = endereco_da_pessoa(Convocacao.objects.get(edital=edital))
    com_um = [custo(url) for url in (endereco, da_pessoa)]
    semear(edital, 19, desde=1, vencimento=vencimento)
    com_vinte = [custo(url) for url in (endereco, da_pessoa)]

    assert [formularios for _, formularios in com_um + com_vinte] == [0, 1, 0, 1]
    for (poucas, _), (muitas, _) in zip(com_um, com_vinte, strict=True):
        assert muitas <= poucas + 2, (com_um, com_vinte)


def test_o_atendimento_custa_o_mesmo_com_tres_e_com_cem(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, client, settings
):
    """FR-12171, SC-5907: o quadro, a página da pessoa e a conferência do lote, com documentos."""
    from datetime import timedelta
    from unittest import mock

    from django.urls import reverse

    from tests.fixtures import documentos_da_convocacao as d
    from tests.interface.conftest import identificar

    settings.INTERFACE_SELETOR_IDENTIDADE = True
    edital, _, _ = d.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=documentos_na_convocacao(4),
        prefixo="perf-216",
    )
    identificar(client, "carlos", ["gestor"])
    vencimento = timezone.now() + timedelta(days=3)
    primeira = semear_comunicadas(edital, 3, vencimento=vencimento)[0]
    quadro = reverse("interface:convocacao", args=[edital.id, MARCO])
    enderecos = (
        quadro + "?grupo=sem_envio",
        endereco_da_pessoa(primeira, "?grupo=sem_envio"),
        reverse("interface:nao-atendimento-dos-vencidos", args=[edital.id, MARCO]),
    )

    def custos():
        saida = []
        with mock.patch(
            "django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9)
        ):
            for url in enderecos:
                with CaptureQueriesContext(connection) as consultas:
                    assert client.get(url).status_code == 200
                saida.append(len(consultas))
        return saida

    custos()
    com_tres = custos()
    semear_comunicadas(edital, 97, desde=3, vencimento=vencimento)
    com_cem = custos()

    for poucas, muitas in zip(com_tres, com_cem, strict=True):
        assert muitas <= poucas + 2, (com_tres, com_cem)
