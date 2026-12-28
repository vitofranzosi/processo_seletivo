"""O retrato das inscrições em andamento, num instante só (232).

**Só agregados saem daqui** (FR-13410). O banco agrupa por oferta e por hora, e nenhuma linha de
inscrição chega ao Python; a localidade pequena é somada antes de sair, e não na tela.

**As contas são as da gestão** (SC-7001). Vagas e período saem da versão vigente, pelas mesmas
funções da Visão Geral; a leitura num instante só e a omissão complementar são as do relatório do
Edital (099, 100). Uma segunda regra aqui faria a televisão discordar da gestão.

**Enviadas menos canceladas, por hora** (D-005). As enviadas incluem as que foram canceladas depois,
e o ato de cancelamento diz quando. Do saldo por hora saem o total, o de hoje e a curva.
"""

from collections import Counter, defaultdict
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db.models import Count, FilteredRelation, Q
from django.db.models.functions import TruncHour

from processo_seletivo.captacao.convites import ainda_se_acompanha
from processo_seletivo.editais.domain import residencia as pergunta
from processo_seletivo.editais.domain.quadro import vagas_do_conteudo
from processo_seletivo.inscricoes.application.suspensao import suspensoes_abertas
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.domain.periodo import (
    ABERTO,
    ENCERRADO,
    FUTURO,
    SUSPENSO,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.models import ENVIADAS, CancelamentoDaInscricao, Inscricao
from processo_seletivo.interface.relatorio_do_edital import (
    MINIMO_PARA_DETALHAR,
    leitura_consistente,
    omitidos_por_complemento,
)
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import (
    cronogramas_vigentes,
    versoes_vigentes,
)
from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento
from processo_seletivo.shared import municipios
from processo_seletivo.unidades.models import Unidade

ZONA = ZoneInfo("America/Sao_Paulo")

#: As que recebem ou podem voltar a receber. A futura aparece só como próxima abertura (FR-13400).
EM_ANDAMENTO = (ABERTO, SUSPENSO)
#: Com a encerrada há pouco, que a televisão não mostra (233, FR-13506).
ACOMPANHADAS = (*EM_ANDAMENTO, ENCERRADO)

# As respostas que não são município, nas chaves da contagem por localidade.
FORA_DO_BRASIL = "fora_do_brasil"
PREFERE_NAO_INFORMAR = "prefere_nao_informar"
NAO_IDENTIFICADO = "nao_identificado"
SEM_MUNICIPIO = {
    residencia.EXTERIOR: FORA_DO_BRASIL,
    residencia.NAO_INFORMADA: PREFERE_NAO_INFORMAR,
}


def editais_pedidos(texto):
    """`"28/2026, 58/2026"` em `(pares, ilegíveis)`; vazio quer dizer todos (FR-13401)."""
    pares, ilegiveis = [], []
    for item in filter(None, (parte.strip() for parte in texto.split(","))):
        numero, _, ano = item.rpartition("/")
        if numero and ano.isascii() and ano.isdecimal():
            pares.append((_numero(numero), int(ano)))
        else:
            # O texto volta para a tela, que o escapa; o corte evita uma página de lixo.
            ilegiveis.append(item[:40])
    return tuple(dict.fromkeys(pares)), ilegiveis


def _numero(texto):
    """`01` e `1` são o mesmo Edital para quem digita o endereço."""
    return texto.strip().lstrip("0") or "0"


def ler(*, agora, pedidos=(), unidade="", editais=frozenset(), encerradas=False):
    """O retrato inteiro, com todos os números do mesmo instante (FR-13406).

    `unidade` e `editais` se somam; sem nenhum dos dois, valem todos, que é o caso da televisão.
    `editais` são os que a pessoa acompanha um a um (233). `encerradas` mantém por trinta dias a
    seleção que fechou, com o número final: é para quem trabalha com ela, e não para a televisão.
    """
    with leitura_consistente():
        return _montar(agora, pedidos, unidade, editais, encerradas)


def _montar(agora, pedidos, unidade, um_a_um, encerradas):
    publicados = Edital.objects.filter(status=Edital.Status.PUBLICADO)
    # O número do Edital só é único dentro da unidade: sem ela, dois campi com o mesmo 28/2026
    # somariam na mesma tela (FR-13401).
    if unidade or um_a_um:
        alcance = Q(pk__in=um_a_um)
        if unidade:
            alcance |= Q(institution_scope__iexact=unidade)
        publicados = publicados.filter(alcance)
    editais = list(
        publicados.only("id", "number", "year", "institution_scope").order_by("year", "number")
    )
    achados = {(_numero(edital.number), edital.year) for edital in editais}
    if pedidos:
        editais = [e for e in editais if (_numero(e.number), e.year) in pedidos]
    ids = [edital.pk for edital in editais]
    # Primeiro só o Cronograma, e o conteúdo inteiro apenas dos que entram: o Edital continua
    # publicado muito depois de as inscrições fecharem, e esta leitura se repete a cada consulta.
    cronogramas = cronogramas_vigentes(edital_ids=ids, at=agora)
    suspensoes = suspensoes_abertas(ids)
    periodos = {
        edital_id: periodo_de_inscricoes(
            {"schedule": cronograma}, agora, suspensao=suspensoes.get(edital_id)
        )
        for edital_id, cronograma in cronogramas.items()
    }
    ids = [
        pk
        for pk in ids
        if pk in periodos
        and (
            periodos[pk].estado in (*EM_ANDAMENTO, FUTURO)
            or (encerradas and ainda_se_acompanha(periodos[pk], agora))
        )
    ]
    versoes = versoes_vigentes(edital_ids=ids, at=agora)
    acompanhados = [
        (edital, versoes[edital.pk].content, periodos[edital.pk])
        for edital in editais
        if edital.pk in versoes
    ]

    saldos = _saldos_por_hora(ids)
    lugares = _localidades(acompanhados)
    siglas = dict(Unidade.objects.values_list("codigo", "sigla"))
    nao_encontrados = [f"{n}/{ano}" for n, ano in pedidos if (n, ano) not in achados]
    if unidade and unidade.lower() not in {codigo.lower() for codigo in siglas}:
        nao_encontrados.insert(0, f"unidade {unidade}")
    hoje = agora.astimezone(ZONA).date()

    selecoes = [
        _selecao(
            edital,
            conteudo,
            periodo,
            saldos[edital.pk],
            lugares.get(edital.pk),
            siglas.get(edital.institution_scope) or edital.institution_scope,
            hoje,
        )
        for edital, conteudo, periodo in acompanhados
    ]
    # O que ainda recebe inscrição vem antes; a ordenação é estável, e o resto fica como estava.
    selecoes.sort(key=lambda selecao: selecao["periodo"]["estado"] == ENCERRADO)
    return {
        "lido_em": agora.astimezone(ZONA).isoformat(timespec="seconds"),
        "inscricoes_por_vaga_desejadas": settings.CENTRAL_DE_CAPTACAO_INSCRICOES_POR_VAGA,
        "nao_encontrados": nao_encontrados,
        "totais": _totais(selecoes, lugares),
        "selecoes": selecoes,
    }


# --- As contagens ---------------------------------------------------------------------------------


def _saldos_por_hora(ids):
    """`{edital: {oferta: Counter({hora: saldo})}}`, em duas consultas agrupadas."""
    saldos = defaultdict(lambda: defaultdict(Counter))
    enviadas = (
        Inscricao.objects.filter(edital_id__in=ids, status__in=ENVIADAS)
        .annotate(hora=TruncHour("submitted_at", tzinfo=ZONA))
        .values_list("edital_id", "profile_id", "hora")
        .annotate(n=Count("id"))
        .order_by()
    )
    for edital_id, oferta_id, hora, n in enviadas:
        saldos[edital_id][str(oferta_id)][hora] += n
    canceladas = (
        CancelamentoDaInscricao.objects.filter(inscricao__edital_id__in=ids)
        .annotate(hora=TruncHour("cancelada_em", tzinfo=ZONA))
        .values_list("inscricao__edital_id", "inscricao__profile_id", "hora")
        .annotate(n=Count("id"))
        .order_by()
    )
    for edital_id, oferta_id, hora, n in canceladas:
        saldos[edital_id][str(oferta_id)][hora] -= n
    return saldos


def _numeros(saldo, hoje):
    """O total, o de hoje e as duas curvas, todos do mesmo saldo."""
    por_dia, por_hora = Counter(), Counter()
    for hora, n in saldo.items():
        local = hora.astimezone(ZONA)
        por_dia[local.date()] += n
        if local.date() == hoje:
            por_hora[local.hour] += n
    acumulado, curva = 0, []
    for dia in sorted(por_dia):
        acumulado += por_dia[dia]
        curva.append({"dia": dia.isoformat(), "saldo": acumulado})
    return {
        "inscricoes": acumulado,
        "hoje": por_dia[hoje],
        "por_dia": curva,
        "por_hora": [{"hora": hora, "saldo": por_hora[hora]} for hora in sorted(por_hora)],
    }


def _selecao(edital, conteudo, periodo, saldos, lugares, unidade, hoje):
    quadro = vagas_do_conteudo(conteudo)
    perfis = [p for p in conteudo.get("profiles") or [] if isinstance(p, dict)]
    inscritos = {oferta_id: sum(saldo.values()) for oferta_id, saldo in saldos.items()}
    omitidas, edital_omitido = _omissoes(inscritos)

    ofertas = []
    for perfil in perfis:
        oferta_id = str(perfil.get("id"))
        numeros = _numeros(saldos.get(oferta_id, Counter()), hoje)
        vagas = quadro.quantidades.get(oferta_id, 0)
        ofertas.append(
            {
                "id": oferta_id,
                "codigo": perfil.get("code") or "",
                "nome": perfil.get("name") or perfil.get("code") or "",
                "localidade": perfil.get("locality") or "",
                **numeros,
                "vagas": vagas,
                "elegiveis": numeros["inscricoes"] if vagas else 0,
                "cadastro_de_reserva": (perfil.get("reserveType") or "NONE") != "NONE",
                "territorio": None
                if lugares is None
                else _territorio(lugares.get(oferta_id, Counter()), oferta_id in omitidas),
            }
        )
    # Os números do Edital somam todos os saldos, e não as ofertas: quem se inscreveu numa que a
    # Retificação retirou continua contado (EC-5).
    return {
        "id": str(edital.pk),
        "numero": edital.number,
        "ano": edital.year,
        "titulo": conteudo.get("title") or "",
        "unidade": unidade,
        "periodo": {
            "estado": periodo.estado,
            "inicio": _instante(periodo.inicio),
            "fim": _instante(periodo.fim),
        },
        **_numeros(_somar(saldos.values()), hoje),
        "vagas": quadro.total,
        "elegiveis": sum(oferta["elegiveis"] for oferta in ofertas),
        "cadastro_de_reserva": quadro.tem_reserva,
        "territorio": None
        if lugares is None
        else _territorio(_somar(lugares.values()), edital_omitido),
        "ofertas": ofertas,
    }


def _somar(contagens):
    """Soma preservando o saldo negativo, que o `+` do `Counter` joga fora."""
    total = Counter()
    for contagem in contagens:
        total.update(contagem)
    return total


def _instante(valor):
    return valor.astimezone(ZONA).isoformat(timespec="seconds") if valor else None


def _totais(selecoes, lugares):
    acompanhadas = [s for s in selecoes if s["periodo"]["estado"] in ACOMPANHADAS]
    que_perguntam = [s for s in acompanhadas if s["territorio"] is not None]
    # O Edital omitido não entra no total: com ele e sem ele, a diferença diria o que ele esconde.
    com_distribuicao = [s for s in que_perguntam if not s["territorio"]["omitido"]]
    localidades = _somar(
        contagem
        for edital_id, por_oferta in lugares.items()
        if str(edital_id) in {s["id"] for s in com_distribuicao}
        for contagem in por_oferta.values()
    )
    return {
        "selecoes": len(acompanhadas),
        "abertas": sum(s["periodo"]["estado"] == ABERTO for s in acompanhadas),
        "suspensas": sum(s["periodo"]["estado"] == SUSPENSO for s in acompanhadas),
        "encerradas": sum(s["periodo"]["estado"] == ENCERRADO for s in acompanhadas),
        "selecoes_com_municipio": len(que_perguntam),
        **{
            campo: sum(s[campo] for s in acompanhadas)
            for campo in ("inscricoes", "hoje", "vagas", "elegiveis")
        },
        "cadastro_de_reserva": any(s["cadastro_de_reserva"] for s in acompanhadas),
        "territorio": _territorio(localidades, not com_distribuicao) if que_perguntam else None,
    }


# --- A distribuição por município ------------------------------------------------------------


def _omissoes(inscritos):
    """As ofertas sem distribuição, e se o Edital também não a tem — a regra da `100` (FR-2587)."""
    populacoes = {oferta_id: n for oferta_id, n in inscritos.items() if n > 0}
    pequenas, complementares, total = omitidos_por_complemento(populacoes, MINIMO_PARA_DETALHAR)
    return pequenas | complementares, total or not populacoes


def _localidades(acompanhados):
    """`{edital: {oferta: Counter({Municipio | resposta: n})}}`, só dos que perguntam.

    A fonte segue o lugar da pergunta, como no relatório (205, FR-10930): a inscrição, ou o primeiro
    Requerimento enviado, cujo endereço é texto e se confere contra a mesma lista.
    """
    onde = defaultdict(list)
    for edital, conteudo, _ in acompanhados:
        onde[pergunta.onde_se_pergunta(conteudo)].append(edital.pk)
    lugares = {
        edital_id: defaultdict(Counter)
        for fonte in (pergunta.NA_INSCRICAO, pergunta.NO_REQUERIMENTO)
        for edital_id in onde[fonte]
    }
    enviadas = Inscricao.objects.filter(status=Inscricao.Status.SUBMETIDA)
    if onde[pergunta.NA_INSCRICAO]:
        linhas = (
            enviadas.filter(edital_id__in=onde[pergunta.NA_INSCRICAO])
            .values_list(
                "edital_id",
                "profile_id",
                "residencia_especie",
                "residencia_codigo_ibge",
                "residencia_municipio",
                "residencia_uf",
            )
            .annotate(n=Count("id"))
            .order_by()
        )
        for edital_id, oferta_id, especie, codigo, nome, uf, n in linhas:
            lugar = (
                municipios.Municipio(codigo, nome, uf)
                if especie == residencia.MUNICIPIO
                else SEM_MUNICIPIO.get(especie, NAO_IDENTIFICADO)
            )
            lugares[edital_id][str(oferta_id)][lugar] += n
    if onde[pergunta.NO_REQUERIMENTO]:
        linhas = (
            enviadas.filter(edital_id__in=onde[pergunta.NO_REQUERIMENTO])
            .annotate(
                primeiro=FilteredRelation(
                    "requerimentos",
                    condition=Q(
                        requerimentos__requerimento_anterior__isnull=True,
                        requerimentos__status=nomes_do_requerimento.ENVIADO,
                    ),
                )
            )
            .values_list("edital_id", "profile_id", "primeiro__municipio", "primeiro__uf")
            .annotate(n=Count("id"))
            .order_by()
        )
        for edital_id, oferta_id, nome, uf, n in linhas:
            lugar = municipios.encontrar(uf or "", nome or "") or NAO_IDENTIFICADO
            lugares[edital_id][str(oferta_id)][lugar] += n
    return lugares


def _territorio(contagem, omitido):
    """A distribuição pronta para a tela, com o que é pequeno já somado (FR-13411)."""
    if omitido or sum(contagem.values()) < MINIMO_PARA_DETALHAR:
        return {"omitido": True}
    nomeados, outras, alcancados, no_es = [], 0, 0, 0
    respostas = Counter()
    for lugar, n in contagem.items():
        if not isinstance(lugar, municipios.Municipio):
            respostas[lugar] += n
            continue
        alcancados += 1
        no_es += lugar.uf == "ES"
        if n < MINIMO_PARA_DETALHAR:
            outras += n
            continue
        nomeados.append(
            {"codigo": lugar.codigo_ibge, "nome": lugar.nome, "uf": lugar.uf, "inscricoes": n}
        )
    nomeados.sort(key=lambda m: (-m["inscricoes"], municipios.normalizado(m["nome"]), m["uf"]))
    return {
        "omitido": False,
        "municipios_alcancados": alcancados,
        "alcancados_no_es": no_es,
        "municipios": nomeados,
        "outras_localidades": outras,
        FORA_DO_BRASIL: respostas[FORA_DO_BRASIL],
        PREFERE_NAO_INFORMAR: respostas[PREFERE_NAO_INFORMAR],
        NAO_IDENTIFICADO: respostas[NAO_IDENTIFICADO],
    }
