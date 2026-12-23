"""Quando o requerimento é exigível, quando está disponível, e quando já foi enviado.

**Por que isto é domínio, e não tela.** A Constituição, no Princípio IV: *"Regras que afetem
direitos, elegibilidade, documentação (…) DEVEM residir e ser verificadas no domínio/backend.
Validações no frontend PODEM melhorar a experiência, mas **NÃO são fronteira de segurança**"*. Uma
disponibilidade que só a tela conhece é regra de domínio morando na tela — e o `POST` que chega sem
passar por ela não encontra nada que o recuse.

**Duas perguntas, e não uma — e a repartição não é estilo.** `convocacao` importa `inscricoes`: a
`Convocacao` aponta a `Inscricao`. Se a submissão da inscrição consultasse a política inteira,
`inscricoes` alcançaria `convocacao` e o ciclo `inscricoes → requerimentos → convocacao →
inscricoes` se fecharia. Nenhum teste o proíbe hoje — `A_MONTANTE` de
`test_dependencia_da_convocacao` é `("ocupacao", "classificacao", "resultados")` —, mas este
repositório mantém duas varreduras dedicadas a sentido de import, e fechar ciclo com elas por perto
é escolher o defeito que elas existem para impedir.

A saída é que a submissão pergunta **menos**: no instante em que alguém submete uma inscrição, o
ramo da convocação nunca se aplica — não há chamada para quem ainda não se inscreveu.
`exigido_na_inscricao` responde essa metade sem tocar em `convocacao`.

**E a separação precisa ser de módulo, não de função.** Este arquivo é domínio puro e não importa
nada; do lado da aplicação, a pergunta estreita mora em `application/exigencia.py` justamente
porque `application/preencher.py` importa `convocacao`. Uma redação anterior deixava as duas no
mesmo arquivo e chamava isso de repartição: quem importasse a função estreita carregaria o módulo
inteiro, e o ciclo se fecharia do mesmo jeito — o interpretador carrega módulos, não funções.
"""

from dataclasses import dataclass

from processo_seletivo.requerimentos.domain import nomes


@dataclass(frozen=True)
class Disponibilidade:
    """O que o domínio responde sobre uma Inscrição, e o que a tela traduz.

    `chamada` é a convocação concreta que abriu o requerimento, ou `None`. Ela viaja junto porque
    quem abre o rascunho precisa **persisti-la** em `convocacao_autorizadora` — devolver só um
    booleano obrigaria a aplicação a perguntar de novo, e duas leituras divergiriam.
    """

    exigido: bool
    momento: str
    disponivel: bool
    chamada: object | None = None
    # O estado do requerimento vigente, ou `""` quando não há linha. **Injetado**, como a chamada:
    # o domínio não consulta o banco, e quem chama já leu a linha para gravá-la.
    status_do_requerimento: str = ""
    # **O prazo da chamada decorreu** (115, FR-3622; FR-374 da `029`, revista). Não é um sexto
    # estado de leitura — a FR-405 fixa cinco —, e sim a marca que fecha a escrita: o preenchimento,
    # o envio e o sucessor se recusam, e a leitura e o rascunho ficam. Injetado, como a chamada.
    prazo_decorrido: bool = False
    # **O Processo Seletivo está em estado final** — o status dele, `ENCERRADO` ou `CANCELADO`, ou
    # `""` (FR-373 e FR-408 da `029`, revistas em 04/11/2026). No molde de `prazo_decorrido`: fecha
    # o preenchimento, o envio e o sucessor, e **não** é estado de leitura — a leitura e o rascunho
    # ficam. O status, e não um booleano, porque a tela diz *encerrado* ou *cancelado*.
    #
    # **Desde a `189` ele vale também *na inscrição*** (FR-9125): a decisão que a FR-408 deixou
    # pendente foi tomada — em estado final, somente leitura, em qualquer momento declarado.
    estado_final_do_processo: str = ""
    # **A inscrição não pode mais ser enviada** (189, FR-9124). Só para o requerimento raiz *na
    # inscrição*: ele é tarefa da inscrição, e a janela dele é a dela — a mesma pergunta que fecha o
    # rascunho da inscrição, injetada como o prazo. O sucessor não a recebe: quem o autoriza é a
    # convocação (FR-9126). Como o prazo, fecha a escrita e não a leitura.
    inscricao_encerrada: bool = False
    # **Por que a inscrição fechou** (194, FR-9632): `(motivo, quando)`, de
    # `inscricoes.application.suspensao.fechamento_do_rascunho`, para a frase dizer "suspensas" ou
    # "cancelado", e não sempre "terminaram". Só acompanha `inscricao_encerrada`.
    fechamento: tuple | None = None
    # Quando o vigente foi enviado (214, FR-11801): a tela diz *"recebemos em…"*. `None` sem envio.
    enviado_em: object = None

    @property
    def enviado(self) -> bool:
        return self.status_do_requerimento == nomes.ENVIADO

    @property
    def fechado_pelo_processo(self) -> bool:
        return bool(self.estado_final_do_processo)

    @property
    def estado_de_leitura(self):
        """O vocabulário de tela, derivado — nunca coluna (`FR-405`).

        **`enviado` é conferido antes de `disponivel`**, e a ordem é a regra. A chamada que abriu o
        requerimento pode ter sido desfechada depois do envio; lida na outra ordem, a tela diria
        *"ainda indisponível"* a quem já enviou, e o que a pessoa mandou sumiria da vista dela
        (`FR-406`). Enviado é estado terminal de leitura: o que se recebeu continua legível.
        """
        if not self.exigido:
            return nomes.NAO_APLICAVEL
        if self.enviado:
            return nomes.ESTADO_ENVIADO
        if not self.disponivel:
            return nomes.AINDA_INDISPONIVEL
        if self.status_do_requerimento == nomes.RASCUNHO:
            return nomes.EM_PREENCHIMENTO
        return nomes.DISPONIVEL


def momento_declarado(conteudo) -> str:
    """O momento que o Edital publicou, ou `""` quando ele não declarou.

    **`null` com a chave presente é o "não exige"**, e não a ausência da chave: é a grafia que
    `publish_edital` pratica em `vacancyReversion` e `callForm`. Ler com `or {}` trata os dois
    casos sem que o chamador precise saber qual deles o conteúdo traz.
    """
    declaracao = (conteudo or {}).get("matriculationRequest") or {}
    momento = declaracao.get("moment") or ""
    return momento if momento in nomes.MOMENTOS else ""


def exigido_na_inscricao(conteudo) -> bool:
    """A metade que a submissão da inscrição consulta — e que **não alcança `convocacao`**.

    É a única pergunta que existe no instante da submissão, e mantê-la separada é o que impede o
    ciclo entre apps descrito no topo deste módulo.
    """
    return momento_declarado(conteudo) == nomes.NA_INSCRICAO


def apurar(
    conteudo,
    *,
    chamada_em_aberto=None,
    requerimento=None,
    prazo_decorrido=False,
    estado_final_do_processo="",
    inscricao_encerrada=False,
    fechamento=None,
) -> Disponibilidade:
    """A política inteira: **se é exigível, se está disponível e se já foi enviado**.

    As duas leituras de banco são **injetadas** por quem chama — a aplicação as obtém, e o domínio
    não consulta nada por conta própria. `chamada_em_aberto` vem do seletor único da `019`;
    `requerimento` é a linha vigente, que quem chama já precisa ter em mãos.

    **Chamada em aberto, e não vigente**: uma convocação com desfecho continua vigente, e a própria
    feature de convocação registra o beco que confundir as duas produziu.

    `estado_final_do_processo` é o status do Processo quando ele está encerrado ou cancelado, e
    `""` nos demais — o domínio não sabe quais status são finais, quem chama sabe. *Na convocação*,
    ele só pesa com chamada em aberto, porque sem chamada já não há o que escrever; *na inscrição*,
    pesa sempre (189, FR-9125).

    `inscricao_encerrada` diz que a inscrição já não pode ser enviada (189, FR-9124). Só o raiz *na
    inscrição* a recebe; quem a calcula é a aplicação, pela pergunta que fecha o rascunho dela.
    """
    status = getattr(requerimento, "status", "") or ""
    enviado_em = getattr(requerimento, "enviado_em", None)
    momento = momento_declarado(conteudo)
    if not momento:
        return Disponibilidade(
            exigido=False, momento="", disponivel=False, status_do_requerimento=status
        )
    if momento == nomes.NA_INSCRICAO:
        # **A chamada viaja também neste ramo.** Ela não decide a *disponibilidade* aqui — quem
        # coleta na inscrição abre para todo mundo —, mas decide a **correção**: quem declarou em
        # março e é convocado em setembro precisa poder atualizar o endereço (`FR-410`, `R-2`).
        #
        # Descartá-la era o que fazia *conferir e atualizar* nunca aparecer justamente para quem
        # mais precisa dele, e o buraco não aparecia nos testes porque todos usavam o outro momento.
        #
        # **O sucessor em rascunho precisa da chamada também aqui** (189, FR-9122). Ele só existe
        # como legado — a atualização passou a ser ato único —, e sem esta condição ele seria
        # gravável e enviável por quem já não tem convocação nenhuma, porque o raiz *na inscrição*
        # abre para todo mundo.
        sucessor = getattr(requerimento, "requerimento_anterior_id", None) is not None
        return Disponibilidade(
            exigido=True,
            momento=momento,
            disponivel=chamada_em_aberto is not None if sucessor else True,
            chamada=chamada_em_aberto,
            status_do_requerimento=status,
            prazo_decorrido=bool(prazo_decorrido and chamada_em_aberto is not None),
            estado_final_do_processo=estado_final_do_processo or "",
            inscricao_encerrada=bool(inscricao_encerrada and not sucessor),
            fechamento=fechamento if inscricao_encerrada and not sucessor else None,
            enviado_em=enviado_em,
        )
    return Disponibilidade(
        exigido=True,
        momento=momento,
        disponivel=chamada_em_aberto is not None,
        chamada=chamada_em_aberto,
        status_do_requerimento=status,
        prazo_decorrido=bool(prazo_decorrido and chamada_em_aberto is not None),
        estado_final_do_processo=(
            estado_final_do_processo or "" if chamada_em_aberto is not None else ""
        ),
        enviado_em=enviado_em,
    )
