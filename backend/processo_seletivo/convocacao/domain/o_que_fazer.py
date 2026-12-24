"""O que a pessoa convocada precisa fazer, em frases (214, D-002).

**Uma fonte só.** A página da convocação, o acompanhamento e, na Entrega B, o e-mail dizem a
mesma obrigação. Escrita em cada lugar, a mesma convocação pedia "siga as instruções do Edital" numa
tela e um Requerimento na outra.

Puro: recebe o que já se sabe da convocação, e não lê banco nem relógio.
"""

PREENCHER_O_REQUERIMENTO = "preencher o Requerimento de Matrícula"
# **O título do próximo passo é a ação** (Entrega A2, FR-11816). *"O que você precisa fazer"* no
# maior texto do bloco deixava a ação em corpo comum, e quem lia só o título não sabia o que fazer.
PREENCHER_E_ENVIAR = "Preencher e enviar o Requerimento de Matrícula"
PERGUNTAR = "Perguntar à equipe de seleção como atender"
VER_NO_EDITAL = "Ver no Edital se há algo a fazer"
AGUARDAR_A_ANALISE = "Aguardar a análise da comissão"
AGUARDAR_O_RESULTADO = "Aguardar o resultado"
NADA_OBRIGATORIO = "Nada obrigatório a enviar"
NADA_MAIS_A_ENVIAR = "Nada mais a enviar por aqui"
SE_FOR_O_SEU_CASO = ", se for o seu caso"

SO_O_REQUERIMENTO = "É a única coisa que esta convocação pede por aqui."
SE_NAO_FOR_O_SEU_CASO = (
    "Se não for o seu caso, você não precisa enviar nem avisar: a comissão registra."
)
# **"Por aqui", e nunca "pelo GPS"** (FR-11823): quem se inscreveu não sabe o que é a sigla.
SEM_PEDIDO = "Esta convocação não pede documento nem formulário por aqui."
# O trecho pode dizer "compareça" ou "não é preciso comparecer", e o sistema não o interpreta: a
# frase manda ler, e não supõe que haja o que fazer (FR-11803, FR-11820).
LEIA_O_TRECHO = "Leia abaixo o que o Edital diz."
FACA_NO_PRAZO = "Se o Edital pedir algo, faça dentro do prazo."
# **Só quando o Edital também não diz nada**: com o trecho na tela, *"esta página não tem a
# orientação"* era desmentido logo abaixo, e mandava perguntar o que o Edital já respondia.
SEM_ORIENTACAO = (
    "Esta convocação não pede documento nem formulário por aqui, e esta página não tem a "
    "orientação da comissão sobre como atender."
)
ESCREVA_JA = "Escreva o quanto antes: o prazo já está correndo."


def juntar(partes):
    """*"A, B e C"*."""
    partes = list(partes)
    if len(partes) <= 1:
        return "".join(partes)
    return ", ".join(partes[:-1]) + " e " + partes[-1]


def documentos(n):
    return f"{n} documento" if n == 1 else f"{n} documentos"


def tarefas(*, a_corrigir, a_enviar, requerimento):
    """*"corrigir 1 documento, enviar 2 documentos e preencher…"*, ou vazio sem tarefa."""
    partes = []
    if a_corrigir:
        partes.append(f"corrigir {documentos(a_corrigir)}")
    if a_enviar:
        partes.append(f"enviar {documentos(a_enviar)}")
    if requerimento:
        partes.append(PREENCHER_O_REQUERIMENTO)
    return juntar(partes)


def titulo_das_tarefas(*, a_corrigir, a_enviar, requerimento, so_condicional=False):
    """*"Corrigir 1 documento e enviar 2 documentos"*, ou vazio sem tarefa (FR-11816, FR-11819)."""
    if requerimento and not (a_corrigir or a_enviar):
        return PREENCHER_E_ENVIAR
    acao = tarefas(a_corrigir=a_corrigir, a_enviar=a_enviar, requerimento=requerimento)
    return _frase(acao, so_condicional)


def nome_do_passo(*, a_corrigir, a_enviar, requerimento, so_condicional=False):
    """A mesma ação em forma curta, sem as contagens, para o segundo passo (FR-11818)."""
    verbos = [verbo for verbo, n in (("corrigir", a_corrigir), ("enviar", a_enviar)) if n]
    if not verbos:
        return "Preencher e enviar o Requerimento" if requerimento else ""
    o_que = "documento" if a_corrigir + a_enviar == 1 else "documentos"
    acao = f"{juntar(verbos)} {o_que}"
    if requerimento:
        acao += " e preencher o Requerimento"
    return _frase(acao, so_condicional)


def _frase(acao, so_condicional):
    if not acao:
        return ""
    return acao[0].upper() + acao[1:] + (SE_FOR_O_SEU_CASO if so_condicional else "")


def ao_perguntar(protocolo):
    """O que dizer a quem responde (FR-11820). **O protocolo vai escrito**: a página da convocação
    não o mostra em outro lugar, e pedir um número que a pessoa não vê a faria parar ali."""
    return f"Informe {_o_protocolo(protocolo)}."


def ao_perguntar_como_atender(protocolo):
    """O mesmo, quando perguntar é o próximo passo: a pergunta não conta como atendimento."""
    return f"{ao_perguntar(protocolo)} Perguntar não é atender: a resposta dirá o que fazer."


def _o_protocolo(protocolo):
    return f"o protocolo {protocolo}" if protocolo else "o seu protocolo de inscrição"


__all__ = [
    "SO_O_REQUERIMENTO",
    "ao_perguntar",
    "ao_perguntar_como_atender",
    "documentos",
    "juntar",
    "nome_do_passo",
    "tarefas",
    "titulo_das_tarefas",
]
