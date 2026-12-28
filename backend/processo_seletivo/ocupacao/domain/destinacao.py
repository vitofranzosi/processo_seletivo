"""A vaga sem quem a ocupe: a condição, os impedimentos e a situação, puros (155, R-004).

**Uma conta só, para as três telas e para o comando** (155, D-004, FR-6301). A ocupação, o Centro e
a convocação dizem a mesma situação, e a declaração de vaga não preenchida a reavalia sob a trava:
duas contas divergiriam na primeira regra nova, e a tela ofereceria o ato que o comando recusa
(FR-6302).

**Nada aqui toca banco**, pela razão de `apuracao.py`: os fatos chegam prontos — as posições da
ordem, os efeitos da `019`, quem a faixa alcança e o que a divulgação, os recursos e a condução
disseram.

**Cada gatilho com a sua condição** (155, D-009, FR-6307). Só o esgotamento tem condição escrita
aqui: a do saldo espera a decisão do usuário (D-015), e até ela quem cede a vaga por saldo continua
sendo a apuração da lista (`reversao.quantidade_a_reverter`). Fazer o saldo cair na condição do
esgotamento seria escolher, no código, uma das opções que a spec deixou em aberto.
"""

from collections import namedtuple

from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.domain import nomes

# --- Os estados da vaga sem quem a ocupe (data-model, "Estados") --------------------------------
# **Derivados, e não gravados**: a situação muda com o mundo em volta (um desfecho, um recurso, a
# publicação do definitivo), e guardá-la exigiria `UPDATE` numa tabela append-only.
SEM_VAGA_A_DESTINAR = "sem_vaga_a_destinar"
DESTINACAO_DISPONIVEL = "destinacao_disponivel"
NAO_PREENCHIDA_DISPONIVEL = "nao_preenchida_disponivel"
IMPEDIDA = "impedida"
# **A vaga da reserva que o Edital manda reverter por saldo e que a apuração ainda não cedeu.**
# Nenhum ato é oferecido: ali a reversão ainda é da apuração (R-010), e a declaração de não
# preenchida é recusada onde o Edital declara para onde a vaga vai (FR-6327). O estado existe para
# que a tela diga por que a vaga não sai e qual é o próximo passo (FR-6302).
REVERSAO_PELA_APURACAO = "reversao_pela_apuracao"

# --- Os impedimentos da FR-6306 -----------------------------------------------------------------
# A ordem é a do caminho, e não a da gravidade — a de `publicabilidade._impedimento_da_definitiva`:
# quem lê a recusa recebe o próximo passo. Primeiro o que é da divulgação (o resultado e o prazo),
# depois os recursos, depois o que é de quem conduz, e por último a apuração.
RESULTADO_NAO_DEFINITIVO = "resultado_nao_definitivo"
PRAZO_RECURSAL_ABERTO = "prazo_recursal_aberto"
RECURSO_PENDENTE = "recurso_pendente"
ELIMINACAO_NAO_PUBLICADA = "eliminacao_nao_publicada"
PRAZO_DA_ELIMINACAO_ABERTO = "prazo_da_eliminacao_aberto"
RECURSO_DA_ELIMINACAO_PENDENTE = "recurso_da_eliminacao_pendente"
VERIFICACAO_PENDENTE = "verificacao_pendente"
CHAMADA_EM_CURSO = "chamada_em_curso"

# A situação do prazo de quem foi chamado para a vaga, e como a frase a diz (216, FR-12154).
CORRENDO = "correndo"
VENCIDO = "vencido"
NAO_COMUNICADA = "nao_comunicada"
# **O prazo em curso vem por último**: a data do impedimento é a dele, e a frase a põe no fim.
_DITO = {
    VENCIDO: "com prazo vencido e sem desfecho",
    NAO_COMUNICADA: "ainda não comunicada",
    CORRENDO: "com prazo em curso",
}
#: Até quantas pessoas a frase nomeia.
NOMEADAS = 3
OCUPACAO_PELA_AMPLA_PODE_MUDAR = "ocupacao_pela_ampla_pode_mudar"
APURACAO_OBSOLETA = "apuracao_obsoleta"

#: `ate` é o instante em que o impedimento pode acabar, quando há um (FR-6303): "aguarde" sem data
#: manda a pessoa tentar de novo às cegas.
Impedimento = namedtuple("Impedimento", "codigo frase ate")


def chave(identificador):
    """A identidade comparável — a mesma normalização da apuração, e não uma segunda."""
    return calculo.chave_da_inscricao(identificador)


def excluidos_por_efeito(efeitos_lidos):
    """Quem saiu do recorte por desfecho excludente, pelo **último** efeito de cada pessoa.

    É a regra de `apuracao.ocupantes`: a pessoa indeferida e depois regularizada voltou, e contá-la
    como saída pela primeira linha a tiraria da reserva que a recebeu de volta.
    """
    ultimo = {}
    for especie, inscricao in efeitos_lidos:
        ultimo[chave(inscricao)] = especie
    return {pessoa for pessoa, especie in ultimo.items() if especie == nomes.EFEITO_EXCLUSAO}


def incluidos_por_efeito(efeitos_lidos):
    """Quem entrou no recorte por desfecho que inclui, pelo último efeito de cada pessoa.

    Na ampla, é quem **confirmou** a ocupação por ela (155, R-004): o efeito de inclusão é da
    ocupação, e distinguir o titular de quem confirmou não exige ler a condução.
    """
    ultimo = {}
    for especie, inscricao in efeitos_lidos:
        ultimo[chave(inscricao)] = especie
    return {pessoa for pessoa, especie in ultimo.items() if especie == nomes.EFEITO_INCLUSAO}


def quem_ainda_pode_ocupar(
    *,
    posicoes,
    excluidos=(),
    ocupam_a_ampla_confirmados=(),
    alcancaveis=None,
    inabilitados=(),
    ocupantes=(),
):
    """Quem, na ordem vigente da reserva, ainda pode ocupar uma vaga dela — na ordem (FR-6304).

    `posicoes` é `[(inscricao, posicao)]` da ordem vigente. Ainda pode ocupar quem:

    - **tem posição** — o eliminado antes da ordem fica com a posição vazia (V-5);
    - **não saiu por desfecho excludente** (`excluidos`) — a desistência de V-1;
    - **não ocupa a ampla com a ocupação confirmada** (`ocupam_a_ampla_confirmados`) — V-4. O
      titular da ampla que ainda não confirmou **conta**: a ocupação dele pela ampla ainda pode
      mudar, e é impedimento à parte (FR-6306);
    - **não foi inabilitado** na Etapa que o corte governa, com o prazo e os recursos dela fechados
      (`inabilitados`) — V-2, tratada como eliminação (155, D-007);
    - **é alcançável** (`alcancaveis`) — dentro da faixa vigente; `None` quando o Edital admite
      continuação, e então a ordem inteira.

    **Quem já ocupa a reserva fica de fora** (`ocupantes`): a pergunta é se há alguém para a vaga
    que sobra, e o titular habilitado já ocupa outra. A primeira forma desta conta, a da `095`,
    comparava o número de posições com o de ocupadas, e com isso contava como "quem ocupar" quem
    tinha saído por desfecho — a reserva sem mais ninguém nunca esgotava (V-1).
    """
    fora = (
        {chave(i) for i in excluidos}
        | {chave(i) for i in ocupam_a_ampla_confirmados}
        | {chave(i) for i in inabilitados}
        | {chave(i) for i in ocupantes}
    )
    alcance = None if alcancaveis is None else {chave(i) for i in alcancaveis}
    restantes, vistas = [], set()
    for inscricao, _ in sorted(
        ((i, p) for i, p in posicoes if p is not None), key=lambda par: par[1]
    ):
        pessoa = chave(inscricao)
        if pessoa in vistas or pessoa in fora:
            continue
        if alcance is not None and pessoa not in alcance:
            continue
        vistas.add(pessoa)
        restantes.append(inscricao)
    return restantes


def ainda_podem_ocupar(**fatos):
    """Quantas pessoas ainda podem ocupar a vaga que sobra (FR-6304). Zero é a reserva esgotada."""
    return len(quem_ainda_pode_ocupar(**fatos))


def impedimentos(fatos):
    """`[Impedimento(codigo, frase, ate)]` da FR-6306, na ordem do caminho. Vazio é nenhum.

    `fatos` é um dicionário — os externos chegam da interface, os da ocupação do seletor:

    - `natureza_do_resultado`: a do resultado vigente do marco, `None` quando nada foi divulgado;
    - `prazo_recursal_ate`: quando o prazo do marco fecha, se ainda corre;
    - `recursos_pendentes`: quantos recursos sobre o marco estão sem decisão;
    - `prazo_da_eliminacao_ate` e `recursos_da_eliminacao`: o mesmo, sobre a eliminação de alguém da
      ordem da reserva na Etapa que o corte governa — só pesam quando há eliminado nela;
    - `eliminacao_nao_publicada`: se alguém foi eliminado, e nenhuma publicação lhe disse isso
      ainda, tendo como dizer;
    - `esperam_a_verificacao`: quantas pessoas da reserva a verificação dela ainda retém;
    - `chamadas_em_curso`: as pessoas da reserva chamadas para a vaga e ainda sem desfecho, como
      `[{"rotulo", "ate", "prazo"}]`, com `prazo` em `CORRENDO`, `VENCIDO` ou `NAO_COMUNICADA`;
    - `ocupam_a_ampla_sem_confirmacao`: quantas pessoas da reserva ocupam a ampla sem a ocupação
      confirmada;
    - `apuracao_obsoleta`: se a apuração vigente da reserva tem causa de obsolescência.

    **Resultado não divulgado é não definitivo**: a vaga só é "sem quem a ocupe" depois de a lista
    ser definitiva, e ausência de publicação não é publicação definitiva.
    """
    achados = []
    if fatos.get("natureza_do_resultado") != "DEFINITIVA":
        achados.append(
            Impedimento(
                RESULTADO_NAO_DEFINITIVO,
                "o resultado deste marco ainda não é definitivo"
                if fatos.get("natureza_do_resultado")
                else "o resultado deste marco ainda não foi divulgado",
                None,
            )
        )
    if fatos.get("prazo_recursal_ate"):
        achados.append(
            Impedimento(
                PRAZO_RECURSAL_ABERTO,
                "o prazo de recurso contra o resultado deste marco ainda corre",
                fatos["prazo_recursal_ate"],
            )
        )
    if fatos.get("recursos_pendentes"):
        achados.append(
            Impedimento(
                RECURSO_PENDENTE,
                f"{_contagem(fatos['recursos_pendentes'], 'recurso', 'recursos')} sobre este "
                "marco ainda sem decisão ou reavaliação por fazer",
                None,
            )
        )
    if fatos.get("eliminacao_nao_publicada"):
        achados.append(
            Impedimento(
                ELIMINACAO_NAO_PUBLICADA,
                "a eliminação de alguém desta lista ainda não foi publicada, e o prazo "
                "de recurso contra ela não começou a correr",
                None,
            )
        )
    if fatos.get("prazo_da_eliminacao_ate"):
        achados.append(
            Impedimento(
                PRAZO_DA_ELIMINACAO_ABERTO,
                "o prazo de recurso contra a eliminação de alguém desta lista ainda corre",
                fatos["prazo_da_eliminacao_ate"],
            )
        )
    if fatos.get("recursos_da_eliminacao"):
        achados.append(
            Impedimento(
                RECURSO_DA_ELIMINACAO_PENDENTE,
                f"{_contagem(fatos['recursos_da_eliminacao'], 'recurso', 'recursos')} contra a "
                "eliminação de alguém desta lista ainda sem decisão ou reavaliação por fazer",
                None,
            )
        )
    if fatos.get("esperam_a_verificacao"):
        quantas = fatos["esperam_a_verificacao"]
        achados.append(
            Impedimento(
                VERIFICACAO_PENDENTE,
                f"{_contagem(quantas, 'inscrição', 'inscrições')} desta lista ainda "
                + ("espera" if quantas == 1 else "esperam")
                + " a verificação",
                None,
            )
        )
    chamadas = list(fatos.get("chamadas_em_curso") or [])
    if chamadas:
        # **A data é a de quem ainda pode responder** (216, FR-12154): com o menor vencimento de
        # todas, a frase anunciava como limite uma data que já passou.
        ate = min(
            (c["ate"] for c in chamadas if c.get("ate") and _prazo(c) == CORRENDO), default=None
        )
        achados.append(
            Impedimento(
                CHAMADA_EM_CURSO,
                _frase_das_chamadas(chamadas),
                ate,
            )
        )
    if fatos.get("ocupam_a_ampla_sem_confirmacao"):
        quantas = fatos["ocupam_a_ampla_sem_confirmacao"]
        achados.append(
            Impedimento(
                OCUPACAO_PELA_AMPLA_PODE_MUDAR,
                f"{_contagem(quantas, 'pessoa', 'pessoas')} desta lista "
                + ("ocupa" if quantas == 1 else "ocupam")
                + " vaga da ampla concorrência sem a ocupação confirmada, e a ocupação pela ampla "
                "ainda pode mudar",
                None,
            )
        )
    if fatos.get("apuracao_obsoleta"):
        achados.append(
            Impedimento(
                APURACAO_OBSOLETA,
                "a apuração desta lista está obsoleta: emita a seguinte antes",
                None,
            )
        )
    return achados


def _prazo(chamada):
    return chamada.get("prazo") or CORRENDO


def _frase_das_chamadas(chamadas):
    """Quem responde pela vaga (155, FR-6303; 216, FR-12154).

    **Até três, pelo nome** (US1.4 da `155`): quem lê precisa saber de quem se espera. Acima disso,
    só quantas: depois de um lote, a frase listava 85 pessoas e fazia o topo da tela da convocação
    ter 2.900 pixels. E o prazo que venceu não é dito em curso.
    """
    abertura = f"há {_contagem(len(chamadas), 'pessoa chamada', 'pessoas chamadas')} para esta vaga"
    por_prazo = {prazo: [c for c in chamadas if _prazo(c) == prazo] for prazo in _DITO}
    if len(chamadas) == len(por_prazo[CORRENDO]) and len(chamadas) <= NOMEADAS:
        rotulos = "; ".join(c["rotulo"] for c in chamadas if c.get("rotulo"))
        return f"{abertura}, com prazo em curso" + (f": {rotulos}" if rotulos else "")
    if len(chamadas) <= NOMEADAS:
        partes = [
            (f"{c['rotulo']}, " if c.get("rotulo") else "") + _DITO[prazo]
            for prazo, dela in por_prazo.items()
            for c in dela
        ]
        return f"{abertura}: {'; '.join(partes)}"
    partes = [f"{len(dela)} {_DITO[prazo]}" for prazo, dela in por_prazo.items() if dela]
    return f"{abertura}: {', '.join(partes[:-1]) + ' e ' if partes[1:] else ''}{partes[-1]}"


def situacao(
    *,
    declaracao,
    lista_id,
    saldo,
    restantes=(),
    pendentes=(),
    impedimentos=(),
):
    """O estado da vaga sem quem a ocupe, com o que a tela precisa para dizê-lo (155, R-008).

    - `declaracao`: a espécie de reversão que vale para o Perfil, `None` quando nenhuma;
    - `lista_id`: o recorte, `None` na linha geral;
    - `saldo`: as vagas a ocupar da apuração vigente, `None` sem apuração;
    - `restantes`: quem ainda pode ocupar (`quem_ainda_pode_ocupar`);
    - `pendentes`: os dos `restantes` cuja ocupação está em suspenso — chamados com prazo em curso,
      os que ocupam a ampla sem confirmação e os eliminados com recurso possível. Eles contam como
      quem ainda pode ocupar (FR-6304), e a razão de a vaga não sair é o impedimento deles, e não
      "chame o próximo".

    **A ordem das perguntas** é a que impede a tela de oferecer o que o comando recusa: sem vaga a
    ocupar não há nada a dizer; com alguém livre na ordem, o caminho é chamá-lo; com reversão por
    saldo na reserva, a vaga é da apuração, e nenhum ato é oferecido; e só então o impedimento, que
    separa a vaga sem quem a ocupe da que ainda pode ser ocupada.
    """
    restantes = list(restantes)
    pendentes = {chave(i) for i in pendentes}
    livres = [i for i in restantes if chave(i) not in pendentes]
    base = {
        "declaracao": declaracao,
        "listaId": lista_id,
        "quantidade": 0,
        "aindaPodemOcupar": len(restantes),
        "livres": len(livres),
        "impedimentos": list(impedimentos),
    }
    if saldo is None or int(saldo) <= 0:
        return {**base, "estado": SEM_VAGA_A_DESTINAR}
    if livres:
        return {**base, "estado": SEM_VAGA_A_DESTINAR}
    if declaracao == nomes.REVERSAO_POR_SALDO and lista_id is not None:
        return {**base, "estado": REVERSAO_PELA_APURACAO, "quantidade": int(saldo)}
    if impedimentos or restantes:
        # `restantes` sem livres e sem impedimento não acontece com os fatos completos — os
        # pendentes nascem dos mesmos fatos que os impedimentos —, mas a guarda fica: oferecer a
        # destinação ou a declaração com alguém ainda na reserva é o defeito que esta feature
        # corrige (V-1).
        return {**base, "estado": IMPEDIDA}
    if declaracao == nomes.REVERSAO_POR_ESGOTAMENTO and lista_id is not None:
        return {**base, "estado": DESTINACAO_DISPONIVEL, "quantidade": int(saldo)}
    # Sem reversão declarada, ou na linha geral: a declaração de vaga não preenchida (155, D-006,
    # D-014).
    return {**base, "estado": NAO_PREENCHIDA_DISPONIVEL, "quantidade": int(saldo)}


def frase_da_volta_sem_vaga(pessoas, vagas, antes_de):
    """Alguém voltou à lista depois de a vaga dela ir à ampla: a apuração e a chamada param aqui."""
    return (
        f"Esta lista tem {_contagem(pessoas, 'pessoa', 'pessoas')} para "
        f"{_contagem(vagas, 'vaga', 'vagas')}: alguém voltou a ela depois de a vaga ser destinada "
        f"à ampla concorrência. Desfaça a destinação, com motivo, antes de {antes_de}; se ela não "
        "se desfaz por haver pessoa chamada para a vaga, corrija o quadro de vagas por "
        "Retificação. As outras listas seguem."
    )


def _contagem(quantidade, singular, plural):
    return f"{quantidade} {singular if quantidade == 1 else plural}"


__all__ = [
    "DESTINACAO_DISPONIVEL",
    "IMPEDIDA",
    "Impedimento",
    "NAO_PREENCHIDA_DISPONIVEL",
    "REVERSAO_PELA_APURACAO",
    "SEM_VAGA_A_DESTINAR",
    "ainda_podem_ocupar",
    "excluidos_por_efeito",
    "frase_da_volta_sem_vaga",
    "impedimentos",
    "incluidos_por_efeito",
    "quem_ainda_pode_ocupar",
    "situacao",
]
