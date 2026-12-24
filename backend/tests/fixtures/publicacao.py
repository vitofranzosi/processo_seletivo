"""Fluxos completos de Publicação e Retificação reutilizados pelos testes de US4 a US6."""

from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.edital import (
    actor_headers,
    com_o_recurso_respondido,
    complete_draft,
    de_antes_da_pergunta_do_atendimento,
)

# Só o identificador desde a 060: nome, cargo e ato de nomeação vêm do registro de autoridades. É
# a `AUTORIDADE_DA_SUITE`, que a fixture `autouse` garante no Cefor com o nome e o cargo que este
# dicionário trazia por extenso — e por isso as asserções sobre o signatário continuam valendo.
SIGNATORY = {"authorityId": str(AUTORIDADE_DA_SUITE)}


def publish_original(
    api_client,
    manager_headers,
    process_payload,
    *,
    draft=None,
    anexos=0,
    antes_de_submeter=None,
    signatory=None,
):
    """Cria Processo e primeiro Edital e o leva até a primeira Publicação.

    `anexos` cria essa quantidade de Anexos entre o rascunho e a submissão. Não é opção de
    conveniência: a coleção fica fora do `replace_draft`, então não há como pedi-la pelo payload —
    e o padrão é zero porque Edital sem anexo continua sendo Edital (020, FR-024).

    `antes_de_submeter` recebe o Edital na mesma janela, e existe pela mesma razão: o vínculo entre
    requisito e modelo é campo de elaboração, e precisa estar de pé **antes** de o snapshot ser
    congelado para que o conteúdo publicado o carregue. Sem isso, testar o modelo publicado
    dependeria de uma Retificação — e de um congelamento que só a US3 traz.
    """
    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    assert criado.status_code == 201, criado.content
    # Escopado ao Processo: o helper precisa servir a testes com mais de um Edital.
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    return levar_a_publicacao(
        api_client,
        edital,
        draft=draft,
        anexos=anexos,
        antes_de_submeter=antes_de_submeter,
        signatory=signatory,
    )


def levar_a_publicacao(
    api_client,
    edital,
    *,
    draft=None,
    anexos=0,
    antes_de_submeter=None,
    chave="publication-key-0001",
    signatory=None,
    escopo="cefor",
    regravar_rascunho=True,
):
    """De rascunho a publicado, sobre um Edital que já existe.

    Saiu de dentro de `publish_original` quando a `022` precisou de **dois Editais no mesmo
    Processo**: o helper anterior criava sempre um Processo novo, e a soma acima do Edital não tinha
    como ser montada. Duplicar as quatro chamadas num segundo lugar faria o ciclo de publicação ter
    duas versões que envelheceriam separadamente.

    `chave` distingue as reservas de idempotência: elas são por ator, operação e chave, e repetir a
    mesma com outro conteúdo é conflito — corretamente.

    `escopo` é a unidade dos atores (060): publicar um Edital de outra unidade pede atores dela.

    `regravar_rascunho=False` publica o rascunho **como está**. Existe para o Edital reaproveitado
    (A-10): o `PUT` regravaria o rascunho mínimo por cima do que a cópia trouxe, e o teste passaria
    publicando outro Edital.
    """
    # O rascunho que não responde às perguntas da `217` se publica como o de antes dela.
    with de_antes_da_pergunta_do_atendimento(draft):
        return _levar_a_publicacao(
            api_client,
            edital,
            draft=draft,
            anexos=anexos,
            antes_de_submeter=antes_de_submeter,
            chave=chave,
            signatory=signatory,
            escopo=escopo,
            regravar_rascunho=regravar_rascunho,
        )


def _levar_a_publicacao(
    api_client,
    edital,
    *,
    draft,
    anexos,
    antes_de_submeter,
    chave,
    signatory,
    escopo,
    regravar_rascunho,
):
    preparer = actor_headers(
        "preparador", ["edital:elaborar", "edital:submeter"], key=chave, escopo=escopo
    )
    if regravar_rascunho:
        # Todo marco responde se cabe recurso (209): o que a fixture não declarou responde "não".
        _gravar_rascunho(
            api_client, edital, com_o_recurso_respondido(draft or complete_draft()), preparer
        )
    if anexos:
        from tests.fixtures.anexos import criar_anexo

        for posicao in range(anexos):
            criar_anexo(
                edital,
                rotulo=f"ANEXO {posicao + 1} — FORMULÁRIO",
                order=posicao + 1,
                marca=chr(ord("A") + posicao),
            )
    if antes_de_submeter is not None:
        antes_de_submeter(edital)
    edital.refresh_from_db()
    submetido = api_client.post(
        f"/api/v1/admin/editais/{edital.id}/submissoes",
        format="json",
        **{**preparer, "HTTP_IF_MATCH": f'"{edital.revision}"'},
    )
    # **A recusa da submissão é lida aqui, e não três passos adiante.** Sem esta asserção um achado
    # impeditivo passava em silêncio e só aparecia na publicação, como `invalid_state` — "Edital não
    # está homologado" —, que é verdade e não diz nada sobre a causa. Custou uma investigação quando
    # a `028` passou a recusar cronograma com o prazo vencido.
    #
    # **A asserção não foi pedida por spec nenhuma, e fica — decisão registrada na convergência da
    # `028` (T037).** Ela alcança toda a suíte, porque este ajudante leva quase todo Edital de teste
    # à publicação; o risco de acrescentar exigência a um ajudante compartilhado sem decisão escrita
    # é a suíte passar a cobrar o que ninguém decidiu. Aqui não há exigência nova: o que ela faz é
    # **não engolir** uma recusa que já existia. A faixa é deliberadamente larga — qualquer 2xx
    # serve —, porque o que se afirma é que a submissão aconteceu, e não qual código ela devolve.
    assert submetido.status_code < 400, submetido.content
    edital.refresh_from_db()
    api_client.post(
        f"/api/v1/admin/editais/{edital.id}/homologacoes",
        {"reason": "OK"},
        format="json",
        **{
            **actor_headers("homologador", ["edital:homologar"], key=chave, escopo=escopo),
            "HTTP_IF_MATCH": f'"{edital.revision}"',
        },
    )
    edital.refresh_from_db()
    published = api_client.post(
        f"/api/v1/admin/editais/{edital.id}/publicacoes",
        # `signatory` é o do ato quando o teste é sobre quem assina (054, FR-991).
        {"signatory": signatory or SIGNATORY},
        format="json",
        **{
            **actor_headers("publicador", ["edital:publicar"], key=chave, escopo=escopo),
            "HTTP_IF_MATCH": f'"{edital.revision}"',
        },
    )
    assert published.status_code == 201, published.content
    return Edital.objects.get(pk=edital.pk)


def _gravar_rascunho(api_client, edital, draft, preparer):
    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        draft,
        format="json",
        **{**preparer, "HTTP_IF_MATCH": f'"{edital.revision}"'},
    )
    # **A recusa do rascunho também é lida aqui**, pela mesma razão da submissão em
    # `levar_a_publicacao`: sem ela, um 4xx do `PUT` era engolido, a submissão corria sobre o
    # rascunho **anterior** e a falha aparecia adiante com uma causa que não era a verdadeira —
    # "Ao menos um Perfil é obrigatório" quando o que houve foi identificador repetido entre dois
    # Editais.
    #
    # Ela escondia também um defeito de fixture: `edital_a` e `edital_com_documentos` criavam o
    # Processo pela mesma chave de idempotência, a segunda criação reencenava a primeira e o `PUT`
    # dela voltava 409 em silêncio — em 31 casos da `012` (045, `R-9`). Separadas as fixtures, a
    # asserção vale sem exceção: um Edital que chega aqui fora da elaboração é defeito de quem o
    # trouxe, e não caso a tolerar.
    assert gravado.status_code < 400, gravado.content


def create_retification(
    api_client, edital, changes, *, effective_at=None, suffix="a", base=None, esperar=201
):
    """`base` é a versão sobre a qual o ato é elaborado; por padrão, a mais recente.

    Quando a Retificação vigora antes de outra já publicada, a versão mais recente não é a que
    vigora no início da sua vigência — e a precondição de conteúdo é verificada contra esta,
    não contra aquela. Nesse caso o teste declara a base explicitamente, como faria o cliente.
    """
    base = base or VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    payload = {
        "baseSnapshotId": str(base.id),
        "justification": f"Retificação {suffix}",
        "changes": changes,
    }
    if effective_at is not None:
        payload["effectiveAt"] = effective_at
    created = api_client.post(
        f"/api/v1/admin/editais/{edital.id}/retificacoes",
        payload,
        format="json",
        **actor_headers("retificador", ["retificacao:elaborar"], key=f"retificacao-{suffix}-0001"),
    )
    assert created.status_code == esperar, created.content
    if esperar != 201:
        # O caso negativo devolve o corpo do problema, e não uma Retificação — quem chama quer
        # afirmar **qual** recusa aconteceu, e não que alguma aconteceu.
        return created.json()
    return Retificacao.objects.get(pk=created.json()["id"])


def try_publish_retification(api_client, retificacao, *, suffix="a"):
    """Submete, homologa e tenta publicar, devolvendo a resposta **sem exigir sucesso**.

    Existe para os cenários que só se enxergam na Publicação: a Retificação precisa atravessar
    o ciclo inteiro para que a recusa aconteça no momento certo, e o teste quer ler a recusa.
    """
    api_client.post(
        f"/api/v1/admin/retificacoes/{retificacao.id}/submissoes",
        format="json",
        **{
            **actor_headers(
                "retificador", ["retificacao:submeter"], key=f"retificacao-{suffix}-0002"
            ),
            "HTTP_IF_MATCH": '"1"',
        },
    )
    api_client.post(
        f"/api/v1/admin/retificacoes/{retificacao.id}/homologacoes",
        {"reason": "OK"},
        format="json",
        **{
            **actor_headers(
                "homologador-r", ["retificacao:homologar"], key=f"retificacao-{suffix}-0003"
            ),
            "HTTP_IF_MATCH": '"2"',
        },
    )
    return api_client.post(
        f"/api/v1/admin/retificacoes/{retificacao.id}/publicacoes",
        {"signatory": SIGNATORY},
        format="json",
        **{
            **actor_headers(
                "publicador-r", ["retificacao:publicar"], key=f"retificacao-{suffix}-0004"
            ),
            "HTTP_IF_MATCH": '"3"',
        },
    )


def publish_retification(api_client, retificacao, *, suffix="a"):
    """Submete, homologa e publica uma Retificação já criada, exigindo que ela publique."""
    published = try_publish_retification(api_client, retificacao, suffix=suffix)
    assert published.status_code == 201, published.content
    retificacao.refresh_from_db()
    return retificacao


def retify(api_client, edital, changes, *, effective_at=None, suffix="a"):
    """Cria e publica uma Retificação em um passo."""
    retificacao = create_retification(
        api_client, edital, changes, effective_at=effective_at, suffix=suffix
    )
    return publish_retification(api_client, retificacao, suffix=suffix)


def encerrar_inscricoes(api_client, edital, fim, *, suffix="enc"):
    """Fecha o período de inscrições de um Edital **já publicado**, por Retificação (028, FR-355).

    **Por que os testes passaram a precisar disto.** A `028` recusa publicar Edital cujo período de
    inscrições já terminou — publicá-lo é publicar um certame que ninguém pode disputar. Vários
    cenários precisam de um Edital publicado com o prazo fechado: distribuir exige conjunto fechado,
    a vitrine precisa de uma seleção encerrada para agrupar, a consulta precisa mostrar o que diz
    uma página depois do prazo.

    O atalho que eles usavam — publicar com a data já vencida — não existe na realidade: nenhum
    Edital é publicado depois de as inscrições fecharem. Ele é publicado antes, e o prazo vence com
    o tempo. Este ajudante faz o que a instituição faria, e a `FR-355` decidiu por escrito que a
    Retificação que declara término já passado **não** é recusada: encerrar prazo é ato de quem
    assina o Edital.

    `fim` é o instante que o Edital passa a afirmar como término — normalmente no passado.
    """
    versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    designado = next(
        evento
        for evento in versao.content["schedule"]
        if evento.get("isRegistrationPeriod") is True
    )
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": f"/schedule/id={designado['id']}/endAt",
                "operation": "REPLACE",
                "newValue": fim.isoformat() if hasattr(fim, "isoformat") else fim,
            }
        ],
        suffix=suffix,
    )
    return Edital.objects.get(pk=edital.pk)
