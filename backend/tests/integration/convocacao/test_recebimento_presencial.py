"""O recebimento presencial: um gesto, opcional, sem arquivo (217, US6, FR-12060 a FR-12067)."""

from types import SimpleNamespace

import pytest
from django.db import connection, transaction
from django.db.utils import DatabaseError
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import documentos
from processo_seletivo.convocacao.application.recebimento import ATO, registrar_recebimento
from processo_seletivo.convocacao.application.resposta import resposta_da
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.convocacao.models import ConferenciaDeDocumento
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a

pytestmark = pytest.mark.django_db(transaction=True)
MOTIVO = "Trouxe só a primeira página."


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def montar(fx, prefixo="217-rec", **kwargs):
    kwargs.setdefault("documentos", d.documentos_do_aluno())
    return a.montar(fx, kwargs.pop("declaracao", a.do_balcao()), prefixo=prefixo, **kwargs)


def item(cenario, requisito):
    return str(d.item(cenario.convocacao, requisito).id)


def receber(fx, cenario, *, chave="rec-1", ator=None, **kwargs):
    return registrar_recebimento(
        actor=ator or fx.gestor,
        convocacao_id=cenario.convocacao.id,
        idempotency_key=chave,
        correlation_id="teste-217",
        **kwargs,
    )


def estados(cenario):
    return [lido.estado for lido in documentos.leitura_da_chamada(cenario.convocacao).pedidos]


def test_um_gesto_recebe_tudo(fx):
    """FR-12060, FR-12062, FR-12066: cada item conferido, com autor e data, sem arquivo."""
    cenario = montar(fx)
    feito = receber(fx, cenario)
    assert len(feito["recebidos"]) == 4 and not feito["faltaram"]
    gravadas = ConferenciaDeDocumento.objects.all()
    assert {(g.resultado, g.recebido_pessoalmente, g.apresentacao_id) for g in gravadas} == {
        ("CONFORME", True, None)
    }
    assert estados(cenario) == [nomes.ITEM_CONFORME] * 4
    resposta = resposta_da(cenario.convocacao)
    assert resposta.situacao == respostas.ATENDIDA and resposta.pronta
    assert receber(fx, cenario) == feito, "o duplo clique repete a resposta"
    assert gravadas.count() == 4
    assert receber(fx, cenario, chave="rec-2") == {"recebidos": [], "faltaram": []}
    assert RegistroAuditoria.objects.filter(operation=ATO).count() == 1


def test_o_que_faltou_impede_o_aceite_e_o_nao_atendimento(fx):
    """FR-12053, FR-12066, CA-4: e a correção, com motivo, o libera."""
    cenario = montar(fx)
    receber(fx, cenario, faltaram={item(cenario, d.HISTORICO): MOTIVO})
    assert resposta_da(cenario.convocacao).situacao == respostas.ENVIOU
    with pytest.raises(DomainError) as erro:
        d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="ac-1")
    assert erro.value.code == nomes.DOCUMENTOS_NAO_CONFERIDOS
    vencido = a.vencido(cenario)
    with vencido.relogio():
        with pytest.raises(DomainError) as erro:
            d.desfechar(
                cenario.edital, fx.gestor, cenario.convocacao, nomes.NAO_ATENDIMENTO, chave="na-1"
            )
        assert erro.value.code == nomes.NAO_ATENDIMENTO_COM_RESPOSTA
        # Depois do prazo ainda se registra (FR-12064): a entrega foi no prazo, o registro atrasou.
        with pytest.raises(DomainError) as erro:
            receber(fx, cenario, chave="rec-2")
        assert erro.value.code == nomes.MOTIVO_DA_SUBSTITUICAO_OBRIGATORIO
        feito = receber(fx, cenario, chave="rec-3", motivo_da_substituicao="Voltou com o resto.")
        assert feito["recebidos"] == ["Histórico escolar do ensino médio"]
        d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="ac-2")


def test_o_motivo_nao_vai_a_trilha(fx):
    """FR-12067, CA-13."""
    cenario = montar(fx)
    receber(fx, cenario, faltaram={item(cenario, d.HISTORICO): MOTIVO})
    razao = RegistroAuditoria.objects.get(operation=ATO).reason
    assert "3 recebidos, 1 com pendência" in razao and MOTIVO not in razao
    assert not RegistroAuditoria.objects.filter(reason__contains=MOTIVO).exists()


def test_o_condicional_que_ninguem_marcou_fica_sem_registro(fx):
    """FR-12060: quem recebe não sabe se era devido, e a pessoa não deve nada."""
    lista = [
        {**doc, "requiredWhen": "no caso de quem mudou de nome"} if doc["id"] == d.CERTIDAO else doc
        for doc in d.documentos_do_aluno()
    ]
    cenario = montar(fx, documentos=lista)
    assert len(receber(fx, cenario)["recebidos"]) == 3
    assert resposta_da(cenario.convocacao).pronta
    feito = receber(fx, cenario, chave="rec-2", condicionais_recebidos=[item(cenario, d.CERTIDAO)])
    assert feito["recebidos"] == ["Certidão de nascimento ou casamento"]


@pytest.mark.parametrize("forma", [a.PELO_PORTAL, a.OUTRO_CANAL])
def test_so_na_entrega_pessoal(fx, forma):
    cenario = montar(fx, declaracao=a.Declaracao(forma))
    with pytest.raises(DomainError) as erro:
        receber(fx, cenario)
    assert erro.value.code == nomes.RECEBIMENTO_FORA_DA_ENTREGA_PESSOAL


def test_as_outras_recusas(fx):
    cenario = montar(fx)
    historico = item(cenario, d.HISTORICO)
    for motivo in ("", " . "):
        with pytest.raises(DomainError) as erro:
            receber(fx, cenario, chave=f"sem-{motivo}", faltaram={historico: motivo})
        assert erro.value.code == nomes.MOTIVO_DA_CONFERENCIA_OBRIGATORIO
        assert erro.value.campo == f"motivo-{historico}"
    with pytest.raises(DomainError) as erro:
        receber(fx, cenario, chave="alheio", faltaram={str(d.identificador(1, 1)): "x1"})
    assert erro.value.status == 404
    estranho = ator_institucional("ninguem")
    with pytest.raises(DomainError) as erro:
        receber(fx, cenario, chave="sem-base", ator=estranho)
    assert erro.value.status == 404
    d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="ac")
    with pytest.raises(DomainError) as erro:
        receber(fx, cenario, chave="tarde")
    assert erro.value.code == nomes.CHAMADA_FECHADA
    assert not ConferenciaDeDocumento.objects.exists()


def test_o_aproveitado_da_inscricao_nao_entra_no_gesto(fx):
    """FR-12058: ele tem arquivo, e se confere com ele."""
    c = a.certame(
        fx,
        a.do_balcao(),
        prefixo="217-rap",
        documentos=[
            *d.documentos_do_certificado(),
            {**next(x for x in d.documentos_do_aluno() if x["id"] == d.CERTIDAO), "order": 4},
        ],
        documentos_da_inscricao=(d.IDENTIDADE, d.CERTIFICADO),
    )
    cenario = a.convocar(c, fx, prefixo="217-rap")
    assert receber(fx, cenario)["recebidos"] == ["Certidão de nascimento ou casamento"]
    assert resposta_da(cenario.convocacao).situacao == respostas.NA_COMISSAO


def recusado_na_inscricao(fx, prefixo, declaracao=None):
    """O certificado que veio da inscrição, e que a comissão não aceitou."""
    c = a.certame(
        fx,
        declaracao or a.do_balcao(),
        prefixo=prefixo,
        documentos=d.documentos_do_certificado(),
        documentos_da_inscricao=(d.IDENTIDADE, d.CERTIFICADO),
    )
    cenario = a.convocar(c, fx, prefixo=prefixo)
    d.conferir(
        fx.gestor,
        cenario.convocacao,
        d.CERTIFICADO_NA_CONVOCACAO,
        "PENDENTE",
        chave=f"{prefixo}-c",
        motivo="Ilegível.",
    )
    return cenario


def test_o_que_a_comissao_recusou_da_inscricao_se_recebe_em_maos(fx):
    """FR-12058, FR-12062: sem isto, a pendência não tinha saída, e o aceite ficava impedido."""
    cenario = recusado_na_inscricao(fx, "217-rec-ap")
    assert resposta_da(cenario.convocacao).documentos.pendencias_para_incluir
    feito = receber(fx, cenario)
    assert feito["recebidos"] == ["Certificado do curso de formação"]
    assert estados(cenario) == [nomes.ITEM_CONFORME]
    d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="ac")


def test_o_condicional_que_faltou_se_registra(fx):
    """FR-12060: quem sabe que era o caso escreve o que faltou."""
    lista = [
        {**doc, "requiredWhen": "no caso de quem mudou de nome"} if doc["id"] == d.CERTIDAO else doc
        for doc in d.documentos_do_aluno()
    ]
    cenario = montar(fx, prefixo="217-cf", documentos=lista)
    feito = receber(fx, cenario, faltaram={item(cenario, d.CERTIDAO): "Traga a certidão."})
    assert feito["faltaram"] == ["Certidão de nascimento ou casamento"]
    assert resposta_da(cenario.convocacao).situacao == respostas.ENVIOU


def test_quem_ja_entregou_nao_e_mandado_de_volta(fx):
    """FR-12065: a correção chega a todos, e a quem entregou não diz *"comparecer"*."""
    from processo_seletivo.convocacao.application.avisar import passo_no_email
    from processo_seletivo.convocacao.application.forma_de_atender import da_convocacao

    cenario = montar(fx, prefixo="217-je")
    receber(fx, cenario)
    leitura = documentos.leitura_da_chamada(cenario.convocacao)
    lido = da_convocacao(cenario.convocacao, leitura=leitura)
    assert lido.presencial and lido.a_dizer is None
    passo = passo_no_email(
        resposta_da(cenario.convocacao),
        lido.a_dizer,
        conteudo=cenario.convocacao.versao.content,
        vencimento=cenario.convocacao.vencimento,
        atendimento="a comissão",
        fuso=None,
    )
    assert passo.titulo == "Aguardar o resultado" and passo.nada


def test_nada_cobra_o_registro(fx):
    """FR-12061, CA-7: com e sem ele, a mesma situação documental não pede ação nenhuma."""
    cenario = montar(fx)
    leitura = documentos.leitura_da_chamada(cenario.convocacao)
    assert leitura.estado == nomes.DOCUMENTOS_FORA_DO_PORTAL and not leitura.aguardando_conferencia
    assert not leitura.pendencias_para_incluir


@pytest.mark.skipif(connection.vendor != "postgresql", reason="a restrição é do banco")
@pytest.mark.parametrize(
    "marca, com_arquivo, resultado, admite",
    [
        (False, False, "CONFORME", False),
        (True, True, "CONFORME", False),
        (True, False, "CONFORME", True),
        (False, True, "CONFORME", True),
        (True, False, "PENDENTE", True),
        (True, True, "PENDENTE", False),
    ],
)
def test_o_banco_sustenta_as_duas_metades(fx, marca, com_arquivo, resultado, admite):
    """FR-12062, CA-6."""
    cenario = montar(fx, declaracao=a.Declaracao(a.PELO_PORTAL))
    d.apresentar(cenario.pessoa, cenario.convocacao, d.HISTORICO)
    alvo = d.item(cenario.convocacao, d.HISTORICO)
    nova = ConferenciaDeDocumento(
        item=alvo,
        apresentacao=alvo.apresentacoes.get() if com_arquivo else None,
        hash_conferido=alvo.apresentacoes.get().content_hash if com_arquivo else "",
        recebido_pessoalmente=marca,
        resultado=resultado,
        motivo="" if resultado == "CONFORME" else "Falta",
        conferido_por="carlos",
        unidade_de_atuacao="cefor",
        conferido_em=timezone.now(),
    )
    if admite:
        nova.save()
        return
    with pytest.raises(DatabaseError), transaction.atomic():
        nova.save()
