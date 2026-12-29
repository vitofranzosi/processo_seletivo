"""A resposta da política, traduzida para o vocabulário da tela (029, `US2`, `FR-405`).

**Este módulo apenas traduz.** Ele não relê a declaração do Edital, não chama `chamada_em_aberto` e
não consulta o banco: recebe a `Disponibilidade` pronta e a converte em palavras. A razão é a que o
resto desta feature já pratica — duas leituras da mesma pergunta divergem na primeira mudança, e
quem paga é o candidato, que lê na tela um estado que o comando não reconhece.

**Os cinco estados não são coluna, e isso é decisão.** *Não aplicável*, *ainda indisponível* e
*disponível* derivam da declaração do Edital lida contra a ausência de linha vigente; coluna para
eles exigiria manter estado que ninguém escreve, e ela ficaria errada no instante em que a
convocação mudasse sem que nada tocasse o requerimento. É como a ocupação e a convocação já derivam
vigência.

**A distinção que este módulo existe para preservar**: *"este certame não pede requerimento"* não é
*"ainda não chegou a sua vez"*. Colapsá-las diria a quem ainda tem chance que ela não tem — e a
pessoa pararia de acompanhar. A tela de convocação já é obrigada à mesma distinção, pela mesma
razão.

**O vencimento do prazo fecha a escrita, e não decide nada** (`FR-374`, revista pela `115`). Quem
decide a consequência do prazo continua sendo a convocação, que registra o desfecho; e o prazo é
lido pela mesma regra que a convocação usa, injetada pela aplicação — não há segunda contagem.
"""

from dataclasses import dataclass

from processo_seletivo.requerimentos.domain import nomes


@dataclass(frozen=True)
class LeituraDoRequerimento:
    """O que a tela mostra, e o que ela oferece. Nada aqui é decidido de novo.

    `pode_escrever` e `pode_enviar` são **espelhos** da política, e não uma segunda regra: o comando
    recusa por si quem chegar sem passar pela tela (Princípio IV), e o que vive aqui é só a decisão
    de qual botão desenhar.
    """

    estado: str
    titulo: str
    explicacao: str
    pode_escrever: bool
    pode_enviar: bool


# As quatro frases que a tela diz, uma por estado que a pessoa pode encontrar. **Nenhuma delas usa
# *deferido*, *indeferido*, *homologado* nem *matrícula efetivada*** (`SC-132`): enviar o
# requerimento não decide nada — quem decide a vaga é a convocação, e quem efetiva a matrícula é o
# Registro Acadêmico. Prometer qualquer uma dessas coisas aqui seria dizer à pessoa que ela tem o
# que ainda não tem.
_FRASES = {
    nomes.NAO_APLICAVEL: (
        "Este certame não pede Requerimento de Matrícula",
        "Nada a preencher aqui.",
    ),
    nomes.AINDA_INDISPONIVEL: (
        "Ainda não é a hora",
        "Este Processo Seletivo pede o Requerimento de Matrícula na convocação. Esta "
        "página passa a aceitar o preenchimento assim que a sua convocação acontecer — continue "
        "acompanhando.",
    ),
    nomes.DISPONIVEL: (
        "O que falta você informar",
        "Você pode guardar o que preencher e voltar depois.",
    ),
    nomes.EM_PREENCHIMENTO: (
        "O que falta você informar",
        "Você pode guardar o que preencher e voltar depois.",
    ),
    nomes.ESTADO_ENVIADO: (
        "Enviado",
        "Enviado não é alterado. Se algo mudar e houver convocação, esta página oferece a "
        "atualização.",
    ),
}


# O particípio que a frase do Processo em estado final usa, pelo status dele (FR-3741 da `118`).
_ENCERRADO_OU_CANCELADO = {"ENCERRADO": "encerrado", "CANCELADO": "cancelado"}


# **Quem já foi convocado não lê "se você for convocado"** (FR-3752 da `118`; FR-405 da `029`,
# acrescida). A frase do enviado depende de a atualização ser admitida agora.
ENVIADO_COM_ATUALIZACAO = (
    "Enviado não é alterado. Se algo mudou, a atualização cria uma nova versão, e esta continua "
    "registrada."
)
ENVIADO_SEM_ATUALIZACAO = "Enviado não é alterado."
# **"Ainda não é a hora" é falso para quem foi convocado** (FR-3754 da `118`): a convocação com
# resultado registrado e o Requerimento pedido nela e nunca enviado.
NAO_ENVIADO_COM_RESULTADO = (
    "Requerimento de Matrícula não enviado",
    "Esta convocação já tem resultado registrado, e o Requerimento não foi enviado. Não é mais "
    "possível enviá-lo pelo portal.",
)
NAO_SE_ENVIA_MAIS = "Não é mais possível enviar o Requerimento de Matrícula pelo portal."
# **Enviado o Requerimento, a inscrição continua por enviar** (189, FR-9107). Era a falsa conclusão
# da auditoria: "Enviado", sem mais nada, a quem ainda não tinha se inscrito.
ENVIADO_COM_A_INSCRICAO_PENDENTE = (
    "Requerimento enviado. Falta enviar a inscrição.",
    "Recebemos o seu Requerimento de Matrícula. A sua inscrição ainda não foi enviada: volte a "
    "ela para revisá-la e enviá-la.",
)
# **A janela do Requerimento na inscrição é a da inscrição** (189, FR-9124, FR-9128).
INSCRICOES_ENCERRADAS = (
    "As inscrições terminaram",
    "O período de inscrições terminou, e esta inscrição não pode mais ser enviada. O que você "
    "guardou continua aqui, só para leitura.",
)
# **O legado da atualização em dois atos** (189, FR-9122): um sucessor em rascunho que ninguém
# enviou. Dito como o que é — e sem prometer que o enviado anterior deixou de valer.
ATUALIZACAO_NAO_ENVIADA = (
    "Atualização iniciada e não enviada",
    "Você começou a atualizar o Requerimento de Matrícula e não enviou a atualização. O que você "
    "enviou antes continua registrado; para a atualização valer, envie-a com o aceite.",
)


def _frase_do_fechamento(fechamento):
    """O título e a explicação do Requerimento cuja inscrição não pode ser enviada agora."""
    from django.utils import timezone

    from processo_seletivo.inscricoes.application import suspensao

    motivo, quando = fechamento or ("", None)
    dia = f"{timezone.localtime(quando):%d/%m/%Y}" if quando is not None else ""
    if motivo == suspensao.SUSPENSAS:
        return (
            "As inscrições estão suspensas",
            f"As inscrições estão suspensas desde {dia}. O que você guardou continua aqui, só "
            "para leitura; se as inscrições forem retomadas, você poderá continuar.",
        )
    if motivo == suspensao.EDITAL_CANCELADO:
        return (
            "O Edital foi cancelado",
            f"O Edital foi cancelado{f' em {dia}' if dia else ''}. Esta inscrição não foi enviada; "
            "o que você guardou continua aqui, só para leitura.",
        )
    return INSCRICOES_ENCERRADAS


def leitura(
    apurado,
    *,
    convocado=False,
    desfechada=False,
    inscricao_em_rascunho=False,
    atualizacao_iniciada=False,
) -> LeituraDoRequerimento:
    """A `Disponibilidade` do domínio, dita em palavras de tela.

    `convocado` diz se a Inscrição tem convocação vigente, aberta ou concluída; `desfechada`, se ela
    tem resultado registrado. Os dois só mudam **as frases** (FR-3752, FR-3754 da `118`): a
    disponibilidade continua sendo a da política, e quem chama sem eles lê o que se lia antes.
    """
    estado = apurado.estado_de_leitura
    titulo, explicacao = _FRASES[estado]
    escrevivel = estado in (nomes.DISPONIVEL, nomes.EM_PREENCHIMENTO)
    if estado == nomes.ESTADO_ENVIADO and convocado:
        atualizavel = (
            apurado.chamada is not None
            and not apurado.prazo_decorrido
            and not getattr(apurado, "fechado_pelo_processo", False)
        )
        explicacao = ENVIADO_COM_ATUALIZACAO if atualizavel else ENVIADO_SEM_ATUALIZACAO
    elif estado == nomes.ESTADO_ENVIADO and inscricao_em_rascunho:
        titulo, explicacao = ENVIADO_COM_A_INSCRICAO_PENDENTE
    elif estado == nomes.ESTADO_ENVIADO:
        # Inscrição enviada e sem convocação: nada a dizer sobre um futuro que talvez não venha.
        explicacao = ENVIADO_SEM_ATUALIZACAO
    elif estado == nomes.EM_PREENCHIMENTO and atualizacao_iniciada:
        titulo, explicacao = ATUALIZACAO_NAO_ENVIADA
    elif estado == nomes.AINDA_INDISPONIVEL and desfechada:
        titulo, explicacao = NAO_ENVIADO_COM_RESULTADO
    if escrevivel and getattr(apurado, "fechado_pelo_processo", False):
        # **Antes do prazo, e sem dizer que ele venceu** (FR-373 da `029`, revista; D-015 e D-020
        # da `118`): com o Processo encerrado ninguém decide mais nada, e *"a comissão vai
        # decidir"* prometeria um ato que não existe.
        titulo = "O envio pelo portal está encerrado"
        participio = _ENCERRADO_OU_CANCELADO[apurado.estado_final_do_processo]
        explicacao = (
            f"Este Processo Seletivo foi {participio}, e não é mais possível enviar o "
            "Requerimento de Matrícula pelo portal."
        )
        escrevivel = False
    elif escrevivel and getattr(apurado, "inscricao_encerrada", False):
        # **O motivo do fechamento, e não sempre "terminaram"** (194, FR-9632, UX-1404): as
        # inscrições suspensas voltam, e o Edital cancelado não "terminou".
        titulo, explicacao = _frase_do_fechamento(getattr(apurado, "fechamento", None))
        escrevivel = False
    elif escrevivel and getattr(apurado, "prazo_decorrido", False):
        # A mesma frase dos documentos da convocação (115, FR-3612, FR-3622): o prazo é um só.
        from processo_seletivo.convocacao.application.documentos import frase_do_prazo_decorrido

        titulo = "O prazo terminou"
        # O núcleo das recusas (FR-3748 da `118`), e o que não se envia mais.
        explicacao = f"{frase_do_prazo_decorrido(apurado.chamada)} {NAO_SE_ENVIA_MAIS}"
        escrevivel = False
    return LeituraDoRequerimento(
        estado=estado,
        titulo=titulo,
        explicacao=explicacao,
        pode_escrever=escrevivel,
        pode_enviar=escrevivel,
    )


def para_o_dossie(inscricao):
    """O requerimento desta Inscrição, pronto para quem **conduz** ler (029, `US4`).

    **Devolve `None` quando não há requerimento vigente**, e o dossiê simplesmente não desenha o
    bloco. Um bloco dizendo *"não há"* apareceria em todo Edital que não coleta — que é a maioria —
    e alongaria uma tela já longa com uma ausência que não é informação.

    **O rascunho aparece, e aparece dito como rascunho.** Esconder o que a pessoa começou a
    preencher faria quem conduz concluir que ela não declarou nada; e mostrá-lo sem dizer que é
    rascunho faria tratar como declarado o que ninguém enviou. A distinção é a mesma que a `009` já
    faz entre inscrição em preenchimento e inscrição recebida.

    **Sem rota própria e sem listagem** (`FR-400`). Este seletor é chamado de dentro do dossiê da
    inscrição, sob `inscricao:consultar`: uma listagem de requerimentos de um Edital seria
    superfície nova sobre dado pessoal — cor/raça, filiação, endereço de todo mundo numa tela só —
    sem jornada que a peça.
    """
    from processo_seletivo.requerimentos.application.exigencia import vigente_de
    from processo_seletivo.requerimentos.domain import rotulos

    requerimento = vigente_de(inscricao)
    if requerimento is None:
        return None
    return {
        "requerimento": requerimento,
        "enviado": requerimento.status == nomes.ENVIADO,
        "grupos": [
            {
                "titulo": titulo,
                "linhas": [
                    {
                        "rotulo": rotulos.ROTULOS[campo],
                        "valor": rotulos.legivel(campo, getattr(requerimento, campo)),
                    }
                    for campo in campos
                ],
            }
            for titulo, campos in rotulos.grupos_de(requerimento)
        ],
        # **O endereço foi conferido contra a base, ou é o que a pessoa digitou?** Quem lê um
        # endereço para expedir documento precisa saber de qual dos dois se trata.
        "conferido_por_referencia": requerimento.endereco_conferido_por_referencia,
        # A cadeia, para quem precisa reconstituir o que foi corrigido e sob qual autorização.
        "sucede": requerimento.requerimento_anterior_id,
        "convocacao_autorizadora": requerimento.convocacao_autorizadora_id,
    }
