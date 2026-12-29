"""Os insumos da situação da resposta, lidos do recorte inteiro (211, FR-11506, FR-11558).

**Uma leitura para todos os que perguntam**: o gesto dos vencidos, o desfecho individual, o passo da
chamada, o índice e as providências. Se cada um lesse por si, a tela ofereceria o que o comando
recusa.

**Em consultas de número fixo**, qualquer que seja o número de convocações. A regra mora em
`convocacao/domain/resposta.py`; aqui só se junta o que ela precisa.
"""

from processo_seletivo.convocacao.application import documentos as documentos_app
from processo_seletivo.convocacao.application.forma_de_atender import das_convocacoes
from processo_seletivo.convocacao.domain import documentos as dominio_dos_documentos
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as dominio
from processo_seletivo.editais.domain.documentos import NA_CONVOCACAO, aplicabilidade
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada


def respostas_das(convocacoes, *, raizes=None, leituras=None, ate=None):
    """`{id da convocação: Resposta}`.

    `raizes` e `leituras` são as que a tela já leu (`raizes_das`, `leituras_por_chamada`); sem elas,
    lidas aqui.

    `ate` é `{id da convocação: instante}`, de quem pergunta pelo passado: o requerimento se lê como
    estava ali. Ele é da inscrição, e não da chamada — o que a pessoa enviou meses depois, em outra
    chamada, não responde a esta. Os documentos são da chamada, e o desfecho dela os fecha.
    """
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.requerimentos.application.exigencia import historico_por_inscricao
    from processo_seletivo.requerimentos.domain import disponibilidade
    from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento

    convocacoes = list(convocacoes)
    if not convocacoes:
        return {}
    if raizes is None:
        raizes = documentos_app.raizes_das(convocacoes)
    if leituras is None:
        leituras = documentos_app.leituras_por_chamada({r.id: r for r in raizes.values()}.values())
    # **A versão que a chamada citou**, e não a vigente: é a regra da lista (115, FR-3573), e o
    # momento do requerimento não é retificável — as duas dariam o mesmo.
    versoes = VersaoConsolidada.objects.in_bulk(
        {v for c in convocacoes for v in (raizes[c.id].versao_id, c.versao_id)}
    )
    conteudos = {identidade: versao.content for identidade, versao in versoes.items()}
    inscritos = {
        identidade: (perfil, modalidade)
        for identidade, perfil, modalidade in Inscricao.objects.filter(
            id__in={c.inscricao_id for c in convocacoes}
        ).values_list("id", "profile_id", "modality_id")
    }
    requerimentos = historico_por_inscricao(inscritos)
    # Como cada uma se atende, na mesma leitura das versões (217).
    atendimentos = das_convocacoes(convocacoes, raizes=raizes, leituras=leituras, versoes=versoes)
    pedidos = {}
    respostas = {}
    for convocacao in convocacoes:
        raiz = raizes[convocacao.id]
        conteudo = conteudos[raiz.versao_id]
        perfil, modalidade = inscritos[convocacao.inscricao_id]
        chave = (raiz.versao_id, perfil, modalidade)
        if chave not in pedidos:
            pedidos[chave] = _pedidos(conteudo, perfil, modalidade)
        documentos = leituras[raiz.id]
        gravados = {
            str(lido.item.requisito_id) for lido in (*documentos.itens, *documentos.dispensados)
        }
        respostas[convocacao.id] = dominio.derivar(
            documentos,
            _requerimento(
                disponibilidade.momento_declarado(conteudo),
                requerimentos.get(convocacao.inscricao_id, []),
                desde=raiz.criado_em,
                ate=(ate or {}).get(convocacao.id),
                nomes_do_requerimento=nomes_do_requerimento,
            ),
            # A mesma pergunta de `documentos.faltas_na_lista` (FR-4401), sem a consulta por linha.
            lista_completa=pedidos[chave] <= gravados,
            # A da convocação que se pergunta, e não a da raiz: a correção pode tê-la mudado.
            orientacao=atendimentos[convocacao.id].tipo,
            atendimento=atendimentos[convocacao.id],
        )
    return respostas


def resposta_da(convocacao):
    return respostas_das([convocacao])[convocacao.id]


def anotar(linhas, *, raizes=None, leituras=None):
    """Põe `linha["resposta"]` nas chamadas sem desfecho nem renúncia que ainda não a têm.

    **Idempotente**: a tela anota com o que já leu, e a prévia dos vencidos, chamada depois sobre as
    mesmas linhas, não paga a leitura de novo. A desfechada e a de quem renunciou já responderam por
    outro ato, e levam `None`.

    **E `linha["a_rever"]`**, o não atendimento de quem consta ter respondido quando ele foi
    registrado, e que ninguém releu (212, FR-11620). Na mesma leitura: o recorte sem nenhum não
    paga nada.
    """
    abertas, ausentes = [], []
    for linha in linhas:
        if "resposta" in linha:
            continue
        linha["resposta"], linha["a_rever"] = None, False
        if linha.get("renuncia") is not None:
            continue
        desfecho = linha["desfecho"]
        if desfecho is None:
            abertas.append(linha)
        elif desfecho.especie == nomes.NAO_ATENDIMENTO and desfecho.ultima_revisao is None:
            ausentes.append(linha)
    if abertas or ausentes:
        respostas = respostas_das(
            [linha["convocacao"] for linha in (*abertas, *ausentes)],
            raizes=raizes,
            leituras=leituras,
            ate={x["convocacao"].id: x["desfecho"].registrado_em for x in ausentes},
        )
        for linha in abertas:
            linha["resposta"] = respostas[linha["convocacao"].id]
        for linha in ausentes:
            situacao = respostas[linha["convocacao"].id].situacao
            linha["a_rever"] = situacao in dominio.RECUSAM_O_NAO_ATENDIMENTO
    return linhas


def _pedidos(conteudo, perfil, modalidade):
    return {
        str(veredito.requisito["id"])
        for veredito in aplicabilidade(
            conteudo,
            profile_id=str(perfil),
            modality_id=None if modalidade is None else str(modalidade),
            momento=NA_CONVOCACAO,
        )
        if veredito.situacao != dominio_dos_documentos.NAO_SE_APLICA
    }


def _requerimento(momento, historico, *, desde, ate, nomes_do_requerimento):
    """O vigente diz se falta; **a história diz se a pessoa respondeu** (FR-11501, FR-11531).

    Os dois divergem na atualização em dois atos, anterior à `189`: o sucessor em rascunho é o
    vigente, e o aceite o recusa como a planilha o recusa. Mas o envio que ele sucedeu aconteceu, e
    ler só o vigente punha no lote quem tinha respondido.
    """
    from processo_seletivo.requerimentos.application.exigencia import vigente_do_historico

    if not momento:
        return dominio.SEM_REQUERIMENTO
    if ate is not None:
        historico = [r for r in historico if r.created_at <= ate]
    envios = [
        r.enviado_em
        for r in historico
        if r.status == nomes_do_requerimento.ENVIADO and (ate is None or r.enviado_em <= ate)
    ]
    vigente = vigente_do_historico(historico)
    if vigente is None:
        situacao = dominio.NAO_COMECADO
    elif vigente.enviado_em in envios:
        situacao = dominio.ENVIADO
    else:
        situacao = dominio.COMECADO
    return dominio.Requerimento(
        exigido=True,
        pedido_na_chamada=momento == nomes_do_requerimento.NA_CONVOCACAO,
        situacao=situacao,
        enviado_em=vigente.enviado_em if situacao == dominio.ENVIADO else None,
        nesta_chamada=any(enviado_em >= desde for enviado_em in envios),
        id=getattr(vigente, "id", None),
    )


__all__ = ["anotar", "resposta_da", "respostas_das"]
