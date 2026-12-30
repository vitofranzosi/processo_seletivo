"""As páginas da experimentação, contra o serviço simulado (253)."""
# ruff: noqa: F811 — as fixtures vêm de outros módulos, e o pytest as pede pelo nome.

import json
import re

import pytest
from django.urls import reverse

from processo_seletivo.duvidas.models import Experimento
from processo_seletivo.ia.models import ConferenciaDoServico
from processo_seletivo.seguranca.acessos import (
    ADMINISTRADOR_INSTITUCIONAL,
    ESCOPO_INSTITUCIONAL,
)
from tests.fixtures.corpus import publicar_do_corpus
from tests.fixtures.ia_configurada import conferir, configurar
from tests.fixtures.servico_de_ia import litellm  # noqa: F401
from tests.integration.duvidas.test_experimentar import FORA, INVENTADA
from tests.integration.ia.conftest import ator, cofre_do_caso  # noqa: F401
from tests.interface.conftest import identificar
from tests.interface.test_habilitacao_do_assistente import (  # noqa: F401
    PAGINA,
    administradora,
    provedor,
)
from tests.seguranca.apoio import entrar, pessoa, vincular

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("cofre_do_caso"),
]
INICIO = reverse("interface:experimentar")
COMPATIBILIDADE = reverse("interface:experimentar-compatibilidade")


def _texto(resposta):
    return " ".join(resposta.content.decode().split())


@pytest.fixture
def cenario(litellm, ator, api_client, settings):
    settings.ASSISTENTE_PILOTO = settings.ASSISTENTE_NA_PAGINA_DO_EDITAL = False
    edital, _ = publicar_do_corpus(api_client, "91", chave="tela-253")
    litellm.modelos["conversa-14b"] = {"mode": "chat", "max_input_tokens": 32768, "id": "inst-a"}
    em_uso = configurar(ator, litellm)
    outra = conferir(ator, litellm, modelo="conversa-14b", chave=em_uso.chave)
    litellm.texto = FORA
    litellm.pedidos.clear()
    litellm.edital, litellm.outro = edital, str(outra.pk)
    return litellm


def _comecar(cliente, cenario, modelo="em-uso"):
    feito = cliente.post(
        INICIO, {"edital": str(cenario.edital.pk), "versao": "vigente", "modelo": modelo}
    )
    assert feito.status_code == 302, _texto(feito)[:400]
    return feito.url


def _perguntar(cliente, conversa, pergunta="Quantas vagas?"):
    feito = cliente.post(f"{conversa}/perguntar", {"pergunta": pergunta})
    assert feito.status_code == 302
    return feito.url


def test_escolher_diz_se_cabe_sem_chamar_o_modelo(administradora, cenario):
    pagina = _texto(administradora.get(INICIO))
    assert "O Edital cabe inteiro neste modelo." in pagina
    assert "conversa-27b, em uso" in pagina and "conversa-14b, conferido" in pagina
    outro = _texto(administradora.get(INICIO, {"modelo": cenario.outro}))
    assert "O que a equipe e os Editais habilitados usam não muda." in outro
    assert "Cabe" in _texto(administradora.get(COMPATIBILIDADE))
    assert cenario.pedidos == []


def test_a_mostrada_avisa_que_pode_estar_errada(administradora, cenario):
    conversa = _comecar(administradora, cenario)
    pagina = _texto(administradora.get(_perguntar(administradora, conversa)))
    assert "Seria mostrada ao candidato" in pagina
    assert "pode estar errada" in pagina
    pilula = re.search(r'<span class="situacao d-([\w-]+)">Seria mostrada', pagina)[1]
    assert pilula != "operacional", "a cor de certo diria o que o GPS não sabe"
    # O painel é o do candidato, com a resposta que ele leria.
    assert 'class="pd-painel pd-embutido"' in pagina
    assert "Só respondo sobre este Edital." in pagina


def test_a_barrada_mostra_o_texto_so_na_analise(administradora, cenario):
    cenario.texto = INVENTADA
    conversa = _comecar(administradora, cenario)
    html = administradora.get(_perguntar(administradora, conversa)).content.decode()
    painel, analise = html.split('id="analise"')
    assert "Não foi possível confirmar uma resposta" in painel
    assert "77 dias" not in painel
    assert "Barrada pelo GPS" in analise and "O prazo é de 77 dias." in analise
    assert "O valor “77” não está nos trechos" in analise
    assert "o candidato não vê" in analise


def test_repetir_abre_outra_conversa_e_as_duas_se_acham(administradora, cenario):
    conversa = _comecar(administradora, cenario)
    primeira = _perguntar(administradora, conversa)
    assert "Repetir a pergunta" in _texto(administradora.get(primeira))
    cenario.pedidos.clear()
    feito = administradora.post(f"{conversa}/trocas/1/repetir", {"modelo": cenario.outro})
    assert feito.status_code == 302 and conversa not in feito.url
    assert len(cenario.conversas) == 1
    nova = _texto(administradora.get(feito.url))
    assert "com o conversa-14b" in nova
    assert "conversa-27b" in nova and conversa in nova
    assert "conversa-14b" in _texto(administradora.get(primeira))
    assert _texto(administradora.get(INICIO)).count("Repetida em outro modelo") == 1


def test_o_historico_retoma_e_apaga(administradora, cenario):
    conversa = _comecar(administradora, cenario)
    # Começada e sem pergunta, não aparece.
    assert "Nenhuma conversa nos últimos 30 dias." in _texto(administradora.get(INICIO))
    _perguntar(administradora, conversa, "Quem pode concorrer?")
    lista = _texto(administradora.get(INICIO))
    assert "Quem pode concorrer?" in lista and conversa in lista
    _perguntar(administradora, conversa, "E depois?")
    assert "e mais 1" in _texto(administradora.get(INICIO))
    administradora.post(f"{conversa}/apagar")
    assert not Experimento.objects.exists()
    assert administradora.get(conversa).status_code == 404


def test_a_sugestao_responde_sem_o_modelo_e_nao_se_repete(administradora, cenario):
    conversa = _comecar(administradora, cenario)
    feito = administradora.post(f"{conversa}/sugestao", {"sugestao": "P-01"})
    pagina = _texto(administradora.get(feito.url))
    assert "Resposta pronta, sem o modelo" in pagina
    assert "Repetir a pergunta" not in pagina
    assert cenario.conversas == []


def test_o_modelo_que_saiu_deixa_a_conversa_para_leitura(administradora, cenario):
    conversa = _comecar(administradora, cenario, modelo=cenario.outro)
    _perguntar(administradora, conversa)
    ConferenciaDoServico.objects.filter(pk=cenario.outro).update(estado="MUDOU")
    pagina = _texto(administradora.get(conversa))
    assert "fica só para leitura" in pagina
    assert 'id="pd-botao-enviar"' not in pagina
    recusada = administradora.post(f"{conversa}/perguntar", {"pergunta": "Oi"})
    assert recusada.status_code == 409


def test_a_conversa_de_outra_pessoa_e_inexistente_em_toda_rota(
    administradora, client, cenario, provedor
):
    from django.test import Client

    conversa = _comecar(administradora, cenario)
    _perguntar(administradora, conversa)
    vincular(pessoa("rui", nome="Rui"), ESCOPO_INSTITUCIONAL, ADMINISTRADOR_INSTITUCIONAL)
    outro = Client()
    assert entrar(outro, "rui", nome="Rui").status_code == 302
    assert outro.get(conversa).status_code == 404
    for rota in ("perguntar", "sugestao", "nova", "apagar", "trocas/1/repetir"):
        assert outro.post(f"{conversa}/{rota}", {"modelo": "em-uso"}).status_code == 404, rota
    assert conversa not in _texto(outro.get(INICIO))
    assert Experimento.objects.count() == 1


def test_a_demonstracao_nao_chega(client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "ana.gestora", ["gestor", "participante-piloto-assistente"])
    assert {client.get(rota).status_code for rota in (INICIO, COMPATIBILIDADE)} == {403}


def test_edital_forjado_e_404_e_o_grande_nao_comeca(administradora, cenario, api_client):
    forjado = {"edital": "nao-e-uuid", "versao": "vigente", "modelo": "em-uso"}
    assert administradora.post(INICIO, forjado).status_code == 404
    grande, _ = publicar_do_corpus(api_client, "92", chave="tela-253-92")
    dados = {"edital": str(grande.pk), "versao": "vigente", "modelo": "em-uso"}
    pagina = _texto(administradora.get(INICIO, dados))
    assert "não cabe inteiro neste modelo" in pagina
    assert "Nenhum dos modelos conferidos lê o bastante" in pagina
    assert "Começar a conversa" not in pagina
    assert administradora.post(INICIO, dados).status_code == 409
    assert "Não cabe" in _texto(administradora.get(COMPATIBILIDADE))


def test_a_pagina_do_assistente_oferece_experimentar_antes_de_habilitar(administradora, cenario):
    veredito = re.search(
        r'<div class="veredito.*?</div>', administradora.get(PAGINA).content.decode(), re.S
    )
    assert INICIO in veredito[0]


def test_resposta_ilegivel_nao_quebra_a_pagina(administradora, cenario):
    for texto in ("não é json", json.dumps({"tipo": "RESPONDIDA", "trechos": []})):
        cenario.texto = texto
        pagina = _texto(
            administradora.get(_perguntar(administradora, _comecar(administradora, cenario)))
        )
        assert "Barrada pelo GPS" in pagina and "formato exigido" in pagina


def test_sem_trecho_a_analise_nao_diz_que_ha_o_que_comparar(administradora, cenario):
    """ "O Edital não informa" sem fonte passa na conferência, e é onde o modelo mais engana."""
    cenario.texto = json.dumps(
        {
            "tipo": "NAO_INFORMA",
            "trechos": [{"natureza": "explicacao", "texto": "O Edital não informa.", "fontes": []}],
        }
    )
    pagina = _texto(
        administradora.get(_perguntar(administradora, _comecar(administradora, cenario)))
    )
    assert "Seria mostrada ao candidato" in pagina
    assert "O modelo não apontou trecho nenhum" in pagina
    assert "aponta para trechos deste Edital" not in pagina


def test_o_edital_nunca_publicado_responde_como_o_inexistente(administradora, cenario, api_client):
    """O administrador não alcança a unidade: o rascunho, para ele, não existe (112)."""
    from tests.authorization.test_leitura_do_nao_publicado import _criar

    rascunho = _criar(api_client, "7753", "Sigiloso da 253")
    dados = {"edital": str(rascunho.pk), "versao": "vigente", "modelo": "em-uso"}
    assert administradora.post(INICIO, dados).status_code == 404
    for pagina in (administradora.get(INICIO, dados), administradora.get(COMPATIBILIDADE)):
        assert "Sigiloso da 253" not in _texto(pagina)
        assert str(rascunho.pk) not in _texto(pagina)


def test_o_convite_a_experimentar_so_aparece_quando_leva_a_este_modelo(administradora, cenario):
    """O modelo em uso já se experimenta como está; conferi-lo de novo não o põe na lista."""
    convite = "Experimente este modelo"
    da_vez = ConferenciaDoServico.objects.get(modelo="conversa-27b")
    endereco = "interface:servico-de-ia-conferencia"
    assert convite not in _texto(administradora.get(reverse(endereco, args=[da_vez.pk])))
    assert convite in _texto(administradora.get(reverse(endereco, args=[cenario.outro])))
