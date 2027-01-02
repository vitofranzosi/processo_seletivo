"""O quadro do atendimento à convocação: a consulta do endereço, as relações e as vizinhas (216).

**O que decide em que grupo a pessoa está é do domínio** (`convocacao/domain/atendimento.py`):
o comando do lote e a tela precisam da mesma resposta. O que mora aqui é como se consulta e se
desenha: os filtros, as colunas, os sinais, a página e quem vem antes e depois.

**Nenhuma consulta ao banco.** Tudo é lido das linhas que a leitura do recorte já montou, com a
situação da resposta anotada (`convocacao/application/resposta.py`).

**A consulta não autoriza nada** (R-004): ela só escolhe o que mostrar de quem a pessoa já lê, e o
endereço de volta é remontado daqui, nunca seguido como veio.
"""

from dataclasses import dataclass, field, replace
from urllib.parse import urlencode

from django.urls import reverse

from processo_seletivo.convocacao.domain import atendimento as a
from processo_seletivo.convocacao.domain import documentos as dominio_dos_documentos
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.ocupacao.domain import destinacao

POR_PAGINA = 25
#: Acima disto a matriz dá lugar à relação do que falta (FR-12112, D-004).
LIMITE_DE_COLUNAS = 7
#: Quantos nomes de documento ficam à vista na relação do que falta; os demais, recolhidos.
NOMES_A_VISTA = 2

QUALQUER = "qualquer"
TUDO, PARTE = "tudo", "parte"
POR_DOCUMENTOS = "documentos"
#: O aviso da convocação publicada que não saiu, ou que não se sabe se saiu (214, FR-11844).
NAO_SAIU = "nao_saiu"

# --- Os sinais (FR-12113, FR-12114, UX-3700) ------------------------------------------------------

NAO_ENVIADO = "nao_enviado"
A_ENVIAR = "a_enviar"
COMECADO = "comecado"
PENDENTE = "pendente"
ENVIADO = "enviado"
REENVIADO = "reenviado"
APROVEITADO = "aproveitado"
CONFORME = "conforme"
FACULTATIVO = "facultativo"
A_VERIFICAR = "a_verificar"
NAO_SE_APLICA = "nao_se_aplica"
NAO_EXIGIDO = "nao_exigido"
SEM_REGISTRO = "sem_registro"
FORA_DO_PORTAL = "fora_do_portal"
A_REGISTRAR = "a_registrar"
#: O formulário do Requerimento enviado (251, FR-15532): ele nunca passa por conferência, e o "ainda
#: não foi conferido" do documento o fazia parecer trabalho por fazer.
FORMULARIO = "formulario"


@dataclass(frozen=True)
class Sinal:
    """A marca, a palavra e o que ela quer dizer. **O ✓ é só de *conforme***: em conferência, ele se
    lê como aprovado, e "enviado" não é "aceito"."""

    codigo: str
    marca: str
    palavra: str
    explicacao: str = ""


SINAIS = {
    s.codigo: s
    for s in (
        Sinal(NAO_ENVIADO, "×", "Não enviado", "não chegou"),
        # Duas palavras, que quebram na coluna: com uma comprida, sete documentos rolavam a
        # página para o lado (SC-5904).
        Sinal(A_ENVIAR, "◷", "A enviar", "ainda não chegou, e a pessoa ainda pode enviar"),
        Sinal(COMECADO, "…", "Só começado", "rascunho não é envio"),
        Sinal(PENDENTE, "!", "Pendente", "conferido e devolvido"),
        Sinal(ENVIADO, "↑", "Enviado", "chegou, e ainda não foi conferido"),
        Sinal(FORMULARIO, "↑", "Enviado", "formulário do GPS, que não passa por conferência"),
        Sinal(REENVIADO, "↻", "Reenviado", "corrigido, e ainda não foi conferido"),
        Sinal(APROVEITADO, "⤷", "Da inscrição", "aproveitado, e ainda não foi conferido"),
        Sinal(CONFORME, "✓", "Conforme", "conferido e aceito"),
        Sinal(FACULTATIVO, "○", "Facultativo", "não enviado, e não faz falta"),
        Sinal(A_VERIFICAR, "?", "A verificar", "só a comissão sabe se é devido"),
        Sinal(NAO_SE_APLICA, "—", "Não se aplica", "por conferência da comissão"),
        Sinal(NAO_EXIGIDO, "—", "Não exigido", "o Edital não o pede a esta pessoa"),
        Sinal(SEM_REGISTRO, "—", "Lista incompleta", "por falha do registro da convocação"),
        Sinal(FORA_DO_PORTAL, "↗", "Fora do portal", "o Edital manda entregar em outro lugar"),
        # A única entrega de fora que o sistema espera (242, FR-14482).
        Sinal(A_REGISTRAR, "✎", "Falta registrar", "o aceite espera pela assinatura"),
    )
}


def recebe_arquivo(linha):
    """Se o que se pede a esta pessoa chega pelo portal (217). Sem documentos, nada muda."""
    documentos = _documentos(linha)
    return documentos is None or getattr(documentos, "recebe_arquivo", True)


def sinal_do_item(lido, *, recebe=True):
    """O sinal de um item da lista da pessoa, ou *não exigido* quando ele não está nela.

    **"Não enviado" é falso onde o portal não recebe** (217, FR-12057): quem levou o documento ao
    balcão atendeu, e o sistema não o viu.
    """
    if lido is None or lido.item.situacao == dominio_dos_documentos.NAO_SE_APLICA:
        return SINAIS[NAO_EXIGIDO]
    if lido.estado == nomes.ITEM_A_APRESENTAR:
        if not recebe:
            return SINAIS[A_REGISTRAR if lido.e_a_assinatura else FORA_DO_PORTAL]
        if not lido.obrigatorio:
            return SINAIS[FACULTATIVO]
        return SINAIS[A_VERIFICAR if lido.condicional else NAO_ENVIADO]
    if lido.estado == nomes.ITEM_RECEBIDO:
        # O aproveitamento grava apresentação sem arquivo: não é envio da pessoa nesta chamada.
        vigente = lido.vigente
        return SINAIS[APROVEITADO if vigente is not None and not vigente.arquivo else ENVIADO]
    return SINAIS[
        {
            nomes.ITEM_PENDENTE: PENDENTE,
            nomes.ITEM_COMPLEMENTADO: REENVIADO,
            nomes.ITEM_CONFORME: CONFORME,
            nomes.ITEM_NAO_SE_APLICA: NAO_SE_APLICA,
        }[lido.estado]
    ]


def sinal_do_requerimento(requerimento):
    if not requerimento.pedido_na_chamada:
        return SINAIS[NAO_EXIGIDO]
    if requerimento.enviado:
        return SINAIS[FORMULARIO]
    return SINAIS[COMECADO if requerimento.comecado else NAO_ENVIADO]


def _no_prazo(sinal, linha):
    """O que a tela mostra de quem ainda pode enviar (290, FR-19609).

    **Só o desenho.** As contas, os filtros e o passo continuam lendo *Não enviado*: a pessoa deve o
    documento, e é por isso que a relação a traz. Mas o vermelho aparecia segundos depois da
    convocação, com catorze dias pela frente, e dizia atraso onde não havia nenhum. De quem
    renunciou não se espera mais nada, e o sinal fica como era.
    """
    corre = linha.get("renuncia") is None and linha["estado"] in (
        nomes.CONVOCADO_PRAZO_EM_CURSO,
        nomes.CONVOCADO_PRAZO_NAO_INICIADO,
    )
    return SINAIS[A_ENVIAR] if corre and sinal.codigo == NAO_ENVIADO else sinal


def nao_chegou(lido, *, recebe=True):
    """O item devido que a pessoa não enviou — também o que a comissão deu por pendente sem
    arquivo nenhum."""
    if lido is None or not recebe:
        return False
    if sinal_do_item(lido).codigo == NAO_ENVIADO:
        return True
    return lido.estado == nomes.ITEM_PENDENTE and lido.obrigatorio and not lido.apresentacoes


# --- A consulta (FR-12120, FR-12121) --------------------------------------------------------------


@dataclass(frozen=True)
class Consulta:
    """O que o endereço pede. Vazia, abre o primeiro grupo com pessoas."""

    grupo: str = ""
    passos: tuple = ()
    entrega: str = ""
    falta: str = ""
    pendente: str = ""
    requerimento: str = ""
    aviso: str = ""
    q: str = ""
    ordem: str = ""
    pagina: int = 1

    @property
    def vazia(self):
        return not (self.grupo or self.passos or self.filtra)

    @property
    def filtra(self):
        """Se algo além do grupo e do passo restringe a relação."""
        return bool(
            self.entrega or self.falta or self.pendente or self.requerimento or self.aviso or self.q
        )

    def com(self, **mudancas):
        """A mesma consulta com algo trocado, da primeira página."""
        return replace(self, **{"pagina": 1, **mudancas})

    def pares(self):
        pares = [("grupo", self.grupo), *(("passo", passo) for passo in self.passos)]
        pares += [
            (campo, getattr(self, campo))
            for campo in ("entrega", "falta", "pendente", "requerimento", "aviso", "q", "ordem")
        ]
        if self.pagina > 1:
            pares.append(("pagina", str(self.pagina)))
        return [(campo, valor) for campo, valor in pares if valor]


#: Todas as convocações sem desfecho, em qualquer grupo.
EM_ABERTO = Consulta(passos=tuple(p for p in a.PASSOS if p not in (a.DECIDIDO, a.REVER)))


#: As que só se decidem abrindo a pessoa: as vencidas que nenhum lote alcança, e as prontas que o do
#: aceite não alcança (251). A de conferir tem providência própria.
A_DECIDIR = Consulta(grupo=a.INDIVIDUAL, passos=(a.DECIDIR, a.PRONTA))

#: A situação do prazo, nas palavras da razão da vaga (FR-12154). O que não está aqui corre.
PRAZO_DA_CHAMADA = {
    nomes.CONVOCADO_VENCIMENTO_DECORRIDO: destinacao.VENCIDO,
    nomes.CONVOCADO_PRAZO_NAO_INICIADO: destinacao.NAO_COMUNICADA,
}


def url_das_sem_desfecho(edital, marco_id, lista_id):
    """Quem foi chamado para a vaga e ainda não tem desfecho: o que a razão da vaga só conta."""
    base = reverse("interface:convocacao", args=[edital.id, marco_id])
    return endereco(base, lista_id, EM_ABERTO) + "#chamadas"


def ler(dados):
    """`(Consulta, [aviso])` do pedido. O que não se reconhece é ignorado, e dito."""
    avisos = []

    def um_de(campo, admitidos, rotulo):
        valor = (dados.get(campo) or "").strip()
        if valor and valor not in admitidos:
            avisos.append(f"O filtro por {rotulo} do endereço não existe, e foi ignorado.")
            return ""
        return valor

    pedidos = [passo.strip() for passo in dados.getlist("passo") if passo.strip()]
    passos = tuple(passo for passo in a.PASSOS if passo in pedidos)
    if len(passos) < len(set(pedidos)):
        avisos.append("O filtro por próximo passo do endereço não existe, e foi ignorado.")
    pagina = (dados.get("pagina") or "").strip()
    consulta = Consulta(
        grupo=um_de("grupo", a.GRUPOS, "situação"),
        passos=passos,
        entrega=um_de("entrega", (TUDO, PARTE), "entrega"),
        falta=(dados.get("falta") or "").strip()[:200],
        pendente=(dados.get("pendente") or "").strip()[:200],
        requerimento=um_de("requerimento", (ENVIADO, NAO_ENVIADO, COMECADO), "Requerimento"),
        aviso=um_de("aviso", (NAO_SAIU,), "aviso"),
        q=(dados.get("q") or "").strip()[:100],
        ordem=POR_DOCUMENTOS if dados.get("ordem") == POR_DOCUMENTOS else "",
        pagina=int(pagina) if pagina.isdecimal() and 0 < len(pagina) < 7 and int(pagina) else 1,
    )
    return consulta, avisos


def endereco(base, lista_id, consulta=None, **outros):
    """`base` com a lista e a consulta. É a única função que escreve endereço de relação."""
    pares = [("lista", str(lista_id))] if lista_id else []
    pares += consulta.pares() if consulta is not None else []
    pares += [(campo, str(valor)) for campo, valor in outros.items() if valor]
    return f"{base}?{urlencode(pares)}" if pares else base


# --- A relação ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Coluna:
    """Um documento pedido a alguém do grupo, ou o Requerimento (`chave` vazia)."""

    chave: str
    nome: str
    sem_enviar: int = 0
    pendentes: int = 0

    #: Se ninguém do grupo o entrega pelo portal (217): "ninguém devendo" seria afirmar demais.
    fora_do_portal: bool = False

    @property
    def requerimento(self):
        return not self.chave


#: Até este número, a relação se lê sem filtrar.
POUCAS_PESSOAS = 20


@dataclass
class Quadro:
    consulta: Consulta
    grupos: list
    passos: list
    colunas: list
    modo: str
    total: int
    filtradas: list
    linhas: list
    pagina: int
    paginas: int
    legenda: list
    avisos: list
    alcancadas: int
    comecados: int = 0
    cabecalho: list = field(default_factory=list)
    urls: dict = field(default_factory=dict)

    @property
    def vazio(self):
        return not sum(grupo["quantas"] for grupo in self.grupos)

    @property
    def grupos_a_mostrar(self):
        """Os que têm gente, e o que a pessoa abriu; nenhum quando só há um, que o título já diz.

        O grupo vazio não informa nada que a ausência dele não diga (263, FR-16710): a soma dos
        mostrados é sempre a de pessoas convocadas.
        """
        com_gente = [g for g in self.grupos if g["quantas"] or g["aberto"]]
        # Filtrado por passo, sem grupo no endereço, o cartão é a volta à relação inteira.
        return com_gente if len(com_gente) > 1 or not self.consulta.grupo else []

    @property
    def filtros_abertos(self):
        """Com poucas pessoas, a relação inteira cabe na vista, e o filtro espera ser pedido."""
        return self.consulta.filtra or self.total > POUCAS_PESSOAS

    @property
    def filtravel(self):
        """Os filtros só servem onde as pessoas diferem no que enviaram (FR-12120)."""
        return self.modo in (MATRIZ, O_QUE_FALTA)

    @property
    def titulo(self):
        return titulo(
            replace(
                self.consulta, entrega="", falta="", pendente="", requerimento="", aviso="", q=""
            )
        )

    @property
    def inicio(self):
        return (self.pagina - 1) * POR_PAGINA


MATRIZ, O_QUE_FALTA, COMPACTA, SITUACAO = "matriz", "falta", "compacta", "situacao"
#: As prontas (251, UX-4401): ninguém ali deve nada, e nem a matriz nem os filtros têm o que dizer.
CONFIRMAR = "confirmar"

NOME_DO_REQUERIMENTO = "Requerimento de Matrícula"
#: O que a pessoa preenche no GPS, e não o arquivo que o Edital pode pedir com o mesmo nome (251).
NOME_DO_FORMULARIO = f"{NOME_DO_REQUERIMENTO} (formulário do GPS)"


def _nome_do_documento(nome):
    """O nome publicado; o do documento que repete o do formulário diz que é o arquivo."""
    repete = nome.strip().casefold() == NOME_DO_REQUERIMENTO.casefold()
    return f"{nome} (arquivo anexado)" if repete else nome


def classificar(linhas):
    """Anota `linha["atendimento"]`. Idempotente, como a anotação da resposta."""
    for linha in linhas:
        if "atendimento" not in linha:
            linha["atendimento"] = a.classificar(linha)
    return linhas


def _itens(linha):
    """Os itens pedidos. Quem renunciou ou tem desfecho não tem resposta a derivar, e continua tendo
    a lista e o que enviou: sem ela, a matriz dizia "Não exigido" de documento já conforme."""
    documentos = _documentos(linha)
    return {chave_do_item(lido): lido for lido in documentos.pedidos} if documentos else {}


def _documentos(linha):
    resposta = linha.get("resposta")
    return resposta.documentos if resposta is not None else linha.get("documentos")


def _ainda_deve(linha):
    """Se o que falta desta pessoa ainda se cobra: não de quem renunciou, nem depois do desfecho."""
    return linha.get("resposta") is not None


def chave_do_item(lido):
    """**A chave do documento, e não o identificador** (R-005): ela é única por Edital e atravessa
    a Retificação; o identificador é de uma versão."""
    return lido.item.chave or str(getattr(lido.item, "requisito_id", ""))


def _incompleta(linha):
    resposta = linha.get("resposta")
    # Mandada atender por outro meio, também não se sabe — e a lista dela está inteira (214).
    return (
        resposta is not None
        and resposta.situacao == respostas.INDETERMINADA
        and not resposta.atende_por_outro_meio
    )


def _requerimento(linha):
    resposta = linha.get("resposta")
    if resposta is not None:
        return resposta.requerimento
    return linha.get("requerimento") or respostas.SEM_REQUERIMENTO


def enviou_tudo(linha):
    recebe = recebe_arquivo(linha)
    return not any(nao_chegou(x, recebe=recebe) for x in _itens(linha).values()) and not (
        _requerimento(linha).falta_na_chamada
    )


def colunas(linhas):
    """As colunas de um grupo: os documentos, na ordem do Edital, e o Requerimento."""
    lidos = {}
    for linha in linhas:
        for chave, lido in _itens(linha).items():
            lidos.setdefault(chave, []).append((lido, _ainda_deve(linha), recebe_arquivo(linha)))
    # O nome e a posição são os da versão mais nova entre as pessoas do grupo.
    novos = {
        chave: max(
            (lido for lido, *_ in varios),
            key=lambda lido: str(getattr(lido.item, "gravada_em", "") or ""),
        )
        for chave, varios in lidos.items()
    }
    saida = []
    for chave in sorted(novos, key=lambda c: (novos[c].requisito.get("order") or 0, c)):
        do_documento = [(lido, recebe) for lido, deve, recebe in lidos[chave] if deve]
        mais_novo = novos[chave]
        saida.append(
            Coluna(
                chave,
                _nome_do_documento(mais_novo.nome),
                sem_enviar=sum(
                    1 for lido, recebe in do_documento if nao_chegou(lido, recebe=recebe)
                ),
                pendentes=sum(1 for x, _ in do_documento if x.estado == nomes.ITEM_PENDENTE),
                fora_do_portal=not any(recebe for *_, recebe in lidos[chave]),
            )
        )
    pedidos = [
        (_requerimento(linha), _ainda_deve(linha))
        for linha in linhas
        if _requerimento(linha).pedido_na_chamada
    ]
    if pedidos:
        saida.append(
            Coluna(
                "",
                NOME_DO_FORMULARIO,
                sem_enviar=sum(1 for pedido, deve in pedidos if deve and not pedido.enviado),
            )
        )
    return saida


def _cabe(linha, consulta):
    """Se a pessoa cabe na consulta, grupo e passo inclusive. Os filtros se somam."""
    atendimento = linha["atendimento"]
    if consulta.grupo and atendimento.grupo != consulta.grupo:
        return False
    if consulta.passos and not atendimento.filtros & set(consulta.passos):
        return False
    itens = _itens(linha)
    # A contagem do cabeçalho é só de quem ainda deve, e a relação que ela abre também.
    cobra = consulta.falta or consulta.pendente or consulta.requerimento in (NAO_ENVIADO, COMECADO)
    if cobra and not _ainda_deve(linha):
        return False
    if consulta.falta and not nao_chegou(itens.get(consulta.falta), recebe=recebe_arquivo(linha)):
        return False
    if consulta.pendente:
        pendentes = {c for c, lido in itens.items() if lido.estado == nomes.ITEM_PENDENTE}
        if not (pendentes if consulta.pendente == QUALQUER else pendentes & {consulta.pendente}):
            return False
    if consulta.entrega and (consulta.entrega == TUDO) != enviou_tudo(linha):
        return False
    if consulta.requerimento:
        requerimento = _requerimento(linha)
        if not requerimento.pedido_na_chamada:
            return False
        if consulta.requerimento == ENVIADO and not requerimento.enviado:
            return False
        if consulta.requerimento == NAO_ENVIADO and requerimento.enviado:
            return False
        if consulta.requerimento == COMECADO and not requerimento.comecado:
            return False
    if consulta.aviso and not aviso_que_nao_saiu(linha):
        return False
    if consulta.q:
        procurado = consulta.q.casefold()
        inscricao = linha["inscricao"]
        if procurado not in f"{inscricao['nome']} {inscricao['protocolo']}".casefold():
            return False
    return True


def aviso_que_nao_saiu(linha):
    """Se o aviso desta convocação pede atenção (214, FR-11844): só com ela ainda em curso.

    `envio` é anotado por quem leu o registro (`convocacao/application/situacao_dos_avisos.py`).
    """
    envio = linha.get("envio")
    em_curso = linha["desfecho"] is None and linha.get("renuncia") is None
    return em_curso and envio is not None and envio.pede_atencao


def filtrar(linhas, consulta):
    """As pessoas da consulta, na ordem das linhas. **A contagem de quem aponta para uma relação sai
    daqui** (FR-12150, FR-12151), e por isso é a do destino."""
    return [linha for linha in classificar(linhas) if _cabe(linha, consulta)]


_ROTULO_DO_PASSO = {
    a.CONFERIR: "Conferir documentos",
    a.PRONTA: "Pronta para o desfecho",
    a.DECIDIR: "Decidir o caso",
    a.NADA_A_FAZER: "Registrar o resultado",
    a.RENUNCIA: "Registrar a renúncia",
    a.REFAZER: "Refazer a conferência",
    a.REGISTRAR: "Registrar o não atendimento",
    a.COMUNICAR: "Comunicar a convocação",
    a.PENDENCIA: "Aguardando correção",
    a.DOCUMENTOS: "Aguardando documentos",
    a.REQUERIMENTO: "Aguardando o Requerimento",
    a.RESPOSTA: "Aguardando a resposta",
    a.REVER: "Rever o não atendimento",
    a.DECIDIDO: "Com desfecho",
}
_GRUPO = {
    a.PRONTAS: ("Prontas para confirmação", "tudo recebido e conferido; cabem no registro em lote"),
    a.INDIVIDUAL: ("Decidir uma a uma", "enviaram algo, ou pedem a decisão da comissão"),
    a.SEM_ENVIO: ("Sem nenhum envio", "cabem no registro em lote"),
    a.EM_CURSO: ("Prazo em curso", "ainda podem enviar"),
    a.NAO_INICIADO: ("Prazo não iniciado", "a convocação ainda não foi comunicada"),
    a.DECIDIDA: ("Decididas", "já têm desfecho"),
}


#: Por que o aceite da pronta se registra um a um (251, FR-15502, FR-15503).
_FORA_DO_LOTE = {
    a.REGULARIZAR: "tudo conferido; convocada para regularizar",
    a.REABERTA: "tudo conferido; reaberta pela comissão",
    a.LISTA_INCOMPLETA: "lista de documentos incompleta",
    a.NADA_ENTREGUE: "nada exigido, e nada entregue",
    a.OUTRA_LISTA: "tem aceite por outra lista do curso",
    a.VAGA_DESTINADA: "a vaga desta lista já foi para a ampla concorrência",
    a.SEM_VAGA_PARA_TODAS: "tudo conferido, e há mais pessoas do que vagas",
}


def rotulo_do_passo(passo):
    return _ROTULO_DO_PASSO[passo]


def titulo(consulta):
    """O nome da relação, para o "Voltar a" da página da pessoa."""
    if consulta.passos == EM_ABERTO.passos and not consulta.grupo:
        return "Todas sem desfecho" + (", com filtro" if consulta.filtra else "")
    partes = [_ROTULO_DO_PASSO[passo] for passo in consulta.passos]
    if not partes:
        partes = [_GRUPO[consulta.grupo][0]] if consulta.grupo else ["Todas as convocadas"]
    return " e ".join(partes) + (", com filtro" if consulta.filtra else "")


def montar(linhas, consulta, avisos=()):
    """O quadro do recorte para a consulta: grupos, colunas, relação e página."""
    avisos = list(avisos)
    classificar(linhas)
    por_grupo = {
        grupo: [x for x in linhas if x["atendimento"].grupo == grupo] for grupo in a.GRUPOS
    }
    if consulta.vazia:
        aberto = next((grupo for grupo in a.GRUPOS if por_grupo[grupo]), a.INDIVIDUAL)
        consulta = replace(consulta, grupo=aberto)
    base = por_grupo[consulta.grupo] if consulta.grupo else linhas
    do_grupo = colunas(base)
    consulta, avisos = _sem_filtro_vencido(consulta, do_grupo, avisos)
    filtradas = filtrar(linhas, consulta)
    paginas = max(1, -(-len(filtradas) // POR_PAGINA))
    pagina = min(consulta.pagina, paginas)
    consulta = replace(consulta, pagina=pagina)
    visiveis = filtradas[(pagina - 1) * POR_PAGINA : pagina * POR_PAGINA]
    modo = _modo(consulta, do_grupo)
    presentes = set()
    for linha in visiveis:
        _desenhar(linha, do_grupo, presentes)
    quantos = {
        passo: sum(1 for linha in base if passo in linha["atendimento"].filtros)
        for passo in a.PASSOS
    }
    # Os passos só ajudam onde há mais de um: num grupo de um passo só, repetiriam o título.
    com_gente = [passo for passo in a.PASSOS if quantos[passo]]
    passos = (
        [
            {
                "codigo": passo,
                "rotulo": _ROTULO_DO_PASSO[passo],
                "quantas": quantos[passo],
                "aberto": consulta.passos == (passo,),
                "consulta": consulta.com(passos=(passo,)),
            }
            for passo in com_gente
        ]
        if consulta.grupo in (a.INDIVIDUAL, a.EM_CURSO) and len(com_gente) > 1
        else []
    )
    return Quadro(
        consulta=consulta,
        grupos=[
            {
                "codigo": grupo,
                "titulo": _GRUPO[grupo][0],
                "frase": _GRUPO[grupo][1],
                "quantas": len(por_grupo[grupo]),
                "por_conferir": sum(1 for x in por_grupo[grupo] if x["atendimento"].por_conferir)
                if grupo == a.EM_CURSO
                else 0,
                "aberto": consulta.grupo == grupo,
                "consulta": Consulta(grupo=grupo, ordem=consulta.ordem),
            }
            for grupo in a.GRUPOS
        ],
        passos=passos,
        colunas=do_grupo,
        modo=modo,
        total=len(base)
        if not consulta.passos
        else sum(1 for x in base if x["atendimento"].filtros & set(consulta.passos)),
        filtradas=filtradas,
        linhas=visiveis,
        pagina=pagina,
        paginas=paginas,
        legenda=[s for s in SINAIS.values() if s.codigo in presentes] if modo == MATRIZ else [],
        avisos=avisos,
        alcancadas=len(por_grupo[a.SEM_ENVIO]),
        comecados=sum(1 for x in por_grupo[a.SEM_ENVIO] if _requerimento(x).comecado),
    )


def _sem_filtro_vencido(consulta, do_grupo, avisos):
    """O filtro por documento que ninguém do grupo tem na lista sai, com a razão dita."""
    chaves = {coluna.chave for coluna in do_grupo if coluna.chave}
    for campo in ("falta", "pendente"):
        valor = getattr(consulta, campo)
        if valor and valor not in chaves and not (campo == "pendente" and valor == QUALQUER):
            consulta = replace(consulta, **{campo: ""})
            avisos.append(
                "O filtro por documento não vale mais: ninguém nesta relação tem esse documento na "
                "lista."
            )
    return consulta, avisos


def _modo(consulta, do_grupo):
    if consulta.grupo == a.PRONTAS:
        return CONFIRMAR
    if consulta.grupo == a.SEM_ENVIO:
        return COMPACTA
    if consulta.grupo in (a.NAO_INICIADO, a.DECIDIDA) or not do_grupo:
        return SITUACAO
    return MATRIZ if len(do_grupo) <= LIMITE_DE_COLUNAS else O_QUE_FALTA


def _desenhar(linha, do_grupo, presentes):
    """Os sinais e os resumos de uma linha visível."""
    itens = _itens(linha)
    requerimento = _requerimento(linha)
    incompleta = _incompleta(linha)
    linha["celulas"] = []
    for coluna in do_grupo:
        if coluna.requerimento:
            sinal = sinal_do_requerimento(requerimento)
        elif incompleta and coluna.chave not in itens:
            sinal = SINAIS[SEM_REGISTRO]
        else:
            sinal = sinal_do_item(itens.get(coluna.chave), recebe=recebe_arquivo(linha))
        sinal = _no_prazo(sinal, linha)
        presentes.add(sinal.codigo)
        linha["celulas"].append({"coluna": coluna, "sinal": sinal, "falta": _se_ve(sinal)})
    linha["entrega"] = entrega(linha)
    linha["passo_do_quadro"] = _ROTULO_DO_PASSO[linha["atendimento"].passo]
    linha["sem_vencimento"] = (
        linha["atendimento"].grupo == a.EM_CURSO and linha["convocacao"].vencimento is None
    )


def _se_ve(sinal):
    """No estreito só fica o que falta ou está pendente (UX-3705)."""
    return sinal.codigo in (NAO_ENVIADO, A_ENVIAR, PENDENTE, COMECADO, A_VERIFICAR, SEM_REGISTRO)


def entrega(linha):
    """`{enviados, devidos, faltam, pendentes}`: o que a relação do que falta diz de uma pessoa.

    Devido é o obrigatório de que se sabe que a pessoa o deve, e o Requerimento, quando pedido na
    convocação. O facultativo e o que está sob condição não contam de lado nenhum.
    """
    recebe = recebe_arquivo(linha)
    lidos = [
        lido
        for lido in _itens(linha).values()
        if lido.obrigatorio
        and sinal_do_item(lido, recebe=recebe).codigo
        not in (A_VERIFICAR, FORA_DO_PORTAL, A_REGISTRAR)
    ]
    faltam = [lido.nome for lido in lidos if nao_chegou(lido, recebe=recebe)]
    pendentes = [
        lido.nome
        for lido in _itens(linha).values()
        if lido.estado == nomes.ITEM_PENDENTE and not nao_chegou(lido, recebe=recebe)
    ]
    requerimento = _requerimento(linha)
    devidos = len(lidos) + (1 if requerimento.pedido_na_chamada else 0)
    if requerimento.falta_na_chamada:
        faltam.append(
            "Requerimento de Matrícula" + (" (só começado)" if requerimento.comecado else "")
        )
    return {
        "documentos": len(lidos),
        # O que falta vir por outro lugar, que nenhuma conta daqui alcança (217).
        "fora_do_portal": any(
            sinal_do_item(lido, recebe=recebe).codigo in (FORA_DO_PORTAL, A_REGISTRAR)
            for lido in _itens(linha).values()
        ),
        "enviados": devidos - len(faltam),
        "devidos": devidos,
        "faltam": faltam[:NOMES_A_VISTA],
        "mais": faltam[NOMES_A_VISTA:],
        "pendentes": pendentes,
        "comecado": requerimento.comecado and requerimento.pedido_na_chamada,
        "requerimento": requerimento if requerimento.pedido_na_chamada else None,
        "a_conferir": len(linha["resposta"].documentos.aguardando_conferencia)
        if linha.get("resposta") is not None
        else 0,
    }


# --- Os endereços e as ações, para o template -----------------------------------------------------


def caso_a_decidir(linha):
    """Por que a vencida fica fora do lote e pede decisão (211, FR-11511). Sem isso, "Decidir"
    mandaria abrir a pessoa para descobrir."""
    if linha.get("reaberta"):
        return "reaberta pela comissão"
    resposta = linha["resposta"]
    casos = [
        nome
        for nome, vale in (
            ("entrega incompleta", resposta.entrega_incompleta),
            ("documentação desconforme", resposta.documentacao_desconforme),
        )
        if vale
    ]
    if casos:
        return " e ".join(casos)
    if resposta.situacao == respostas.SEM_EXIGENCIA:
        return "nada exigido pelo sistema"
    if resposta.situacao == respostas.NADA_A_ATENDER:
        return "nada a fazer, pela convocação"
    if resposta.atende_por_outro_meio:
        return "atendimento por outro meio, por verificar"
    if resposta.situacao == respostas.INDETERMINADA:
        return "lista de documentos incompleta"
    if resposta.condicao_a_verificar:
        return "exigência sob condição, por verificar"
    return ""


def acao(linha, *, pode_emitir, confere, da_pessoa, dos_documentos):
    """`{rotulo, url, caso}` da linha: a ação do passo para quem a pratica, e "Ver" para os demais.

    Nenhum link leva a uma recusa (FR-12161): a página da pessoa se abre a todos os que leem o
    quadro; a dos documentos, só a quem confere.
    """
    passo = linha["atendimento"].passo
    ver = {"rotulo": "Ver", "url": da_pessoa, "caso": "", "faz": False}
    if a.CONFERIR in linha["atendimento"].filtros and confere:
        quantos = len(linha["resposta"].documentos.aguardando_conferencia)
        return {**ver, "rotulo": f"Conferir {quantos}", "url": dos_documentos, "faz": True}
    if passo == a.REFAZER and confere:
        return {**ver, "rotulo": "Refazer a conferência", "url": dos_documentos, "faz": True}
    if not pode_emitir:
        return ver
    if passo == a.PRONTA:
        caso = _FORA_DO_LOTE.get(a.impedimento_do_lote(linha), "")
        return {**ver, "rotulo": "Registrar desfecho", "caso": caso, "faz": True}
    if passo == a.REVER:
        return {**ver, "rotulo": "Rever", "faz": True}
    if passo == a.RENUNCIA:
        return {**ver, "rotulo": "Registrar a renúncia", "faz": True}
    if passo == a.NADA_A_FAZER:
        caso = caso_a_decidir(linha)
        return {**ver, "rotulo": "Registrar desfecho", "caso": caso, "faz": True}
    if passo == a.DECIDIR:
        caso = caso_a_decidir(linha)
        return {**ver, "rotulo": "Decidir", "caso": caso, "faz": True}
    return ver


def enderecar(quadro, base, lista_id):
    """Põe os endereços no quadro. O template não monta endereço nenhum."""

    def url(consulta):
        return endereco(base, lista_id, consulta) + "#chamadas"

    for item in (*quadro.grupos, *quadro.passos):
        item["url"] = url(item["consulta"])
    consulta = quadro.consulta
    quadro.cabecalho = [
        {
            "coluna": coluna,
            # No lugar dos outros filtros: a contagem é do grupo, e o destino precisa ser dela.
            "url_da_falta": url(
                Consulta(
                    grupo=consulta.grupo,
                    passos=() if consulta.grupo else consulta.passos,
                    falta=coluna.chave,
                    requerimento="" if coluna.chave else NAO_ENVIADO,
                    ordem=consulta.ordem,
                )
            ),
            "url_da_pendencia": url(
                Consulta(
                    grupo=consulta.grupo,
                    passos=() if consulta.grupo else consulta.passos,
                    pendente=coluna.chave,
                    ordem=consulta.ordem,
                )
            ),
        }
        for coluna in quadro.colunas
    ]
    quadro.urls = {
        # O filtro sai, e o passo escolhido fica: "11 de 81" era contado dentro dele.
        "limpar": url(Consulta(grupo=consulta.grupo, passos=consulta.passos, ordem=consulta.ordem)),
        "todos_os_passos": url(consulta.com(passos=())),
        "anterior": url(replace(consulta, pagina=quadro.pagina - 1)) if quadro.pagina > 1 else "",
        "proxima": url(replace(consulta, pagina=quadro.pagina + 1))
        if quadro.pagina < quadro.paginas
        else "",
        "por_documentos": url(consulta.com(ordem=POR_DOCUMENTOS)),
        "na_ordem": url(consulta.com(ordem="")),
        "base": base,
    }
    return quadro


def pedidos_em_comum(linhas):
    """O que foi pedido a todas, e o que cada uma devia a mais (FR-12143). Anota `entrega` e
    `a_mais` nas linhas."""
    devidos = []
    for linha in linhas:
        linha["entrega"] = entrega(linha)
        devidos.append(
            {
                chave: lido.nome
                for chave, lido in _itens(linha).items()
                if lido.obrigatorio and sinal_do_item(lido).codigo != A_VERIFICAR
            }
        )
    comuns = set.intersection(*(set(d) for d in devidos)) if devidos else set()
    for linha, dela in zip(linhas, devidos, strict=True):
        linha["a_mais"] = [nome for chave, nome in dela.items() if chave not in comuns]
    return {
        "pedidos_a_todas": [nome for chave, nome in devidos[0].items() if chave in comuns]
        if devidos
        else [],
        "requerimento_a_todas": bool(linhas)
        and all(_requerimento(linha).pedido_na_chamada for linha in linhas),
        "com_mais": sum(1 for linha in linhas if linha["a_mais"]),
    }


def itens_da_pessoa(linha):
    """Os itens pedidos, com o sinal e o motivo da pendência, para a página da pessoa (FR-12131)."""
    documentos = _documentos(linha)
    itens = [
        {
            "nome": _nome_do_documento(lido.nome),
            "sinal": _no_prazo(sinal_do_item(lido, recebe=recebe_arquivo(linha)), linha),
            "motivo": lido.conferencia.motivo
            if lido.estado == nomes.ITEM_PENDENTE and lido.conferencia is not None
            else "",
        }
        for lido in (documentos.pedidos if documentos is not None else ())
    ]
    if _requerimento(linha).pedido_na_chamada:
        itens.append(
            {
                "nome": NOME_DO_FORMULARIO,
                "sinal": _no_prazo(sinal_do_requerimento(_requerimento(linha)), linha),
                "motivo": "",
            }
        )
    return itens


# --- As vizinhas (FR-12132, FR-12133) -------------------------------------------------------------


def vizinhas(linhas, consulta, convocacao_id, *, proxima_id=None):
    """A anterior e a seguinte **da relação**, e a posição da pessoa nela.

    `proxima_id` é a que a página mostrava antes do ato. **Fixada ao abrir** (R-004): na ordem por
    documentos, a pessoa decidida vai para o fim, e "a seguinte a ela" deixaria de existir. Se a
    fixada não cabe mais na relação, vale a primeira que cabe depois dela.
    """
    classificar(linhas)
    posicoes = {str(linha["convocacao"].id): i for i, linha in enumerate(linhas)}
    aqui = posicoes.get(str(convocacao_id))
    if aqui is None:
        return {"anterior": None, "seguinte": None, "posicao": None, "total": 0}
    cabem = [i for i, linha in enumerate(linhas) if _cabe(linha, consulta)]
    partida = posicoes.get(str(proxima_id)) if proxima_id else None
    depois = aqui + 1 if partida is None else partida
    seguinte = next((i for i in cabem if i >= depois and i != aqui), None)
    anterior = next((i for i in reversed(cabem) if i < aqui), None)
    return {
        "anterior": linhas[anterior] if anterior is not None else None,
        "seguinte": linhas[seguinte] if seguinte is not None else None,
        "posicao": cabem.index(aqui) + 1 if aqui in cabem else None,
        "total": len(cabem),
    }


__all__ = [
    "A_DECIDIR",
    "COMPACTA",
    "CONFIRMAR",
    "EM_ABERTO",
    "LIMITE_DE_COLUNAS",
    "MATRIZ",
    "NAO_SAIU",
    "O_QUE_FALTA",
    "POR_PAGINA",
    "PRAZO_DA_CHAMADA",
    "QUALQUER",
    "SINAIS",
    "SITUACAO",
    "Coluna",
    "Consulta",
    "Quadro",
    "Sinal",
    "acao",
    "aviso_que_nao_saiu",
    "chave_do_item",
    "classificar",
    "colunas",
    "enderecar",
    "endereco",
    "entrega",
    "enviou_tudo",
    "filtrar",
    "itens_da_pessoa",
    "ler",
    "montar",
    "nao_chegou",
    "pedidos_em_comum",
    "recebe_arquivo",
    "rotulo_do_passo",
    "sinal_do_item",
    "sinal_do_requerimento",
    "titulo",
    "url_das_sem_desfecho",
    "vizinhas",
]
