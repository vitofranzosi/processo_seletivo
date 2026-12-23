"""O que a pessoa convocada precisa fazer, em frases (214, D-002).

**Uma fonte só.** A página da convocação, o acompanhamento e, na entrega seguinte, o e-mail dizem a
mesma obrigação. Escrita em cada lugar, a mesma convocação pedia "siga as instruções do Edital" numa
tela e um Requerimento na outra.

Puro: recebe o que já se sabe da convocação, e não lê banco nem relógio.
"""

PREENCHER_O_REQUERIMENTO = "preencher o Requerimento de Matrícula"
SO_O_REQUERIMENTO = (
    "Preencher e enviar o Requerimento de Matrícula. É a única coisa que esta convocação pede pelo "
    "GPS."
)
# **Diz o que o sistema sabe, e só isso** (FR-11803): que nada se pede por aqui. Se há algo a fazer
# fora do GPS, quem diz é o Edital, e a frase não o deduz nem afirma que não há.
SEM_PEDIDO_NO_GPS = (
    "Esta convocação não pede documento nem formulário pelo GPS. Veja no Edital se há algo a fazer "
    "fora dele, dentro do prazo."
)
# Sem prazo a cumprir — nenhum registrado, ou ainda não iniciado —, "dentro do prazo" mandaria a
# pessoa a uma data que a página não mostra (FR-11810).
SEM_PEDIDO_NO_GPS_NEM_PRAZO = (
    "Esta convocação não pede documento nem formulário pelo GPS. Veja no Edital se há algo a fazer "
    "fora dele."
)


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


def sem_pedido(*, prazo_correndo):
    return SEM_PEDIDO_NO_GPS if prazo_correndo else SEM_PEDIDO_NO_GPS_NEM_PRAZO


__all__ = ["SO_O_REQUERIMENTO", "documentos", "juntar", "sem_pedido", "tarefas"]
