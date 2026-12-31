"""Minhas atividades e o Centro nos cenários que a validação da `196` pede (CEN-1).

Os C01–C20 não produziam três grupos da página: uma linha em **Impedidas** com quem resolve (C21),
a publicação própria do resultado de uma Etapa em **Requerem sua ação** do Publicador (C22) e a
mesma publicação em **Aguardando prazo**, com a data em que fica disponível (C23). Cada caso monta
**um** cenário pelo comando de carga (dois no mesmo banco colidem), lê a página como cada pessoa a
lê — quem tem a base vê, quem não tem não vê (SC-3600) — e, onde o exercício do roteiro muda o
grupo, pratica o passo e lê de novo: o roteiro promete o depois, e o caso o confere.
"""

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.processos.models import Edital
from processo_seletivo.treinamento import catalogo
from processo_seletivo.treinamento import construcao as k
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.treinamento import carregar, retomar, verificar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

PAPEIS = {
    "presidência": (k.PRESIDENCIA, []),
    "avaliação": (k.AVALIACAO_1, []),
    "Elaborador": (k.ELABORACAO, ["elaborador"]),
    "Publicador": (k.PUBLICACAO, ["publicador"]),
    "Julgador": (k.JULGAMENTO, ["julgador"]),
}
GRUPOS = ("requerem", "se_preciso", "impedidas", "aguardando_prazo")
CONGELAR = "Congelar a relação"
PRELIMINAR = f"Publicar o resultado preliminar de {k.NOME_DA_VERIFICACAO}"
DEFINITIVO = f"Publicar o resultado definitivo de {k.NOME_DA_VERIFICACAO}"


@pytest.fixture
def cenario(treinamento):
    treinamento.INTERFACE_SELETOR_IDENTIDADE = True

    def montar(codigo):
        saida = carregar(codigo, autoridade=str(AUTORIDADE_DA_SUITE))
        assert f"{codigo}  CRIADO" in saida, saida
        # CEN-1: cada cenário novo nasce como a ficha o descreve, pelos comandos de sempre.
        assert f"{codigo}  INTACTO" in verificar(codigo)
        manifesto = CenarioDeTreinamento.objects.get(codigo=codigo)
        return manifesto, Edital.objects.get(processo=manifesto.processo)

    return montar


def minhas(client, papel):
    identificar(client, *PAPEIS[papel])
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200, papel
    return resposta.context["atividades"], resposta.content.decode()


ANCORAS = ("requerem", "se_preciso", "impedidas", "aguardando")


def secao(texto, ancora):
    """O HTML de um grupo da página, da âncora dele até a do grupo seguinte; vazio sem o grupo."""
    if f'id="{ancora}"' not in texto:
        return ""
    resto = texto.split(f'id="{ancora}"', 1)[1]
    fins = [resto.find(f'id="{outra}"') for outra in ANCORAS if outra != ancora]
    return resto[: min([fim for fim in fins if fim >= 0], default=len(resto))]


def onde(atividades, ato, edital):
    """`{grupo: [linha]}` das linhas deste ato neste Edital, em cada grupo da página."""
    return {
        nome: linhas
        for nome in GRUPOS
        if (
            linhas := [
                linha
                for grupo in getattr(atividades, nome)
                for linha in grupo.linhas
                if grupo.ato == ato and linha.edital.id == edital.id
            ]
        )
    }


def centro(client, edital, papel):
    identificar(client, *PAPEIS[papel])
    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))
    assert resposta.status_code == 200, papel
    return resposta.context["centro"], resposta.content.decode()


# ---------------------------------------------------------------------------------------------
# C21 — sorteio impedido pela data da extração
# ---------------------------------------------------------------------------------------------


def test_c21(client, cenario):
    manifesto, edital = cenario("C21")
    c21_a_presidencia_le_em_impedidas_quem_resolve(client, edital)
    c21_quem_nao_conduz_nao_ve_a_linha(client, edital)
    c21_o_centro_diz_o_mesmo_e_leva_a_retificar(client, edital)
    c21_retificada_a_extracao_congelar_passa_a_requerem(client, manifesto, edital)


def c21_a_presidencia_le_em_impedidas_quem_resolve(client, edital):
    """FR-9818, linha 41: impedida, com a razão e "resolve quem elabora Retificações"."""
    atividades, texto = minhas(client, "presidência")
    achado = onde(atividades, CONGELAR, edital)
    assert set(achado) == {"impedidas"}, achado
    [linha] = achado["impedidas"]
    assert linha.bases == (at.PRESIDENCIA,)
    assert linha.providencia.situacao == a.IMPEDIDO
    assert linha.providencia.texto_de_quem_resolve == "Quem elabora Retificações"
    assert "congelar hoje condenaria o sorteio" in linha.providencia.razao
    impedidas = secao(texto, "impedidas")
    assert CONGELAR in impedidas
    assert "resolve <strong>quem elabora retificações</strong>" in impedidas
    assert "o GPS não identifica quem resolve" not in impedidas
    # O congelamento é aceito (102, FR-2659): aviso, e não impedimento.
    assert "Pedem atenção" in impedidas and "</span> Atenção</span>" in impedidas
    assert "Impedida" not in impedidas


def c21_quem_nao_conduz_nao_ve_a_linha(client, edital):
    """SC-3600: nem o Elaborador, que resolve pelo Centro (decisão de 18/12 da 196)."""
    for papel in ("avaliação", "Elaborador", "Publicador", "Julgador"):
        atividades, _ = minhas(client, papel)
        assert onde(atividades, CONGELAR, edital) == {}, papel


def c21_o_centro_diz_o_mesmo_e_leva_a_retificar(client, edital):
    for papel in ("presidência", "Elaborador"):
        painel, texto = centro(client, edital, papel)
        [item] = [i for i in painel.impedidas if i.p.ato == CONGELAR]
        assert item.p.texto_de_quem_resolve == "Quem elabora Retificações", papel
        assert "<strong>Quem resolve:</strong> quem elabora Retificações" in texto, papel
        # A saída é de quem retifica: o link vai a ele, e não a quem só conduz (D-008 da 196).
        assert bool(item.p.url_da_saida) == (papel == "Elaborador"), papel


def c21_retificada_a_extracao_congelar_passa_a_requerem(client, manifesto, edital):
    """O exercício do roteiro: o Elaborador retifica a extração, e o impedimento cai."""
    montagem = retomar(manifesto, autoridade=str(AUTORIDADE_DA_SUITE))
    montagem.retificar(
        [
            {
                "targetPath": "/drawMethod/occurrenceAt",
                "operation": "REPLACE",
                "newValue": catalogo.extracao_do_c21(timezone.now(), 2),
            }
        ],
        "Extração retificada para dia posterior ao congelamento (teste).",
        "teste-retificar-extracao",
    )
    atividades, _ = minhas(client, "presidência")
    achado = onde(atividades, CONGELAR, edital)
    assert set(achado) == {"requerem"}, achado
    assert achado["requerem"][0].providencia.url


# ---------------------------------------------------------------------------------------------
# C22 — resultado da verificação a publicar
# ---------------------------------------------------------------------------------------------


def test_c22(client, cenario):
    _, edital = cenario("C22")
    c22_o_publicador_tem_a_preliminar_em_requerem(client, edital)
    c22_quem_nao_publica_nao_tem_a_acao(client, edital)
    c22_publicada_a_preliminar_o_definitivo_aguarda(client, edital)


def c22_o_publicador_tem_a_preliminar_em_requerem(client, edital):
    """FR-9814, linha 38: a ação do Publicador, com a data que o Cronograma marcou."""
    atividades, texto = minhas(client, "Publicador")
    achado = onde(atividades, PRELIMINAR, edital)
    assert set(achado) == {"requerem"}, achado
    [linha] = achado["requerem"]
    assert linha.bases == (at.PUBLICADOR,)
    assert linha.providencia.origem == a.ORIGEM_PUBLICACAO_PROPRIA
    rota = reverse("interface:publicar-resultado-da-etapa", args=[edital.id, _etapa(edital)])
    assert linha.providencia.url == rota
    assert PRELIMINAR in secao(texto, "requerem")


def c22_quem_nao_publica_nao_tem_a_acao(client, edital):
    for papel in ("presidência", "avaliação", "Elaborador", "Julgador"):
        atividades, _ = minhas(client, papel)
        assert "requerem" not in onde(atividades, PRELIMINAR, edital), papel


def c22_publicada_a_preliminar_o_definitivo_aguarda(client, edital):
    """O exercício do roteiro, pela tela: a preliminar sai, e a linha muda de grupo."""
    from processo_seletivo.divulgacao.application import etapas

    etapa_id = _etapa(edital)
    previa = etapas.preparar(edital, etapa_id, etapas.PRELIMINAR, agora=timezone.now())
    identificar(client, *PAPEIS["Publicador"])
    rota = reverse("interface:publicar-resultado-da-etapa", args=[edital.id, etapa_id])
    resposta = client.post(
        rota,
        {
            "autoridade": str(AUTORIDADE_DA_SUITE),
            "natureza": etapas.PRELIMINAR,
            "assinatura": previa.assinatura,
            "chave": "teste-c22-preliminar",
        },
    )
    assert resposta.status_code == 302, resposta.content.decode()[:500]
    c22_a_resposta_fica_na_gestao(client, edital, resposta)
    atividades, _ = minhas(client, "Publicador")
    achado = onde(atividades, DEFINITIVO, edital)
    assert set(achado) == {"aguardando_prazo"}, achado


def c22_a_resposta_fica_na_gestao(client, edital, resposta):
    """198, FR-10000, FR-10011, SC-3800, SC-3801: a confirmação levava ao portal (B4 da auditoria
    de 17/12). Agora fica na gestão, com o documento público como link, o que vem em seguida — o
    definitivo, que espera o prazo de recurso — e a volta ao Edital."""
    assert resposta.url.startswith("/gestao/"), resposta.url
    corpo = client.get(resposta.url).content.decode()
    assert "Resultado preliminar de Verificação da autodeclaração publicado." in corpo
    assert "Ver na página pública" in corpo
    assert "Em seguida, neste Edital:" in corpo
    assert "Publicar o resultado definitivo de Verificação da autodeclaração" in corpo
    centro = reverse("interface:detalhe", args=[edital.id])
    assert f'<a href="{centro}">Voltar ao Centro de Controle do Edital</a>' in corpo
    assert f'<a href="{centro}">Edital {edital.number}/{edital.year}</a>' in corpo
    # Publicado, a tela não oferece a mesma publicação de novo.
    assert "Confirmar publicação" not in corpo


# ---------------------------------------------------------------------------------------------
# C23 — resultado da verificação no prazo de recurso
# ---------------------------------------------------------------------------------------------


def test_c23(client, cenario):
    _, edital = cenario("C23")
    c23_o_publicador_le_disponivel_em(client, edital)
    c23_a_presidencia_ve_a_espera_sem_base(client, edital)
    c23_quem_nao_publica_nem_conduz_nao_ve(client, edital)
    c23_o_centro_do_publicador_diz_que_espera(client, edital)


def _fim_do_recurso(edital):
    from processo_seletivo.divulgacao.application import etapas

    return timezone.localtime(etapas.vigente(edital, _etapa(edital)).recurso_ate)


def c23_o_publicador_le_disponivel_em(client, edital):
    """FR-9832, linha 39: a espera do ato do próprio Publicador, com a data e a origem dela."""
    atividades, texto = minhas(client, "Publicador")
    achado = onde(atividades, DEFINITIVO, edital)
    assert set(achado) == {"aguardando_prazo"}, achado
    [linha] = achado["aguardando_prazo"]
    assert linha.bases == (at.PUBLICADOR,)
    assert linha.providencia.origem == a.ORIGEM_PRAZO_RECURSAL
    fim = _fim_do_recurso(edital)
    assert fim > timezone.now()
    aguardando = secao(texto, "aguardando")
    assert f"disponível em {fim:%d/%m}</strong>" in aguardando
    assert "prazo de recurso aberto pela publicação" in aguardando
    assert DEFINITIVO not in secao(texto, "requerem")


def c23_a_presidencia_ve_a_espera_sem_base(client, edital):
    """A espera do ato de outro papel: na página de quem conduz, sem base e sem "disponível"."""
    atividades, _ = minhas(client, "presidência")
    achado = onde(atividades, DEFINITIVO, edital)
    assert set(achado) == {"aguardando_prazo"}, achado
    assert achado["aguardando_prazo"][0].bases == at.SEM_BASE


def c23_quem_nao_publica_nem_conduz_nao_ve(client, edital):
    for papel in ("avaliação", "Elaborador", "Julgador"):
        atividades, _ = minhas(client, papel)
        assert onde(atividades, DEFINITIVO, edital) == {}, papel


def c23_o_centro_do_publicador_diz_que_espera(client, edital):
    painel, _ = centro(client, edital, "Publicador")
    assert DEFINITIVO in [i.p.ato for i in painel.aguardando]
    assert DEFINITIVO not in [i.p.ato for i in painel.suas]


def _etapa(edital):
    """A Etapa da verificação desta rodada, lida do conteúdo publicado."""
    from processo_seletivo.publicacoes.application.selectors import effective_version

    conteudo = effective_version(edital_id=edital.id).content
    [etapa] = [e for e in conteudo["stages"] if e["name"] == k.NOME_DA_VERIFICACAO]
    return etapa["id"]
