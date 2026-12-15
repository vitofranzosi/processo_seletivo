import re
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from django.db.models import F
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.models import Aviso
from processo_seletivo.coincidencias.application import decisao, instrucao
from processo_seletivo.coincidencias.application.avisos import SOLICITACAO, preparar
from processo_seletivo.coincidencias.interface import views as coincidencias_views
from processo_seletivo.coincidencias.interface.forms import DecisaoForm, ManifestacaoForm
from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    ConsultaCadastral,
    DecisaoDeCpfCoincidente,
    ManifestacaoDoCaso,
    SolicitacaoDeEvidencia,
)
from tests.builders.coincidencias import acrescentar_inscricao, conclusao_da_outra
from tests.conftest import ator_institucional
from tests.fixtures.candidato import pdf
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao


def _outra_no_formulario(indice):
    """A outra pessoa do caso no formulário da decisão: a última, porque enviou depois de todas."""
    return {
        f"grupo_{indice}": 99,
        f"situacao_{indice}": ConclusaoDaIdentidade.SituacaoDoCpf.INFORMADO_INCORRETAMENTE,
        f"compatibilidade_{indice}": Compatibilidade.INCOMPATIVEL,
    }


@pytest.fixture
def gestor(client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "bruno.gestor", ["gestor"])
    return client


def _url(cenario):
    caso = cenario.caso
    return reverse(
        "interface:coincidencias-detalhe",
        args=[caso.edital.processo_id, caso.edital_id, caso.id],
    )


def test_detalhe_registra_consulta_manual_sem_a_tratar_como_identidade(
    gestor, caso_de_cpf_da_maria
):
    resposta = gestor.post(
        _url(caso_de_cpf_da_maria),
        {
            "acao": "consulta",
            "resultado": ConsultaCadastral.Resultado.REGULAR,
            "referencia_de_autenticidade": "controle-publico-123",
            "comprovante": pdf("receita.pdf"),
        },
    )

    assert resposta.status_code == 302
    consulta = ConsultaCadastral.objects.get()
    assert consulta.resultado == ConsultaCadastral.Resultado.REGULAR
    corpo = gestor.get(_url(caso_de_cpf_da_maria)).content.decode()
    assert "não comprova controle do e-mail" in corpo


def test_detalhe_apresenta_perfil_e_identidade_sem_uuid_ou_homonimo_ambiguo(
    gestor, caso_de_cpf_da_maria
):
    inscricao = caso_de_cpf_da_maria.inscricao

    corpo = gestor.get(_url(caso_de_cpf_da_maria)).content.decode()

    assert str(inscricao.profile_id) not in corpo
    assert "DOC-INFO — Professor de Informática" in corpo
    rotulo = f"{inscricao.nome} — {inscricao.protocolo}"
    assert ManifestacaoForm(identidades=[inscricao]).fields["identidade"].choices == [
        (inscricao.identity_subject, rotulo)
    ]
    assert DecisaoForm(identidades=[inscricao]).fields["grupo_0"].label.endswith(rotulo)
    assert DecisaoForm(identidades=[inscricao]).fields["compatibilidade_0"].label.endswith(rotulo)


def test_detalhe_exibe_documento_reaproveitado_e_permite_marca_lo_na_decisao(
    gestor, caso_de_cpf_da_maria, monkeypatch
):
    inscricao = caso_de_cpf_da_maria.inscricao
    requisito = inscricao.versao_aceita.content["documentRequirements"][0]
    documento = SimpleNamespace(
        id=uuid4(),
        inscricao=inscricao,
        requirement_id=requisito["id"],
        uploaded_at=timezone.now(),
        content_hash="a" * 64,
    )
    monkeypatch.setattr(
        "processo_seletivo.coincidencias.interface.views.documentos_reaproveitaveis_do_universo",
        lambda **_kwargs: (documento,),
    )

    corpo = gestor.get(_url(caso_de_cpf_da_maria)).content.decode()

    assert "Documentos reaproveitados da inscrição" in corpo
    assert requisito["name"] in corpo
    assert f'name="documento" value="{documento.id}"' in corpo
    assert f"/inscricao/{documento.id}/?baixar=1" in corpo
    assert "Baixar arquivo para conferência" in corpo


def test_previa_preserva_e_assina_evidencia_marcada_e_apresenta_rotulos(
    gestor, caso_de_cpf_da_maria, monkeypatch
):
    inscricao = caso_de_cpf_da_maria.inscricao
    requisito = inscricao.versao_aceita.content["documentRequirements"][0]
    documento = SimpleNamespace(
        id=uuid4(),
        inscricao=inscricao,
        requirement_id=requisito["id"],
        uploaded_at=timezone.now(),
        content_hash="a" * 64,
    )
    monkeypatch.setattr(
        "processo_seletivo.coincidencias.interface.views.documentos_reaproveitaveis_do_universo",
        lambda **_kwargs: (documento,),
    )

    resposta = gestor.post(
        _url(caso_de_cpf_da_maria),
        {
            "acao": "previa",
            "fundamentacao": "Documentos conferidos no cenário sintético.",
            "grupo_0": 1,
            "situacao_0": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_0": Compatibilidade.COMPATIVEL,
            "observacao_0": "Identidade conferida.",
            **_outra_no_formulario(1),
            "documento": str(documento.id),
        },
    )
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert f'name="documento" value="{documento.id}" checked' in corpo
    assert "Efetiva" in corpo
    assert ">EFETIVA<" not in corpo


def test_previa_preserva_a_identidade_dos_campos_quando_a_consulta_muda_de_ordem(
    gestor, caso_de_cpf_da_maria, monkeypatch
):
    cenario = caso_de_cpf_da_maria
    primeira = cenario.inscricao
    segunda = acrescentar_inscricao(cenario)
    carregar_caso = coincidencias_views.selectors.caso_para_ator

    def carregar_com_ordem_fisica_invertida(**kwargs):
        caso = carregar_caso(**kwargs)
        caso.inscricoes_do_universo.reverse()
        return caso

    monkeypatch.setattr(
        coincidencias_views.selectors,
        "caso_para_ator",
        carregar_com_ordem_fisica_invertida,
    )

    resposta = gestor.post(
        _url(cenario),
        {
            "acao": "previa",
            "fundamentacao": "Cada conclusÃ£o deve permanecer ligada ao seu protocolo.",
            "grupo_0": 1,
            "situacao_0": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_0": Compatibilidade.COMPATIVEL,
            "observacao_0": "Primeira identidade.",
            "grupo_1": 2,
            "situacao_1": ConclusaoDaIdentidade.SituacaoDoCpf.CONTESTADO,
            "compatibilidade_1": Compatibilidade.INCOMPATIVEL,
            "observacao_1": "Segunda identidade.",
            **_outra_no_formulario(2),
        },
    )

    assert resposta.status_code == 200
    formulario = resposta.context["decisao_form"]
    assert tuple(item.id for item in formulario.identidades) == (
        primeira.id,
        segunda.id,
        cenario.outra.id,
    )
    assert formulario["observacao_0"].value() == "Primeira identidade."
    assert formulario["compatibilidade_0"].value() == Compatibilidade.COMPATIVEL
    assert formulario["observacao_1"].value() == "Segunda identidade."
    assert formulario["compatibilidade_1"].value() == Compatibilidade.INCOMPATIVEL


def test_previa_obsoleta_oferece_reabrir_o_proprio_caso(gestor, caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    dados = {
        "acao": "previa",
        "fundamentacao": "Documentos conferidos no cenário sintético.",
        "grupo_0": 1,
        "situacao_0": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
        "compatibilidade_0": Compatibilidade.COMPATIVEL,
        "observacao_0": "Identidade conferida.",
        **_outra_no_formulario(1),
    }
    previa = gestor.post(_url(cenario), dados)

    def valor(nome):
        return previa.context["decisao_form"][nome].value()

    cenario.caso.__class__.objects.filter(pk=cenario.caso.pk).update(revisao=F("revisao") + 1)
    resposta = gestor.post(
        _url(cenario),
        {
            **dados,
            "acao": "confirmar",
            "revisao_do_caso": valor("revisao_do_caso"),
            "assinatura": valor("assinatura"),
            "versao_id": valor("versao_id"),
        },
    )
    corpo = resposta.content.decode()

    assert resposta.status_code == 412
    assert "Nada foi gravado" in corpo
    assert "Reabrir a tela como está gravada" in corpo
    assert f'href="{_url(cenario)}"' in corpo


def test_previa_atual_pode_ser_confirmada_pela_interface(gestor, caso_de_cpf_da_maria):
    cenario = caso_de_cpf_da_maria
    dados = {
        "acao": "previa",
        "fundamentacao": "Documentos conferidos no cenário sintético.",
        "grupo_0": 1,
        "situacao_0": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
        "compatibilidade_0": Compatibilidade.COMPATIVEL,
        "observacao_0": "Identidade conferida.",
        **_outra_no_formulario(1),
    }
    previa = gestor.post(_url(cenario), dados)
    formulario = previa.context["decisao_form"]

    resposta = gestor.post(
        _url(cenario),
        {
            **dados,
            "acao": "confirmar",
            "revisao_do_caso": formulario["revisao_do_caso"].value(),
            "assinatura": formulario["assinatura"].value(),
            "versao_id": formulario["versao_id"].value(),
        },
    )

    assert resposta.status_code == 302
    assert DecisaoDeCpfCoincidente.objects.filter(caso=cenario.caso).count() == 1


@patch(
    "processo_seletivo.coincidencias.interface.views.revisao_app.tempestiva",
    return_value=True,
)
def test_revisao_pela_interface_cria_sucessora_e_preserva_a_originaria(
    _tempestiva, gestor, caso_de_cpf_da_maria
):
    cenario = caso_de_cpf_da_maria
    ator = ator_institucional("bruno.gestor", "comissao:gerir")
    conclusoes = {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
    }
    original = decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=conclusoes),
        fundamentacao="Decisão originária preservada.",
    )
    cenario.caso.refresh_from_db()
    pedido = instrucao.registrar_manifestacao(
        ator=ator,
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo_do_contato="Pedido tempestivo de revisão.",
        recebida_em=timezone.now(),
    )

    detalhe = gestor.get(_url(cenario))
    corpo = detalhe.content.decode()

    assert "Revisão institucional" in corpo
    assert "A decisão original permanecerá íntegra" in corpo
    assert f'name="manifestacao" value="{pedido.id}" checked' in corpo

    dados = {
        "acao": "previa",
        "fundamentacao": "Pedido analisado; a decisão originária fica confirmada.",
        "grupo_0": 1,
        "situacao_0": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
        "compatibilidade_0": Compatibilidade.COMPATIVEL,
        "observacao_0": "Identidade conferida.",
        **_outra_no_formulario(1),
        "manifestacao": str(pedido.id),
    }
    previa = gestor.post(_url(cenario), dados)
    formulario = previa.context["decisao_form"]

    assert previa.status_code == 200
    assert "Confirmar revisão" in previa.content.decode()

    resposta = gestor.post(
        _url(cenario),
        {
            **dados,
            "acao": "confirmar",
            "revisao_do_caso": formulario["revisao_do_caso"].value(),
            "assinatura": formulario["assinatura"].value(),
            "versao_id": formulario["versao_id"].value(),
        },
    )

    assert resposta.status_code == 302
    original.refresh_from_db()
    sucessora = original.sucessora
    assert sucessora.natureza == DecisaoDeCpfCoincidente.Natureza.REVISAO
    assert sucessora.evidencias_consideradas.filter(manifestacao=pedido).exists()
    assert original.fundamentacao == "Decisão originária preservada."
    assert DecisaoDeCpfCoincidente.objects.filter(caso=cenario.caso).count() == 2


def test_registra_manifestacao_recebida_pelo_canal_institucional(gestor, caso_de_cpf_da_maria):
    resposta = gestor.post(
        _url(caso_de_cpf_da_maria),
        {
            "acao": "manifestacao",
            "identidade": caso_de_cpf_da_maria.inscricao.identity_subject,
            "natureza": ManifestacaoDoCaso.Natureza.INSTRUCAO,
            "recebida_em": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
            "resumo": "A pessoa informou que anexará documento complementar.",
        },
    )

    assert resposta.status_code == 302
    assert ManifestacaoDoCaso.objects.filter(caso=caso_de_cpf_da_maria.caso).exists()


def test_solicita_complementacao_sem_substituir_a_solicitacao_anterior(
    gestor, caso_de_cpf_da_maria
):
    resposta = gestor.post(
        _url(caso_de_cpf_da_maria),
        {
            "acao": "complemento",
            "identidade": caso_de_cpf_da_maria.inscricao.identity_subject,
        },
    )

    assert resposta.status_code == 302
    sucessora = SolicitacaoDeEvidencia.objects.get(antecessora=caso_de_cpf_da_maria.solicitacao)
    assert sucessora.motivo == SolicitacaoDeEvidencia.Motivo.COMPLEMENTACAO


def test_falha_visivel_pode_ser_reenviada_com_justificativa(gestor, caso_de_cpf_da_maria, settings):
    settings.AVISOS_JANELA_DE_DESPACHO_HORAS = 1
    aviso = preparar(
        caso=caso_de_cpf_da_maria.caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now() - timedelta(hours=2),
    )

    corpo = gestor.get(_url(caso_de_cpf_da_maria)).content.decode()
    chave = re.search(r'name="chave_idempotencia" value="([^"]+)"', corpo).group(1)
    assert "expirado sem envio" in corpo
    assert "Reenviar aviso" in corpo

    resposta = gestor.post(
        _url(caso_de_cpf_da_maria),
        {
            "acao": "reenviar",
            "aviso": aviso.id,
            "chave_idempotencia": chave,
            "justificativa": "A comissão confirmou a falha antes do novo envio.",
        },
    )

    assert resposta.status_code == 302
    reenvio = Aviso.objects.get(aviso_anterior=aviso)
    assert reenvio.solicitado_por == "bruno.gestor"


def test_ficha_apresenta_comunicacao_e_decisao_com_vocabulario_institucional(
    gestor, caso_de_cpf_da_maria
):
    preparar(
        caso=caso_de_cpf_da_maria.caso,
        evento=SOLICITACAO,
        solicitado_por="sistema:teste",
        solicitado_em=timezone.now(),
    )

    corpo = gestor.get(_url(caso_de_cpf_da_maria)).content.decode()

    assert "Abertura do caso" in corpo
    assert "SOLICITACAO_DE_EVIDENCIA" not in corpo
    assert "Decisão institucional" in corpo
