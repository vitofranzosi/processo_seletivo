"""As mensagens do acesso: o código, e o aviso de que alguém mexeu em quem alcança a conta.

**Nada além disso** (FR-084). Aviso de retificação, de resultado, lembrete e campanha continuam
fora de escopo — e esta frase está aqui exatamente porque, a partir da 010, a objeção "não temos
como enviar e-mail" deixa de existir. A confirmação de inscrição vive em `inscricoes`, junto do ato
que a origina.

**São três situações desde a `019`**, e não duas: a convocação por mensagem individual entrou depois
de a `FR-084` ser revisada por escrito, e não por exceção silenciosa. Ela mora em
`convocacao/application/comunicar.py`, e a contagem é varrida por
`tests/test_situacoes_de_mensagem.py` — um remetente num módulo não declarado reprova a suíte.

**O código muda de texto conforme a finalidade** (FR-082a). Entrar e adicionar credencial produzem
riscos opostos para quem recebe: no primeiro, ignorar a mensagem basta, porque ninguém entra sem o
código; no segundo, quem obtiver o código anexa **esta** caixa à conta **dele**, e passa a entrar
por ela. Repetir "ignore, ninguém entra sem ele" no segundo caso é dizer o contrário do que é
verdade.

**Sem link que autentica** (P-001). Um link assim viaja no histórico do navegador, no
encaminhamento da mensagem e no cabeçalho de origem. O código é digitado.

**Sem CPF e sem dado de inscrição** (FR-082). A mensagem vai para uma caixa que ainda não se sabe
de quem é — é justamente o que ela está tentando descobrir.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from processo_seletivo.apoio.application import envios
from processo_seletivo.apoio.domain import nomes as dos_envios
from processo_seletivo.identidade.domain.enderecos import encobrir
from processo_seletivo.identidade.models import VALIDADE_EM_MINUTOS, DesafioDeAcesso
from processo_seletivo.shared import correio
from processo_seletivo.unidades.application import identificacao

logger = logging.getLogger("processo_seletivo.identidade")

# **O texto mora nos modelos**, em `identidade/templates/identidade/mensagem/`: o texto puro, com o
# assunto na primeira linha, e o HTML na moldura comum de `shared/correio.py`. Os dois saem na mesma
# mensagem; quem não lê HTML lê o texto, que diz tudo o que o HTML diz.
#
# **A identificação da implantação, e não a de uma unidade** (109, FR-3210): a conta do candidato
# não é de unidade nenhuma, e o código serve para entrar em qualquer seleção. Com o Cefor sozinho no
# registro, é "Cefor/Ifes", como sempre foi; com mais de uma unidade ativa, "Ifes" (P-1).
MODELO_DO_CODIGO = "identidade/mensagem/codigo"
# O risco é o oposto do de entrar, e o texto precisa dizer isso (FR-082a).
MODELO_DO_VINCULO = "identidade/mensagem/vinculo"
MODELO_DA_MUDANCA = "identidade/mensagem/mudanca"
# A recuperação de acesso (237): o pedido, enquanto nada mudou, e a conclusão, ao que saiu da conta.
MODELO_DO_PEDIDO_DE_RECUPERACAO = "identidade/mensagem/recuperacao_pedida"
MODELO_DA_RECUPERACAO_CONCLUIDA = "identidade/mensagem/recuperacao_concluida"

# Declara à guarda de situações de mensagem que esta capacidade revisou a FR-084 da `010`.
REVISAO_DA_FR_084_PELA_237 = "2026-12-28"
# Cancelar uma inscrição (190): o risco é perder a inscrição, sem volta, e o texto diz isso.
MODELO_DO_CANCELAMENTO = "identidade/mensagem/cancelamento"
# Renunciar à vaga (208): o risco é perder a vaga no curso inteiro, sem volta.
MODELO_DA_RENUNCIA = "identidade/mensagem/renuncia"
# Acompanhar as inscrições (233): o risco é repassar o código, e o texto diz isso.
MODELO_DO_ACOMPANHAMENTO = "identidade/mensagem/acompanhamento"

#: O modelo de cada finalidade; a que não está aqui usa o do código de acesso.
MODELO_POR_FINALIDADE = {
    DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL: MODELO_DO_VINCULO,
    DesafioDeAcesso.Finalidade.CANCELAR_INSCRICAO: MODELO_DO_CANCELAMENTO,
    DesafioDeAcesso.Finalidade.RENUNCIAR_A_VAGA: MODELO_DA_RENUNCIA,
    DesafioDeAcesso.Finalidade.ACOMPANHAR: MODELO_DO_ACOMPANHAMENTO,
}


def entregar(*, para, mensagem, tipo="", pessoa="", pedido_id=None, contato=""):
    """Põe a mensagem na fila do correio: texto puro, HTML e os cabeçalhos de mensagem automática.

    **Um destinatário só, sem cópia.** `EmailMultiAlternatives`, e não `send_mail`, porque só ela
    leva cabeçalho: `Auto-Submitted` diz aos servidores que ninguém a escreveu à mão, e a resposta
    automática de férias não volta para uma caixa que ninguém lê.

    `contato` é o do Edital da mensagem, quando ela é de um (238, FR-14035).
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
    if not tipo:
        # Não é mensagem a candidato: o código de quem foi convidado a acompanhar um Edital (233).
        return email.send(fail_silently=False)
    return envios.enviar(email, tipo=tipo, pessoa=pessoa, pedido_id=pedido_id)


def enviar_a_toda_credencial(*, destinatarios, mensagem, entregar, registro, descricao, numero):
    """Uma mensagem por credencial da conta, e quantas o servidor aceitou (190, FR-9217; 208).

    **Para o ato que não se desfaz.** Vai a todas porque a dona de uma caixa que não praticou o ato
    só descobre por ela; e a falha de uma não impede as outras, nem desfaz o ato, já gravado.

    `entregar` é a de quem envia: cada situação da FR-084 da `010` tem módulo próprio, e é ele que
    responde pelo que sai. O registro técnico leva o identificador, e nunca o endereço.
    """
    aceitas = 0
    for para in dict.fromkeys(item for item in destinatarios if item):
        try:
            aceitas += entregar(para=para, mensagem=mensagem) or 0
        except Exception:
            registro.exception("Falha ao enviar o %s %s.", descricao, numero)
    if not aceitas:
        registro.error("Nenhum %s %s foi aceito pelo servidor de correio.", descricao, numero)
    return aceitas


def compor_codigo(*, codigo, identificacao_da_implantacao, finalidade=""):
    """O assunto, o texto e o HTML do código — sem enviar, e sem ler o banco."""
    return correio.compor(
        MODELO_POR_FINALIDADE.get(finalidade, MODELO_DO_CODIGO),
        {
            **correio.moldura(identificacao_da_implantacao),
            "codigo": codigo,
            "validade": VALIDADE_EM_MINUTOS,
        },
    )


def compor_mudanca(*, endereco, acao, atendimento, identificacao_da_implantacao):
    """O assunto, o texto e o HTML do aviso de mudança de credencial — sem enviar."""
    return correio.compor(
        MODELO_DA_MUDANCA,
        {
            **correio.moldura(identificacao_da_implantacao),
            "acao": acao,
            "endereco": endereco,
            "atendimento": atendimento or "o atendimento institucional",
        },
    )


def enviar_codigo(
    *, para: str, codigo: str, finalidade: str = "", pedido_id=None, contato: str = ""
) -> bool:
    """Envia — e, se falhar, some em silêncio para quem está do outro lado.

    A falha não pode ser visível: uma mensagem de erro que só aparece para endereços existentes
    seria o mesmo canal lateral que a equivalência de resposta fecha (FR-083). O servidor registra
    o que aconteceu; o visitante lê a mesma coisa dos dois lados.

    Devolve se o servidor de correio aceitou a mensagem (222, FR-12429). **Quem chama não mostra
    isso a ninguém**: grava no pedido, com `desafio.registrar_envio`, e segue igual.
    """
    if not codigo:
        return False
    try:
        entregar(
            para=para,
            mensagem=compor_codigo(
                codigo=codigo,
                identificacao_da_implantacao=identificacao.da_implantacao(),
                finalidade=finalidade,
            ),
            tipo=(
                ""
                if finalidade == DesafioDeAcesso.Finalidade.ACOMPANHAR
                else dos_envios.CODIGO_DE_ACESSO
            ),
            pedido_id=pedido_id,
            contato=contato,
        )
    except Exception as erro:
        # Sem o endereço e sem o código: o registro técnico diz que falhou, e nada além disso. **Só
        # a classe do erro, e não a exceção** (233, FR-13509): a resposta do servidor de correio
        # repete o destinatário, e com ela o endereço ia ao log que promete não tê-lo. O
        # `code` é o que separa a falha do correio das recusas por limite, que `desafio.py` registra
        # com os seus — antes, as duas eram silêncio igual do lado do candidato e só esta deixava
        # rastro.
        logger.error(
            "Falha ao enviar código de acesso (%s).",
            type(erro).__name__,
            extra={
                "code": "envio_de_codigo_falhou",
                "operation": f"identidade.solicitar_codigo.{(finalidade or 'entrar').lower()}",
            },
        )
        return False
    return True


def avisar_mudanca_de_credencial(
    *, para: str, endereco: str, acao: str, atendimento: str, pessoa: str = ""
) -> None:
    """Avisa a caixa principal de que outra passou a alcançar — ou deixou de alcançar — a conta.

    Sem senha, a lista de credenciais **é** a conta: quem consegue anexar um endereço a ela entra
    por ele para sempre. Este aviso é o único sinal que a pessoa teria de que isso aconteceu, e por
    isso vai para o endereço principal, que é o que a instituição já usa para falar com ela.

    Vai também na remoção, e pela mesma razão: perder uma via de acesso sem saber é como perder a
    conta em silêncio, e a remoção é o passo que um invasor daria depois de anexar a caixa dele.
    """
    if not para:
        return
    try:
        entregar(
            para=para,
            mensagem=compor_mudanca(
                endereco=endereco,
                acao=acao,
                atendimento=atendimento,
                identificacao_da_implantacao=identificacao.da_implantacao(),
            ),
            tipo=dos_envios.MUDANCA_NO_ACESSO,
            pessoa=pessoa,
        )
    except Exception:
        logger.exception("Falha ao avisar mudança de credencial.")


def avisar_pedido_de_recuperacao(*, destinatarios, endereco, escopo, pessoa) -> None:
    """Pediram outro e-mail para a conta, e nada mudou ainda (237, FR-13940).

    **A todos os e-mails dela**: se é golpe, a titular lê em algum. E é o único momento em que o
    aviso ainda chega a tempo de a equipe encerrar o pedido.
    """
    _avisar_da_recuperacao(
        MODELO_DO_PEDIDO_DE_RECUPERACAO,
        dos_envios.PEDIDO_DE_RECUPERACAO,
        destinatarios=destinatarios,
        endereco=endereco,
        escopo=escopo,
        pessoa=pessoa,
    )


def avisar_recuperacao_concluida(*, destinatarios, endereco, escopo, pessoa) -> None:
    """O último aviso aos e-mails que saíram da conta (237, FR-13941)."""
    _avisar_da_recuperacao(
        MODELO_DA_RECUPERACAO_CONCLUIDA,
        dos_envios.MUDANCA_NO_ACESSO,
        destinatarios=destinatarios,
        endereco=endereco,
        escopo=escopo,
        pessoa=pessoa,
    )


def compor_da_recuperacao(modelo, *, endereco, atendimento, identificacao_da_implantacao):
    """O assunto, o texto e o HTML — sem enviar.

    **O e-mail novo vai encoberto** (FR-13942): a caixa antiga pode estar com outra pessoa, e ela
    não precisa saber para onde a titular foi.
    """
    return correio.compor(
        modelo,
        {
            **correio.moldura(identificacao_da_implantacao),
            "endereco": encobrir(endereco),
            "atendimento": atendimento or "o atendimento institucional",
        },
    )


def _avisar_da_recuperacao(modelo, tipo, *, destinatarios, endereco, escopo, pessoa):
    """Um aviso por e-mail. A falha de um não impede os outros, nem desfaz o ato (FR-13942)."""
    mensagem = compor_da_recuperacao(
        modelo,
        endereco=endereco,
        atendimento=identificacao.da_unidade(escopo).canal(),
        identificacao_da_implantacao=identificacao.da_implantacao(),
    )
    for para in destinatarios:
        try:
            entregar(para=para, mensagem=mensagem, tipo=tipo, pessoa=pessoa)
        except Exception as erro:  # noqa: BLE001 — o ato já está gravado
            # Só a classe do erro: a resposta do servidor de correio repete o destinatário.
            logger.error("O aviso da recuperação de acesso não saiu: %s.", type(erro).__name__)
