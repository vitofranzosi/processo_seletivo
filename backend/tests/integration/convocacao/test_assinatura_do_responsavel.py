"""O requerimento assinado pelo responsável, do envio ao aceite (242, Entrega 2).

O que se prende: exigir é do Edital, entregar é da forma de atender, e o aceite não passa por cima.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import documentos as servico
from processo_seletivo.convocacao.application.recebimento import registrar_recebimento
from processo_seletivo.convocacao.application.resposta import resposta_da
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.requerimentos.application import exigencia
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures import responsavel as r

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def aceitar(fx, cenario, chave="aceite"):
    return d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave)


def recusa(ato):
    with pytest.raises(DomainError) as achada:
        ato()
    return achada.value


def leitura(cenario):
    return servico.leitura_da_chamada(cenario.convocacao)


def nomes_pedidos(cenario):
    return [lido.nome for lido in leitura(cenario).pedidos]


def entregar_a_certidao(fx, cenario):
    d.apresentar(cenario.pessoa, cenario.convocacao, d.CERTIDAO, corpo=b"certidao")
    d.conferir(fx.gestor, cenario.convocacao, d.CERTIDAO, "CONFORME", chave="certidao")


def receber(fx, cenario, *, assinou=(), chave="rec", **kwargs):
    return registrar_recebimento(
        actor=fx.gestor,
        convocacao_id=cenario.convocacao.id,
        condicionais_recebidos=[
            str(d.item(cenario.convocacao, r.ASSINATURA).id) for _ in ([1] if assinou else [])
        ],
        idempotency_key=chave,
        correlation_id="teste-242",
        **kwargs,
    )


# --- O envio: quem é menor, e o que se pede -------------------------------------------------------


@pytest.mark.parametrize("idade", [15, 16, 17])
def test_o_menor_nao_envia_sem_responsavel_em_qualquer_edital(fx, idade):
    """FR-14450, FR-14451, SC-7806: também onde a assinatura é dispensada."""
    cenario = r.montar(fx, f"sem-resp-{idade}", exige=False, idade=idade)
    erro = recusa(lambda: r.enviar(cenario.pessoa, idade=idade))
    assert "o nome do responsável legal" in erro.detail
    enviado = r.enviar(cenario.pessoa, idade=idade, **r.RESPONSAVEL)
    assert enviado.menor_no_envio is True
    assert enviado.responsavel_cpf == "39053344705"


def test_do_maior_nada_se_grava(fx):
    """FR-14451: o que chegar por envio montado à mão é descartado."""
    cenario = r.montar(fx, "maior", idade=18)
    enviado = r.enviar(cenario.pessoa, idade=18, **{**r.RESPONSAVEL, "emancipado": "1"})
    assert (enviado.menor_no_envio, enviado.responsavel_nome, enviado.emancipado) == (
        False,
        "",
        False,
    )


def test_trocar_a_data_no_requerimento_nao_dispensa_o_responsavel(fx):
    """EC-3: entre a data do cadastro e a do Requerimento, vale a que indica menoridade."""
    from processo_seletivo.identidade.models import CandidateIdentity

    cenario = r.montar(fx, "divergem", idade=17)
    CandidateIdentity.objects.update_or_create(
        subject=cenario.pessoa.identity_subject,
        defaults={"data_nascimento": r.nascimento(17), "created_at": timezone.now()},
    )
    assert "responsável" in recusa(lambda: r.enviar(cenario.pessoa, idade=25)).detail


def test_o_cpf_do_responsavel_e_conferido_e_nao_e_o_da_propria_pessoa(fx):
    cenario = r.montar(fx, "cpf", idade=17)
    invalido = {**r.RESPONSAVEL, "responsavel_cpf": "111.111.111-11"}
    assert recusa(lambda: r.enviar(cenario.pessoa, **invalido)).campo == "responsavel_cpf"
    proprio = {**r.RESPONSAVEL, "responsavel_cpf": cenario.pessoa.cpf}
    assert recusa(lambda: r.enviar(cenario.pessoa, **proprio)).code == "guardian_is_the_applicant"


def test_antes_dos_dezesseis_nao_se_declara_emancipacao(fx):
    """FR-14470."""
    cenario = r.montar(fx, "emancipa-15", idade=15)
    erro = recusa(lambda: r.enviar(cenario.pessoa, idade=15, **r.EMANCIPACAO))
    assert erro.code == "emancipation_not_admitted"


# --- Pelo GPS -------------------------------------------------------------------------------------


def test_o_menor_assina_envia_a_comissao_confere_e_so_entao_aceita(fx):
    """US3, FR-14460, FR-14461, FR-14463."""
    cenario = r.montar(fx, "gps")
    entregar_a_certidao(fx, cenario)
    # Antes do Requerimento não há o que assinar.
    erro = recusa(lambda: d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA))
    assert erro.code == "guardian_signature_without_request"

    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    assert r.NOME in nomes_pedidos(cenario)
    erro = recusa(lambda: aceitar(fx, cenario))
    assert erro.code == nomes.DOCUMENTOS_NAO_CONFERIDOS and r.NOME in erro.detail
    # A condição já foi respondida: quem confere não a afasta.
    erro = recusa(
        lambda: d.conferir(
            fx.gestor,
            cenario.convocacao,
            r.ASSINATURA,
            nomes.NAO_SE_APLICA_NA_CONFERENCIA,
            chave="nsa",
            motivo="Já tem 18 anos.",
        )
    )
    assert erro.code == nomes.NAO_SE_APLICA_SEM_CONDICAO

    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"assinado")
    assert recusa(lambda: aceitar(fx, cenario)).code == nomes.DOCUMENTOS_NAO_CONFERIDOS
    d.conferir(fx.gestor, cenario.convocacao, r.ASSINATURA, "CONFORME", chave="assinatura")
    aceitar(fx, cenario)


def test_a_assinatura_recusada_volta_com_o_motivo_e_se_corrige(fx):
    """EC-5."""
    cenario = r.montar(fx, "divergente")
    entregar_a_certidao(fx, cenario)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"de outra pessoa")
    d.conferir(
        fx.gestor,
        cenario.convocacao,
        r.ASSINATURA,
        "PENDENTE",
        chave="p1",
        motivo="Assinado por outra pessoa.",
    )
    assert recusa(lambda: aceitar(fx, cenario)).code == nomes.DOCUMENTOS_NAO_CONFERIDOS
    assert leitura(cenario).assinatura.conferencia.motivo == "Assinado por outra pessoa."
    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"da mae")
    d.conferir(fx.gestor, cenario.convocacao, r.ASSINATURA, "CONFORME", chave="c2")
    aceitar(fx, cenario)


def test_atualizar_o_requerimento_pede_outra_assinatura(fx):
    """EC-4, FR-14464: a de antes assinava outra versão, mesmo já conferida."""
    cenario = r.montar(fx, "superada")
    entregar_a_certidao(fx, cenario)
    enviado = r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"v1")
    d.conferir(fx.gestor, cenario.convocacao, r.ASSINATURA, "CONFORME", chave="v1")
    r.atualizar(cenario.pessoa, enviado, bairro="Outro bairro")

    lido = leitura(cenario).assinatura
    assert (lido.estado, lido.assinatura_superada) == (nomes.ITEM_A_APRESENTAR, True)
    assert recusa(lambda: aceitar(fx, cenario)).code == nomes.DOCUMENTOS_NAO_CONFERIDOS
    # E a pessoa consegue mandar outra: o "já conferido" era da anterior.
    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"v2")
    d.conferir(fx.gestor, cenario.convocacao, r.ASSINATURA, "CONFORME", chave="v2")
    aceitar(fx, cenario)


def test_quem_faz_dezoito_continua_devendo_ate_atualizar(fx, monkeypatch):
    """EC-1: vale a idade do dia do envio; atualizado depois dos 18, a pessoa responde por si."""
    cenario = r.montar(fx, "faz-18")
    entregar_a_certidao(fx, cenario)
    amanha = timezone.localdate() + timedelta(days=1)
    nascimento = amanha.replace(year=amanha.year - 18)
    r.nascer(cenario.pessoa, nascimento)
    enviado = r.enviar(
        cenario.pessoa, **{**r.RESPONSAVEL, "data_de_nascimento": nascimento.isoformat()}
    )
    depois = timezone.now() + timedelta(days=2)
    monkeypatch.setattr("django.utils.timezone.now", lambda: depois)

    assert r.NOME in nomes_pedidos(cenario)
    novo = r.atualizar(cenario.pessoa, enviado)
    assert (novo.menor_no_envio, novo.responsavel_nome) == (False, "")
    assert r.NOME not in nomes_pedidos(cenario)
    aceitar(fx, cenario)


def test_o_maior_no_mesmo_edital_nao_encontra_nada_disto(fx):
    """FR-14460, SC-7805: fora do portal, da conferência, das contagens e do bloqueio."""
    cenario = r.montar(fx, "adulto", idade=30)
    # Antes de enviar, pela data do cadastro; depois, pela do Requerimento.
    assert nomes_pedidos(cenario) == ["Certidão de nascimento"]
    r.enviar(cenario.pessoa, idade=30)
    assert nomes_pedidos(cenario) == ["Certidão de nascimento"]
    assert leitura(cenario).contagens["total"] == 1
    assert (
        recusa(lambda: d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA)).status == 404
    )
    assert (
        recusa(
            lambda: d.conferir(
                fx.gestor, cenario.convocacao, r.ASSINATURA, "PENDENTE", chave="x", motivo="Falta."
            )
        ).status
        == 404
    )
    # A lista gravada continua completa: o dispensado não é falta de registro.
    assert resposta_da(cenario.convocacao).situacao != "INDETERMINADA"
    entregar_a_certidao(fx, cenario)
    aceitar(fx, cenario)


# --- Sem a exigência ------------------------------------------------------------------------------


@pytest.mark.parametrize("forma", [a.PELO_PORTAL, a.PESSOALMENTE, a.OUTRO_CANAL])
def test_onde_o_edital_dispensa_o_menor_segue_como_o_adulto(fx, forma):
    """US5, SC-7806, FR-14459."""
    cenario = r.montar(fx, f"dispensa-{forma}", forma=forma, exige=False)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    assert leitura(cenario).assinatura is None
    if forma == a.PELO_PORTAL:
        entregar_a_certidao(fx, cenario)
    aceitar(fx, cenario)


# --- No balcão, e por outro canal -----------------------------------------------------------------


@pytest.mark.parametrize("forma", [a.PESSOALMENTE, a.OUTRO_CANAL])
def test_fora_do_portal_a_assinatura_se_registra_e_segura_o_aceite(fx, forma):
    """US4, FR-14462, FR-14463."""
    cenario = r.montar(fx, f"fora-{forma}", forma=forma)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    erro = recusa(lambda: d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA))
    assert erro.code == nomes.DOCUMENTO_NAO_E_ENVIADO_PELO_PORTAL
    assert recusa(lambda: aceitar(fx, cenario)).code == nomes.DOCUMENTOS_NAO_CONFERIDOS

    if forma == a.PESSOALMENTE:
        # Registrar "tudo" não registra a assinatura.
        receber(fx, cenario)
        assert leitura(cenario).assinatura.estado == nomes.ITEM_A_APRESENTAR
        assert recusa(lambda: aceitar(fx, cenario)).code == nomes.DOCUMENTOS_NAO_CONFERIDOS
    receber(fx, cenario, assinou=True, chave="rec-2")
    lido = leitura(cenario).assinatura
    assert lido.recebido_no_local
    assert (lido.conferencia.conferido_por, lido.conferencia.conferido_em is not None) == (
        fx.gestor.subject,
        True,
    )
    aceitar(fx, cenario)


def test_sem_o_requerimento_nao_se_registra_assinatura(fx):
    cenario = r.montar(fx, "balcao-sem-req", forma=a.PESSOALMENTE)
    assert (
        recusa(lambda: receber(fx, cenario, assinou=True)).code
        == "guardian_signature_without_request"
    )
    receber(fx, cenario, chave="so-os-outros")


def test_por_outro_canal_o_adulto_continua_sem_registro(fx):
    """FR-12062 da `217`: a porta abre só para a assinatura."""
    cenario = r.montar(fx, "oc-adulto", forma=a.OUTRO_CANAL, idade=30)
    r.enviar(cenario.pessoa, idade=30)
    assert recusa(lambda: receber(fx, cenario)).code == nomes.RECEBIMENTO_FORA_DA_ENTREGA_PESSOAL


# --- Emancipação ----------------------------------------------------------------------------------


@pytest.mark.parametrize("forma", [a.PELO_PORTAL, a.PESSOALMENTE])
def test_a_declaracao_de_emancipacao_nao_libera_sozinha(fx, forma):
    """US6, FR-14471: a prova ocupa o lugar da assinatura, com o mesmo bloqueio."""
    cenario = r.montar(fx, f"emancipada-{forma}", forma=forma)
    enviado = r.enviar(cenario.pessoa, **r.EMANCIPACAO)
    assert (enviado.emancipado, enviado.responsavel_nome) == (True, "")
    assert "Prova da emancipação" in nomes_pedidos(cenario)
    if forma == a.PELO_PORTAL:
        entregar_a_certidao(fx, cenario)
    erro = recusa(lambda: aceitar(fx, cenario))
    assert erro.code == nomes.DOCUMENTOS_NAO_CONFERIDOS
    assert "Prova da emancipação" in erro.detail

    if forma == a.PELO_PORTAL:
        d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"casamento")
        d.conferir(fx.gestor, cenario.convocacao, r.ASSINATURA, "CONFORME", chave="prova")
    else:
        receber(fx, cenario, assinou=True)
    aceitar(fx, cenario)


def test_a_prova_recusada_admite_voltar_ao_responsavel(fx):
    """US6, cenário 2."""
    cenario = r.montar(fx, "volta")
    entregar_a_certidao(fx, cenario)
    enviado = r.enviar(cenario.pessoa, **r.EMANCIPACAO)
    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"nao prova")
    d.conferir(
        fx.gestor, cenario.convocacao, r.ASSINATURA, "PENDENTE", chave="np", motivo="Não prova."
    )
    r.atualizar(cenario.pessoa, enviado, **r.RESPONSAVEL)
    assert leitura(cenario).assinatura.nome == r.NOME


# --- O prazo, o lote e a trilha -------------------------------------------------------------------


def test_vencido_o_prazo_a_pessoa_respondeu_e_nada_e_condicional(fx, monkeypatch):
    """EC-7, FR-14463: fora do lote do não atendimento, e sem aceite à espera da assinatura."""
    cenario = r.montar(fx, "vencida")
    entregar_a_certidao(fx, cenario)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    depois = timezone.now() + timedelta(days=6)
    monkeypatch.setattr("django.utils.timezone.now", lambda: depois)
    assert resposta_da(cenario.convocacao).situacao == "ENVIOU"
    assert (
        recusa(lambda: d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA)).code
        == nomes.PRAZO_DA_CONVOCACAO_DECORRIDO
    )
    assert recusa(lambda: aceitar(fx, cenario)).code == nomes.DOCUMENTOS_NAO_CONFERIDOS


def test_a_trilha_diz_quem_registrou_e_nada_do_responsavel(fx):
    """FR-14462 e a LGPD da `242`."""
    cenario = r.montar(fx, "trilha", forma=a.PESSOALMENTE)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    receber(fx, cenario, assinou=True)
    evento = RegistroAuditoria.objects.filter(operation="CONVOCACAO_RECEBER").get()
    assert evento.actor_subject == fx.gestor.subject
    assert str(r.ASSINATURA) in evento.reason
    tudo = " ".join(RegistroAuditoria.objects.values_list("reason", flat=True))
    for dado in ("Helena", "39053344705", "390.533", "98888"):
        assert dado not in tudo


def test_o_enviado_mais_recente_vale_mesmo_com_rascunho_do_legado(fx):
    cenario = r.montar(fx, "legado")
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    assert leitura(cenario).assinatura.requerimento == exigencia.vigente_de(cenario.pessoa)


# --- Outra chamada da mesma pessoa ---------------------------------------------------------------


@pytest.mark.parametrize("atualizou", [False, True])
def test_a_chamada_seguinte_so_aproveita_a_assinatura_que_ainda_vale(fx, atualizou):
    """FR-14464: aproveitada, a de uma versão superada pareceria assinar o envio seguinte."""
    from processo_seletivo.convocacao.models import ApresentacaoDeDocumento

    cenario = r.montar(fx, f"outra-{atualizou}")
    enviado = r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"assinado")
    if atualizou:
        r.atualizar(cenario.pessoa, enviado, bairro="Outro bairro")
    anterior = d.item(cenario.convocacao, r.ASSINATURA)
    assert ApresentacaoDeDocumento.objects.filter(item=anterior).count() == 1
    assert servico._assinatura_ainda_vale(anterior) is not atualizou
    # Nos demais documentos, a regra de aproveitar continua a de sempre.
    assert servico._assinatura_ainda_vale(d.item(cenario.convocacao, d.CERTIDAO))


# --- O setor que formaliza ------------------------------------------------------------------------


@pytest.mark.parametrize(("idade", "situacao"), [(17, "INCLUIDO"), (30, "NAO_SE_APLICA")])
def test_o_setor_recebe_o_assinado_do_menor_e_le_nao_se_aplica_no_maior(fx, idade, situacao):
    """FR-14466: incluído pela presidência, como qualquer documento da convocação."""
    from processo_seletivo.formalizacao.application import conjunto
    from tests.fixtures.formalizacao import definir_documentos

    cenario = r.montar(fx, f"setor-{idade}", idade=idade)
    entregar_a_certidao(fx, cenario)
    menor = idade < 18
    r.enviar(cenario.pessoa, idade=idade, **(r.RESPONSAVEL if menor else {}))
    if menor:
        d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"assinado")
        d.conferir(fx.gestor, cenario.convocacao, r.ASSINATURA, "CONFORME", chave="assinatura")
    aceitar(fx, cenario)
    definicao = definir_documentos(cenario.edital, fx.gestor, [r.ASSINATURA])
    [pessoa] = conjunto.aptos(cenario.edital, definicao=definicao)
    assert [(doc.nome, doc.situacao) for doc in pessoa.documentos] == [(r.NOME, situacao)]


# --- O que a revisão do código achou --------------------------------------------------------------


def test_o_registro_do_balcao_vale_para_o_envio_que_a_tela_mostrou(fx):
    """FR-14464: quem comparou o papel com o envio de antes não dá o de agora por assinado."""
    cenario = r.montar(fx, "duas-telas", forma=a.PESSOALMENTE)
    exibido = r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    vale = r.atualizar(cenario.pessoa, exibido, responsavel_nome="Outra Pessoa")

    erro = recusa(lambda: receber(fx, cenario, assinou=True, envio_conferido=str(exibido.id)))
    assert erro.code == nomes.VERSAO_SUPERADA
    assert leitura(cenario).assinatura.estado == nomes.ITEM_A_APRESENTAR
    receber(fx, cenario, assinou=True, envio_conferido=str(vale.id), chave="de-novo")
    assert leitura(cenario).assinatura.estado == nomes.ITEM_CONFORME


def test_conferir_o_arquivo_de_antes_da_atualizacao_explica_a_recusa(fx):
    cenario = r.montar(fx, "conferir-velho")
    enviado = r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    velha = d.apresentar(cenario.pessoa, cenario.convocacao, r.ASSINATURA, corpo=b"v1").apresentacao
    r.atualizar(cenario.pessoa, enviado, bairro="Outro bairro")

    erro = recusa(
        lambda: servico.conferir(
            actor=fx.gestor,
            item_id=velha.item_id,
            apresentacao_id=velha.id,
            resultado="CONFORME",
            idempotency_key="velha",
            correlation_id="teste-242",
        )
    )
    assert erro.code == nomes.VERSAO_SUPERADA


def test_por_outro_canal_so_a_assinatura_nao_e_ter_atendido_a_tudo(fx):
    """Os demais documentos ninguém registra nessa forma: o sistema não diz que chegaram."""
    from processo_seletivo.portal import a_levar

    cenario = r.montar(fx, "oc-so-ela", forma=a.OUTRO_CANAL)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    receber(fx, cenario, assinou=True)
    assert resposta_da(cenario.convocacao).situacao == "ENVIOU"
    recebidos = a_levar.da_leitura(leitura(cenario), presencial=False).ja_recebidos
    assert [("no local" in item.recebido) for item in recebidos] == [False]
    aceitar(fx, cenario)


@pytest.mark.parametrize(
    ("forma", "diz", "cala"),
    [
        (a.PESSOALMENTE, "assinar no local", "canal indicado"),
        (a.OUTRO_CANAL, "pelo canal indicado nesta convocação", "no local"),
    ],
)
def test_a_pessoa_le_onde_a_assinatura_se_entrega(fx, forma, diz, cala):
    """FR-14480: por outro canal não existe local onde assinar."""
    from django.template.loader import render_to_string

    from processo_seletivo.portal import a_levar

    cenario = r.montar(fx, f"onde-{forma}", forma=forma)
    r.enviar(cenario.pessoa, **r.RESPONSAVEL)
    lista = a_levar.da_leitura(leitura(cenario), presencial=forma == a.PESSOALMENTE)
    texto = render_to_string(
        "portal/_o_que_levar.html", {"a_levar": lista, "inscricao": cenario.pessoa}
    )
    assert diz in texto
    assert cala not in texto


def test_a_correcao_que_cita_versao_sem_o_documento_nao_pede_nada_ao_adulto(fx, monkeypatch):
    """A lista é a da convocação original, e é a versão dela que diz se há o que filtrar."""
    from types import SimpleNamespace

    from processo_seletivo.convocacao.application import comunicar
    from processo_seletivo.convocacao.models import Convocacao

    cenario = r.montar(
        fx,
        "correcao",
        idade=30,
        documentos=[d._documento(d.IDENTIDADE, "identidade", "Documento de identificação", 1)],
    )
    original = Convocacao.objects.get(pk=cenario.convocacao.pk)
    sem_o_documento = {
        **original.versao.content,
        "documentRequirements": original.versao.content["documentRequirements"][:1],
    }
    vistos = {}
    monkeypatch.setattr(
        comunicar, "escolha_da_mensagem", lambda *, itens, **_: vistos.update(itens=itens)
    )
    corrigida = SimpleNamespace(
        id=None,
        inscricao_id=original.inscricao_id,
        convocacao_anterior_id=original.id,
        versao=SimpleNamespace(content=sem_o_documento),
        perfil_id=original.perfil_id,
        especie=original.especie,
    )
    monkeypatch.setattr(servico, "raiz_da_chamada", lambda _: original)
    comunicar.escolha_de(corrigida, instante=timezone.now())
    assert vistos["itens"] == []
