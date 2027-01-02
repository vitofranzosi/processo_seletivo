"""Os dados que o Edital exige: guardados no rascunho, e congelados no envio (278, 280)."""

import re

import pytest
from django.db import IntegrityError, transaction
from django.urls import reverse

from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.domain import fatos
from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao, ValorDeFato
from tests.fixtures.candidato import (
    JOAO,
    MARIA,
    MODALIDADE_AC,
    MODALIDADE_PPP,
    TELEFONE,
    identificar,
    informar,
    pdf,
)
from tests.fixtures.publicacao import retify
from tests.fixtures.selecao import DOCUMENTO_DA_MODALIDADE
from tests.integration.inscricoes.test_fatos_congelados import (
    NASCIMENTO,
    OUTRO,
    PERFIL_DOCENTE,
    declarar_fato,
    pronta,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
CERTOS = {NASCIMENTO: "1990-05-20", OUTRO: "36"}


class Tela:
    """A inscrição pronta, num Edital que exige uma data e um número, e os gestos da pessoa."""

    def __init__(self, client, edital):
        self.client, self.edital = client, edital
        self.inscricao = pronta(edital)

    def _rota(self, nome):
        return reverse(f"portal:{nome}", args=[self.inscricao.id])

    def ler(self, rota):
        return self.client.get(self._rota(rota)).content.decode()

    def guardar(self, fatos, antes=None):
        """O pedido que `guardar.js` faz ao sair do campo."""
        campos = {f"fato-{chave}": valor for chave, valor in fatos.items()}
        campos |= {f"antes-fato-{chave}": valores for chave, valores in (antes or {}).items()}
        return self.client.post(self._rota("guardar-campos"), campos)

    def avancar(self, fatos=None, **campos):
        """ "Revisar inscrição", com a tela inteira."""
        return self.client.post(
            self._rota("inscricao"),
            {
                "telefone": TELEFONE,
                "modalidade": MODALIDADE_AC,
                **{f"fato-{chave}": valor for chave, valor in (fatos or {}).items()},
                **campos,
            },
        )

    def enviar(self, **campos):
        return self.client.post(
            self._rota("revisao"), {"veracidade": "on", "ciencia": "on", **campos}
        )

    @property
    def guardados(self):
        self.inscricao.refresh_from_db()
        return {k: v["valor"] for k, v in self.inscricao.fatos_do_rascunho.items()}

    def campo(self, chave, rota="inscricao"):
        """O valor com que o campo volta à tela."""
        corpo = self.ler(rota)
        return re.search(rf'id="fato-{chave}"[^>]*value="([^"]*)"', corpo).group(1)


@pytest.fixture
def tela(client, api_client, selecao, candidatos_registrados):
    declarar_fato(api_client, selecao, NASCIMENTO, "NASCIMENTO", "DATA", sufixo="data")
    declarar_fato(api_client, selecao, OUTRO, "MESES", "INTEIRO", sufixo="meses")
    identificar(client, MARIA)
    return Tela(client, selecao)


# --- guardar ---


def test_o_que_se_responde_fica_no_rascunho_e_volta_a_tela(tela):
    assert tela.guardar({OUTRO: "36"}).json() == {"guardado": True, "superados": {}}

    assert tela.guardados == {OUTRO: "36"}
    assert tela.campo(OUTRO) == "36", "recarregar a página não perde"
    assert tela.campo(NASCIMENTO) == ""


def test_guardar_um_dado_nao_toca_no_outro_nem_no_telefone(tela):
    tela.guardar(CERTOS)

    tela.guardar({OUTRO: "40"})

    assert tela.guardados == {NASCIMENTO: "1990-05-20", OUTRO: "40"}
    assert Inscricao.objects.get().telefone == TELEFONE


@pytest.mark.parametrize(
    ("digitado", "dito"),
    [
        ({OUTRO: "-5"}, "Confira Dado MESES: o número não pode ser menor que zero."),
        ({OUTRO: "99999999999"}, "Confira Dado MESES: o número é grande demais."),
        ({OUTRO: "3,5"}, "Dado MESES não está na forma que o Edital declarou."),
        ({NASCIMENTO: "0200-01-01"}, "Confira Dado NASCIMENTO: a data precisa ser de 1900"),
    ],
    ids=["negativo", "maior que a coluna", "com vírgula", "ano 200"],
)
def test_o_valor_impossivel_nao_se_guarda_nem_apaga_o_anterior(tela, digitado, dito):
    tela.guardar(CERTOS)

    resposta = tela.guardar(digitado)

    assert resposta.status_code == 422
    assert dito in resposta.json()["motivo"]
    assert tela.guardados == CERTOS

    recusada = tela.avancar({**CERTOS, **digitado})
    corpo = recusada.content.decode()
    (chave, valor), *_ = digitado.items()
    assert recusada.status_code == 200
    assert dito in corpo
    assert f'value="{valor}"' in corpo, "a pessoa corrige o que escreveu, e não redigita"
    assert re.search(rf'id="fato-{chave}"[^>]*aria-invalid="true"', corpo)


def test_duas_abas_a_atrasada_nao_desfaz_a_mais_nova(tela):
    tela.guardar({OUTRO: "36"}, antes={OUTRO: [""]})
    tela.guardar({OUTRO: "40"}, antes={OUTRO: ["36"]})

    atrasada = tela.guardar({OUTRO: "12"}, antes={OUTRO: ["", "36"]})

    assert atrasada.json()["superados"] == {f"fato-{OUTRO}": "40"}
    assert tela.guardados == {OUTRO: "40"}


def test_guardar_um_dado_que_o_edital_ja_trocou_nao_diz_guardado(tela, api_client):
    _trocar_a_pergunta(api_client, tela.edital)

    resposta = tela.guardar({OUTRO: "36"})

    assert resposta.status_code == 409
    assert "Recarregue a página" in resposta.json()["motivo"]
    assert tela.guardados == {}


def test_a_trilha_registra_a_gravacao_sem_o_valor(tela):
    tela.guardar({NASCIMENTO: "1990-05-20"})
    tela.guardar({NASCIMENTO: "1990-05-20"})

    eventos = RegistroAuditoria.objects.filter(aggregate_id=tela.inscricao.pk, operation="GRAVAR")
    assert eventos.count() == 2, "a preparação gravou uma vez, e repetir o mesmo valor não conta"
    assert "1990" not in str(list(eventos.values()))


def test_outra_pessoa_nao_guarda_nem_le(tela, client):
    tela.guardar(CERTOS)
    identificar(client, JOAO)

    assert tela.guardar({OUTRO: "1"}).status_code == 404
    assert tela.guardados == CERTOS


# --- avançar, e o que muda no caminho ---


def test_avancar_sem_javascript_guarda_e_leva_a_revisao(tela):
    resposta = tela.avancar(CERTOS)

    assert resposta["Location"] == reverse("portal:revisao", args=[tela.inscricao.id])
    assert tela.guardados == CERTOS
    revisao = tela.ler("revisao")
    assert "20/05/1990" in revisao and "<dd>36</dd>" in revisao
    assert 'name="fato-' not in revisao, "a revisão confere, e não pergunta"


def test_faltando_um_dado_a_pessoa_cai_no_campo_e_o_resto_fica_guardado(tela):
    resposta = tela.avancar({NASCIMENTO: "1990-05-20", OUTRO: ""})

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "Informe Dado MESES." in corpo
    assert re.search(rf'id="fato-{OUTRO}"[^>]*autofocus', corpo)
    assert tela.guardados == {NASCIMENTO: "1990-05-20"}


def test_limpar_o_campo_e_seguir_apaga(tela):
    tela.guardar(CERTOS)

    tela.avancar({NASCIMENTO: "1990-05-20", OUTRO: ""})

    assert tela.guardados == {NASCIMENTO: "1990-05-20"}


@pytest.mark.parametrize("acao", ["", "guardar"], ids=["revisar", "trocar de modalidade"])
def test_a_aba_antiga_nao_devolve_o_dado_que_outra_corrigiu(tela, acao):
    tela.guardar(CERTOS)
    partida = {f"antes-fato-{chave}": valor for chave, valor in CERTOS.items()}
    tela.guardar({OUTRO: "40"})

    tela.avancar({**CERTOS, NASCIMENTO: "1991-06-21"}, acao=acao, **partida)

    assert tela.guardados == {NASCIMENTO: "1991-06-21", OUTRO: "40"}


def test_trocar_de_modalidade_conserva_os_dados(tela):
    """O formulário vai inteiro, sozinho: o que está certo se guarda, e o vazio não apaga."""
    tela.guardar(CERTOS)

    resposta = tela.avancar(
        {NASCIMENTO: "1991-06-21", OUTRO: ""}, modalidade=MODALIDADE_PPP, acao="guardar"
    )

    assert resposta.status_code == 302
    assert tela.guardados == {NASCIMENTO: "1991-06-21", OUTRO: "36"}
    assert str(tela.inscricao.modality_id) == str(MODALIDADE_PPP)


def test_trocar_de_modalidade_com_um_valor_errado_mostra_o_erro_e_troca(tela):
    resposta = tela.avancar({OUTRO: "-5"}, modalidade=MODALIDADE_PPP, acao="guardar")

    corpo = resposta.content.decode()
    assert "não pode ser menor que zero" in corpo and 'value="-5"' in corpo
    tela.inscricao.refresh_from_db()
    assert str(tela.inscricao.modality_id) == str(MODALIDADE_PPP)


def test_o_descarte_de_documento_leva_os_dados_junto(tela):
    from processo_seletivo.inscricoes.application.rascunho import anexar_documento

    tela.avancar({}, modalidade=MODALIDADE_PPP, acao="guardar")
    tela.inscricao.refresh_from_db()
    anexar_documento(
        identidade=MARIA,
        inscricao=tela.inscricao,
        requirement_id=DOCUMENTO_DA_MODALIDADE,
        arquivo=pdf("auto.pdf"),
    )

    aviso = tela.avancar(CERTOS).content.decode()

    assert "descarta documentos" in aviso
    for chave, valor in CERTOS.items():
        assert f'name="fato-{chave}" value="{valor}"' in aviso
    assert DocumentoSubmetido.objects.filter(requirement_id=DOCUMENTO_DA_MODALIDADE).exists()


# --- a Retificação ---


def _retificar(api_client, edital, *mudancas, suffix):
    retify(api_client, edital, list(mudancas), suffix=suffix)


def _trocar_a_pergunta(api_client, edital):
    base = f"/profiles/id={PERFIL_DOCENTE}/declaredFacts"
    _retificar(
        api_client,
        edital,
        {"targetPath": f"{base}/id={OUTRO}", "operation": "REMOVE"},
        {
            "targetPath": f"{base}/-",
            "operation": "ADD",
            "newValue": {
                "id": "00000000-0000-0000-0000-0000000005a3",
                "code": "MESES",
                "label": "Dado MESES",
                "type": "INTEIRO",
            },
        },
        suffix="troca",
    )


def test_a_retificacao_que_troca_o_dado_conserva_so_o_que_ainda_vale(tela, api_client):
    """O dado novo tem o mesmo código e o mesmo nome, e é outra pergunta: a resposta não migra."""
    tela.guardar(CERTOS)
    _trocar_a_pergunta(api_client, tela.edital)

    assert "Informe Dado MESES." in tela.ler("revisao")
    tela.client.post(
        reverse("portal:revisao", args=[tela.inscricao.id]), {"reconhecer_versao": "1"}
    )

    assert tela.guardados == {NASCIMENTO: "1990-05-20"}
    assert tela.campo(NASCIMENTO) == "1990-05-20"
    assert tela.enviar().status_code == 200
    assert Inscricao.objects.get().status == Inscricao.Status.RASCUNHO


def test_corrigir_so_o_nome_do_dado_conserva_a_resposta(tela, api_client):
    tela.guardar(CERTOS)
    _retificar(
        api_client,
        tela.edital,
        {
            "targetPath": f"/profiles/id={PERFIL_DOCENTE}/declaredFacts/id={OUTRO}/label",
            "operation": "REPLACE",
            "newValue": "Meses de docência",
        },
        suffix="nome",
    )

    corpo = tela.ler("inscricao")
    assert "Meses de docência" in corpo
    assert tela.campo(OUTRO) == "36"


def test_a_pagina_de_antes_da_retificacao_nao_apaga_o_dado_que_nao_mostrava(tela):
    tela.guardar(CERTOS)

    resposta = tela.avancar({NASCIMENTO: "1990-05-20"})

    assert resposta.status_code == 302
    assert tela.guardados == CERTOS


# --- o envio ---


def test_o_envio_congela_o_do_rascunho_e_o_esvazia(tela):
    tela.guardar(CERTOS)

    # O que vier no pedido de envio não conta: quem decide é o rascunho, que a pessoa conferiu.
    tela.enviar(**{f"fato-{OUTRO}": "999"})

    enviada = Inscricao.objects.get()
    assert enviada.status == Inscricao.Status.SUBMETIDA
    valores = {str(v.fato_id): v.valor_data or v.valor_inteiro for v in ValorDeFato.objects.all()}
    assert valores[OUTRO] == 36
    assert valores[NASCIMENTO].isoformat() == "1990-05-20"
    assert enviada.fatos_do_rascunho == {}
    conferencia = tela.ler("inscricao")
    assert re.search(r"<dt>Dado NASCIMENTO</dt>\s*<dd>20/05/1990</dd>", conferencia)
    assert re.search(r"<dt>Dado MESES</dt>\s*<dd>36</dd>", conferencia)


def test_o_que_mudou_depois_da_revisao_nao_congela_sem_ser_lido(tela):
    """Outra aba corrige um dado com a revisão aberta: a declaração era sobre o valor de antes."""

    def conferido():
        return re.search(r'name="conferido" value="([^"]+)"', tela.ler("revisao")).group(1)

    tela.guardar(CERTOS)
    de_antes = conferido()
    tela.guardar({OUTRO: "3"})

    recusada = tela.enviar(conferido=de_antes).content.decode()

    assert "Confira de novo antes de enviar." in recusada
    assert "<dd>3</dd>" in recusada
    assert not re.search(r'id="veracidade"[^>]*checked', recusada)
    assert re.search(r'id="ciencia"[^>]*checked', " ".join(recusada.split()))
    assert not ValorDeFato.objects.exists()
    assert TentativaNaoConcluida.objects.latest("pk").motivo == "review_outdated"
    assert tela.enviar(conferido=conferido()).status_code == 302


def test_a_data_do_cadastro_tambem_e_conferida(tela):
    from processo_seletivo.identidade.models import CandidateIdentity

    tela.guardar(CERTOS)
    marca = re.search(r'name="conferido" value="([^"]+)"', tela.ler("revisao")).group(1)
    CandidateIdentity.objects.filter(subject=MARIA.subject).update(data_nascimento="1981-02-03")

    assert "Confira de novo" in tela.enviar(conferido=marca).content.decode()


def test_sem_o_dado_o_envio_e_recusado_registrado_e_nada_congela(tela):
    tela.guardar({NASCIMENTO: "1990-05-20"})

    resposta = tela.enviar()

    assert "Informe Dado MESES." in resposta.content.decode()
    assert not ValorDeFato.objects.exists()
    assert TentativaNaoConcluida.objects.latest("pk").motivo == "declared_fact_required"


def test_o_envio_confere_de_novo_o_que_esta_guardado(tela):
    """Um valor que entrou por outro caminho não congela só por já estar no rascunho."""
    Inscricao.objects.filter(pk=tela.inscricao.pk).update(
        fatos_do_rascunho={
            NASCIMENTO: {"tipo": "DATA", "valor": "1990-05-20"},
            OUTRO: {"tipo": "INTEIRO", "valor": "-5"},
        }
    )

    assert "não pode ser menor que zero" in tela.enviar().content.decode()
    assert not ValorDeFato.objects.exists()


def test_o_banco_recusa_dado_de_rascunho_numa_enviada(tela):
    from tests.fixtures.comissao import sem_imutabilidade_da_enviada

    informar(tela.inscricao, CERTOS, identidade=MARIA)
    tela.enviar()

    with sem_imutabilidade_da_enviada(), pytest.raises(IntegrityError), transaction.atomic():
        Inscricao.objects.update(fatos_do_rascunho={OUTRO: {"tipo": "INTEIRO", "valor": "1"}})


@pytest.mark.parametrize(
    "extremo",
    [{OUTRO: "0"}, {OUTRO: str(fatos.MAIOR_INTEIRO)}, {NASCIMENTO: "1900-01-01"}],
    ids=["zero", "o maior da coluna", "a primeira data"],
)
def test_os_extremos_valem(tela, extremo):
    tela.guardar({**CERTOS, **extremo})

    assert tela.enviar().status_code == 302


def test_a_data_futura_passa(tela):
    """O dado pode ser o de algo que ainda vai acontecer: recusá-la é regra de Edital."""
    assert tela.guardar({NASCIMENTO: "2040-01-01"}).status_code == 200


def test_a_pagina_diz_os_limites_de_cada_campo(tela):
    corpo = " ".join(tela.ler("inscricao").split())

    assert 'min="0" max="2147483647"' in corpo
    assert 'min="1900-01-01" max="9999-12-31"' in corpo


def test_sem_dado_exigido_a_conferencia_nao_fala_deles(client, selecao, candidatos_registrados):
    inscricao = pronta(selecao)
    identificar(client, MARIA)
    client.post(
        reverse("portal:revisao", args=[inscricao.id]), {"veracidade": "on", "ciencia": "on"}
    )

    corpo = client.get(reverse("portal:inscricao", args=[inscricao.id])).content.decode()
    assert "Inscrição enviada" in corpo
    assert "Dados exigidos pelo Edital" not in corpo


def test_o_dado_em_meses_ajuda_a_converter(tela, api_client):
    assert "Dois anos e meio são 30. Se não tiver, escreva 0." in tela.ler("inscricao")


def test_o_apoio_ve_que_falta_e_nao_ve_o_valor(tela):
    """O cartão do atendimento, pela mesma leitura que a revisão faz (236, 280)."""
    from processo_seletivo.apoio.application.cartao import _dados_que_faltam

    tela.guardar({NASCIMENTO: "1990-05-20"})
    tela.inscricao.refresh_from_db()
    conteudo = tela.edital.versoes_consolidadas.latest("materialized_at").content

    faltam = _dados_que_faltam(tela.inscricao, conteudo, falta_o_telefone=False)

    assert ("Dado MESES", "Falta informar.") in faltam
    assert "1990" not in str(faltam)
