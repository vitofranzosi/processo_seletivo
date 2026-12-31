"""A confirmação do envio da inscrição.

**Por que ela existe, se a `010` dizia que não existiria.** A `FR-084` proibia qualquer outra
comunicação por e-mail, e a razão era boa: o canal passar a existir não torna comunicação
transacional escopo implícito. Percorrer a jornada mostrou o custo concreto dessa fronteira — a
pessoa conclui o ato mais importante do ano dela, o sistema mostra o comprovante na tela, e a caixa
de entrada não registra nada. Fechada a aba antes de baixar o PDF, ela fica sem o protocolo, que é
justamente o que a página manda guardar.

A `FR-084` passou então a nomear **duas** exceções, e esta é uma delas; a outra é o aviso de mudança
de credencial, em `identidade/application/mensagem.py`. As duas são recibo de ato que a própria
pessoa praticou, e é essa a fronteira: aviso de resultado, de retificação e lembrete continuam fora,
e uma terceira exigiria revisar a regra em vez de acrescentar um remetente.

**A terceira chegou, e a regra foi revisada em vez de contornada** (019, `R-008`). A convocação por
mensagem individual é a situação nova, em `convocacao/application/comunicar.py`, e ela **quebra** o
critério que unia as duas primeiras: é ato da Administração dirigido à pessoa, e não recibo de ato
dela. O que a admite é norma publicada — o Edital declara que comunica assim —, e a `FR-084` da
`010` foi reescrita, com a redação anterior preservada. A contagem é verificada em
`tests/test_situacoes_de_mensagem.py`, para que a quarta não entre calada como esta quase entrou.

**Não é a mensagem do desafio.** Lá a caixa ainda não se sabe de quem é, e por isso a `FR-082`
proíbe CPF e dado de inscrição. Aqui o endereço é credencial provada da identidade que praticou o
ato, e o conteúdo é o que ela acabou de ver na tela. Ainda assim, **sem CPF e sem telefone**: eles
não ajudam quem lê e viajam para onde a mensagem for encaminhada.

**Depois do commit, e nunca dentro dele.** O envio acontece com a inscrição já gravada. Enviar de
dentro da transação amarraria um ato administrativo à disponibilidade de um servidor de SMTP: uma
falha de rede desfaria uma inscrição válida, e um rollback posterior deixaria na caixa da pessoa a
confirmação de algo que não aconteceu (Princípio IV). Falha de envio não custa a inscrição, e por
isso ela é registrada no servidor em vez de interromper a pessoa.

**Quantas vezes, e o que aconteceu, é de `confirmacao.py`** (181). Este módulo continua sendo o
único da confirmação que põe mensagem na fila — é ele que `tests/test_situacoes_de_mensagem.py`
declara —, e responde só se o servidor de correio aceitou. A trava, a leitura das tentativas
anteriores e o registro na trilha moram ao lado, para que esta regra não dependa de quem chama.
"""

import logging
from functools import partial

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from processo_seletivo.apoio.application import envios
from processo_seletivo.apoio.domain import nomes as dos_envios
from processo_seletivo.identidade.application.mensagem import enviar_a_toda_credencial
from processo_seletivo.shared import correio
from processo_seletivo.unidades.application import identificacao

logger = logging.getLogger("processo_seletivo.inscricoes")

# **O texto mora nos modelos** (`inscricoes/templates/inscricoes/mensagem/comprovante.*`): o texto
# puro, com o assunto na primeira linha, e o HTML na moldura comum de `shared/correio.py`.
MODELO = "inscricoes/mensagem/comprovante"


def compor_comprovante(dados):
    """O assunto, o texto e o HTML do recibo — sem enviar.

    `dados["assinatura"]` é a unidade do ato, que o portal resolve como o comprovante em papel
    (109). Sem ela, a da implantação — e nunca um Cefor escrito aqui.
    """
    assinatura = dados.get("assinatura") or identificacao.da_implantacao().rotulo
    sigla, _, instituicao = assinatura.partition("/")
    return correio.compor(
        MODELO,
        {
            "instituicao": identificacao.SIGLA_DA_INSTITUICAO,
            "instituicao_por_extenso": identificacao.NOME_DA_INSTITUICAO,
            # O cabeçalho diz a unidade que assina, e só a instituição quando é ela que assina.
            "unidade": sigla if instituicao else "",
            "assinatura": assinatura,
            "protocolo": dados["protocolo"],
            "verificacao": dados["verificacao"],
            # O Edital no assunto (181, FR-8353): quem se inscreve em mais de uma seleção distingue
            # as mensagens sem abrir cada uma. Vazio, o assunto sai sem ele, e não com um buraco.
            "edital": dados.get("edital", ""),
            "selecao": [linha for linha in str(dados["selecao"]).split("\n") if linha.strip()],
            "perfil": dados["perfil"],
            "modalidade": dados["modalidade"],
            "quando": dados["quando"],
            "documentos": dados["documentos"],
            "endereco": dados["endereco"],
        },
    )


def entregar(*, para, mensagem, tipo, inscricao_id=None, pessoa="", contato="", registro=None):
    """Põe a mensagem na fila do correio e devolve quantas o servidor aceitou.

    **Um destinatário só, sem cópia.** `EmailMultiAlternatives`, e não `send_mail`, porque só ela
    leva cabeçalho: `Auto-Submitted` diz aos servidores que ninguém a escreveu à mão, e a resposta
    automática de férias não volta para uma caixa que ninguém lê.
    """
    email = EmailMultiAlternatives(
        subject=mensagem.assunto,
        body=mensagem.texto,
        from_email=settings.DEFAULT_FROM_EMAIL or None,
        to=[para],
        reply_to=correio.responder_a(settings.DEFAULT_FROM_EMAIL, contato),
        headers=dict(correio.CABECALHOS),
    )
    email.attach_alternative(mensagem.html, "text/html")
    return envios.enviar(
        email, tipo=tipo, inscricao_id=inscricao_id, pessoa=pessoa, registro=registro
    )


def enviar_comprovante(
    *,
    para: str,
    dados: dict,
    inscricao_id=None,
    pessoa: str = "",
    contato: str = "",
    registro=None,
) -> bool:
    """Envia o recibo do envio e diz se o servidor de correio o aceitou — sem interromper ninguém.

    **O retorno é contado** (181, FR-8360). O envio devolve quantas mensagens entraram na fila, e um
    backend que engole a mensagem devolve `0` sem levantar exceção: tratá-lo como sucesso diria à
    pessoa que a confirmação saiu quando não saiu — a mesma armadilha que `comunicar.py` da
    convocação já documentou.

    Sem `para` não há o que fazer: uma inscrição sem endereço não deveria existir, mas se existir
    não é aqui que ela vai ser descoberta.
    """
    if not para:
        return False
    try:
        aceitas = entregar(
            para=para,
            mensagem=compor_comprovante(dados),
            tipo=dos_envios.CONFIRMACAO_DA_INSCRICAO,
            inscricao_id=inscricao_id,
            pessoa=pessoa,
            contato=contato,
            registro=registro,
        )
    except Exception as erro:
        envios.nao_se_compos(registro, erro)
        # A inscrição, pelo identificador, e não o endereço nem o protocolo (181, FR-8361): é o que
        # permite achar a falha na trilha sem pôr dado pessoal no registro técnico.
        logger.exception("Falha ao enviar a confirmação da inscrição %s.", inscricao_id)
        return False
    if not aceitas:
        logger.error(
            "A confirmação da inscrição %s não foi aceita pelo servidor de correio.", inscricao_id
        )
        return False
    return True


# ---------------------------------------------------------------------------
# O aviso de cancelamento (190, FR-9217) — a nona situação da FR-084 da `010`.

MODELO_DO_CANCELAMENTO = "inscricoes/mensagem/cancelamento"

#: A data em que a FR-084 da `010` foi revisada para admitir o aviso de cancelamento. A suíte lê a
#: spec e confere que a revisão está escrita lá (`tests/test_situacoes_de_mensagem.py`).
REVISAO_DA_FR_084_PELA_187 = "2026-12-15"


def compor_aviso_de_cancelamento(dados):
    """O assunto, o texto e o HTML do aviso — sem enviar.

    **Sem CPF, nome, documento e link que autentica** (FR-9217). Ele vai a toda credencial da conta,
    e é justamente para quem não cancelou que ele existe: a dona de uma caixa que viu o aviso sem
    ter cancelado nada precisa saber o que aconteceu e onde reclamar — não receber dado pessoal.
    """
    assinatura = dados.get("assinatura") or identificacao.da_implantacao().rotulo
    return correio.compor(
        MODELO_DO_CANCELAMENTO,
        {
            "assinatura": assinatura,
            "edital": dados.get("edital", ""),
            "selecao": [linha for linha in str(dados["selecao"]).split("\n") if linha.strip()],
            "protocolo": dados["protocolo"],
            "perfil": dados["perfil"],
            "quando": dados["quando"],
            "prazo": dados.get("prazo", ""),
            "endereco": dados["endereco"],
            "atendimento": dados.get("atendimento") or "o atendimento institucional",
        },
    )


def enviar_aviso_de_cancelamento(
    *, destinatarios, dados, inscricao_id=None, pessoa="", contato=""
) -> int:
    """Um aviso por credencial da conta, e quantos o servidor aceitou (FR-9217, FR-9218).

    **Depois do commit, e a falha não desfaz nada**: o cancelamento é ato da titular, e um servidor
    de correio fora do ar não pode devolvê-lo. Cada falha é registrada pelo identificador da
    inscrição, sem endereço (como a confirmação do envio, 181, FR-8361).
    """
    return enviar_a_toda_credencial(
        destinatarios=destinatarios,
        mensagem=compor_aviso_de_cancelamento(dados),
        entregar=partial(
            entregar,
            tipo=dos_envios.AVISO_DE_CANCELAMENTO,
            inscricao_id=inscricao_id,
            pessoa=pessoa,
            contato=contato,
        ),
        registro=logger,
        descricao="aviso de cancelamento da inscrição",
        numero=inscricao_id,
    )


# ---------------------------------------------------------------------------
# O recibo da renúncia à vaga e o aviso de renúncia sem efeito (208, FR-11242, FR-11243) — a décima
# e a décima primeira situações da FR-084 da `010`.

MODELO_DA_RENUNCIA = "inscricoes/mensagem/renuncia"
MODELO_DA_RENUNCIA_SEM_EFEITO = "inscricoes/mensagem/renuncia_sem_efeito"

#: A data em que a FR-084 da `010` foi revisada para admitir as duas. A suíte lê a spec e confere
#: que a revisão está escrita lá (`tests/test_situacoes_de_mensagem.py`).
REVISAO_DA_FR_084_PELA_208 = "2026-12-22"


def compor_da_renuncia(modelo, dados):
    """O assunto, o texto e o HTML de uma das duas — sem enviar.

    **Sem nome, CPF, documento, motivo e link que autentica**: vão a toda credencial da conta, e
    quem não renunciou precisa saber o que aconteceu e onde reclamar, e não receber dado pessoal.
    """
    return correio.compor(
        modelo,
        {
            "assinatura": dados["assinatura"],
            "edital": dados["edital"],
            "selecao": [linha for linha in str(dados["selecao"]).split("\n") if linha.strip()],
            "curso": dados["curso"],
            "protocolo": dados["protocolo"],
            "quando": dados["quando"],
            "endereco": dados["endereco"],
            "atendimento": dados.get("atendimento", ""),
        },
    )


def enviar_recibo_da_renuncia(
    *, destinatarios, dados, renuncia_id, inscricao_id=None, pessoa="", contato=""
) -> int:
    """O recibo do ato da própria pessoa, a toda credencial. A falha não desfaz nada (FR-11244)."""
    return enviar_a_toda_credencial(
        destinatarios=destinatarios,
        mensagem=compor_da_renuncia(MODELO_DA_RENUNCIA, dados),
        entregar=partial(
            entregar,
            tipo=dos_envios.RECIBO_DA_RENUNCIA,
            inscricao_id=inscricao_id,
            pessoa=pessoa,
            contato=contato,
        ),
        registro=logger,
        descricao="recibo da renúncia à vaga",
        numero=renuncia_id,
    )


def enviar_aviso_de_renuncia_sem_efeito(
    *, destinatarios, dados, renuncia_id, inscricao_id=None, pessoa="", contato=""
) -> int:
    """O aviso de que a convocação voltou a valer: o prazo dela volta a importar (FR-11243)."""
    return enviar_a_toda_credencial(
        destinatarios=destinatarios,
        mensagem=compor_da_renuncia(MODELO_DA_RENUNCIA_SEM_EFEITO, dados),
        entregar=partial(
            entregar,
            tipo=dos_envios.RENUNCIA_SEM_EFEITO,
            inscricao_id=inscricao_id,
            pessoa=pessoa,
            contato=contato,
        ),
        registro=logger,
        descricao="aviso de renúncia sem efeito",
        numero=renuncia_id,
    )
