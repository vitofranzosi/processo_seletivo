"""Quantas situações fazem o sistema enviar mensagem — contadas, e não presumidas (`FR-084`).

**A regra tem um mecanismo de revisão escrito dentro dela**, e esta varredura é o que o torna real:
a `FR-084` da `010` enumera as situações e diz que acrescentar outra exige revisá-la. Sem um teste
que conte, a quarta entraria como as anteriores — uma chamada de `send_mail` num módulo novo, sem
que nada acusasse que a norma ficou para trás.

**A `019` acrescentou a terceira**, e o custo dela é este arquivo: a convocação é ato da
Administração dirigido ao candidato, e não recibo de ato que ele praticou — o critério que unia as
duas primeiras. Admiti-la exigiu a revisão, que está datada na spec e declarada em
`convocacao/application/comunicar.py`.

**A `066` acrescentou a quarta**, pelo mesmo caminho: a `FR-084` foi revisada de novo, com as
redações anteriores preservadas, para admitir o aviso complementar vinculado a ato oficial — a
primeira situação sem efeito nenhum. A data está declarada em `avisos/application/despacho.py`.

**A `134` acrescentou a quinta, sem módulo novo.** O aviso de pendência documental é gravado por um
gesto de quem confere e enviado pelo mesmo despacho da `066`. Por isso a lista deixou de ser um
dicionário por módulo: duas situações moram no mesmo remetente, e a contagem é das situações, e não
dos arquivos. A data da revisão está declarada no despacho, ao lado da da `066`.

**A `167` acrescentou a sétima, também sem módulo novo.** O aviso de agenda é gravado pela
confirmação de quem publica, remarca ou inclui, e enviado pelo mesmo despacho.

**A sexta, o aviso do desfecho da `156`, ficou escrita na norma de 11/11 a 26/12 sem código.** Com
ela implementada, a norma e a lista abaixo dizem o mesmo número.

**A `190` acrescentou a nona, sem módulo novo.** O aviso de cancelamento da inscrição sai do mesmo
módulo da confirmação do envio: os dois são recibo de um ato da própria pessoa. O código que
confirma o cancelamento é o desafio, que a norma já excetua. A data da revisão está declarada em
`inscricoes/application/mensagem.py`.

**A `208` acrescentou a décima e a décima primeira, no mesmo módulo.** O recibo da renúncia à vaga e
o aviso de renúncia sem efeito vão a toda credencial da conta, como o de cancelamento, e a data da
revisão está declarada ao lado da dele.

**A `224` acrescentou a décima terceira, e é a única que não é comunicação com candidato.** A
mensagem de teste do ambiente vai só à caixa institucional de quem a pediu, pela página do
diagnóstico, fora da fila dos avisos. Tem módulo próprio, em `diagnostico/application/`, que
nenhuma verificação importa, e a data da revisão está declarada nele.

**A `179` acrescentou a décima quarta, sem módulo novo**, e é a primeira do despacho que não vai a
candidato: o aviso da programação a quem avalia, no e-mail da conta do membro da comissão.

**A `213` acrescentou a décima quinta e a décima sexta, sem módulo novo**: o lembrete e o
comprovante da convocação, os únicos do despacho que ninguém da comissão pede.

**A `233` acrescentou a décima sétima, com módulo próprio**: o convite para acompanhar as
inscrições de um Edital, a quem não é candidato nem tem conta no GPS.

**A `237` acrescentou a décima oitava, sem módulo novo**: o pedido de recuperação de acesso, a toda
credencial da conta. A conclusão dela é o aviso de mudança de credencial, que já existia.
"""

import ast
import io
import tokenize
from pathlib import Path

import pytest

from processo_seletivo.avisos.application.despacho import (
    REVISAO_DA_FR_084_PELA_066,
    REVISAO_DA_FR_084_PELA_134,
    REVISAO_DA_FR_084_PELA_156,
    REVISAO_DA_FR_084_PELA_167,
    REVISAO_DA_FR_084_PELA_179,
    REVISAO_DA_FR_084_PELA_213,
    REVISAO_DA_FR_084_PELA_214,
)
from processo_seletivo.captacao.mensagem import REVISAO_DA_FR_084_PELA_233
from processo_seletivo.coincidencias.application.notificacoes import REVISAO_DA_FR_084_PELA_182
from processo_seletivo.convocacao.application.comunicar import REVISAO_DA_FR_084
from processo_seletivo.diagnostico.application.mensagem_de_teste import REVISAO_DA_FR_084_PELA_224
from processo_seletivo.identidade.application.mensagem import REVISAO_DA_FR_084_PELA_237
from processo_seletivo.inscricoes.application.mensagem import (
    REVISAO_DA_FR_084_PELA_187,
    REVISAO_DA_FR_084_PELA_208,
)

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
SPEC_DA_010 = Path(__file__).resolve().parents[2] / "specs" / "010-area-do-candidato" / "spec.md"

# As situações da `FR-084` revisada que já têm código, e o módulo onde cada uma vive.
# **Declaradas, e não descobertas**: é a lista contra a qual a varredura compara, e acrescentar uma
# linha aqui é o gesto que obriga a revisar a norma antes — não depois. **Pares, e não dicionário**
# (134): a quarta e a quinta saem do mesmo despacho, e um dicionário por módulo não as contaria.
SITUACOES = (
    ("identidade/application/mensagem.py", "o código de acesso e o aviso de mudança de credencial"),
    ("inscricoes/application/mensagem.py", "a confirmação do envio da inscrição"),
    (
        "convocacao/application/comunicar.py",
        "a convocação, quando o Edital a comunica por mensagem",
    ),
    ("avisos/application/despacho.py", "o aviso complementar vinculado a ato oficial (066)"),
    ("avisos/application/despacho.py", "o aviso de pendência documental (134)"),
    ("avisos/application/despacho.py", "o aviso do desfecho da convocação (156)"),
    ("avisos/application/despacho.py", "o aviso de agenda da Etapa (167)"),
    ("avisos/application/despacho.py", "o aviso da convocação publicada (214)"),
    ("avisos/application/despacho.py", "o aviso de programação a quem avalia (179)"),
    ("avisos/application/despacho.py", "o lembrete da convocação (213)"),
    ("avisos/application/despacho.py", "o comprovante de recebimento da convocação (213)"),
    (
        "coincidencias/application/notificacoes.py",
        "o aviso operacional de abertura de caso de CPF coincidente (182)",
    ),
    ("inscricoes/application/mensagem.py", "o aviso de cancelamento da inscrição (190)"),
    ("inscricoes/application/mensagem.py", "o recibo da renúncia à vaga (208)"),
    ("inscricoes/application/mensagem.py", "o aviso de renúncia sem efeito (208)"),
    (
        "diagnostico/application/mensagem_de_teste.py",
        "a mensagem de teste do ambiente, à caixa de quem a pediu (224)",
    ),
    ("captacao/mensagem.py", "o convite para acompanhar as inscrições de um Edital (233)"),
    ("identidade/application/mensagem.py", "o aviso de pedido de recuperação de acesso (237)"),
)

#: Os módulos que podem pôr mensagem na fila: os das situações, sem repetição.
MODULOS_DAS_SITUACOES = {modulo for modulo, _ in SITUACOES}


#: Os nomes que põem mensagem na fila de envio do Django.
REMETENTES = {"send_mail", "EmailMessage", "EmailMultiAlternatives"}


def _nomes_do_codigo(arquivo):
    """Os identificadores que o arquivo usa **como código**, sem comentário nem literal.

    **Varrer o texto bruto acusaria prosa.** Este repositório explica em comentário por que um
    módulo *não* envia mensagem — `identidade/application/mensagem.py` faz exatamente isso —, e uma
    busca por substring leria a explicação como se fosse a coisa explicada. O teste que existe para
    achar a quarta situação passaria a apontar para um parágrafo.
    """
    codigo = arquivo.read_text(encoding="utf-8")
    fluxo = io.StringIO(codigo).readline
    return {item.string for item in tokenize.generate_tokens(fluxo) if item.type == tokenize.NAME}


def modulos_que_enviam():
    """Todo módulo de produção que põe mensagem na fila de envio."""
    achados = set()
    for arquivo in RAIZ.rglob("*.py"):
        if "migrations" in arquivo.parts:
            continue
        if _nomes_do_codigo(arquivo) & REMETENTES:
            achados.add(str(arquivo.relative_to(RAIZ)))
    return achados


def test_nenhum_modulo_envia_fora_das_situacoes_declaradas():
    """O guarda serve para isto: um `send_mail` novo em módulo não declarado é falha de suíte.

    O modo de errar aqui não dá erro nenhum em produção — dá um Edital comunicando por um caminho
    que a norma da `010` não admite, descoberto por quem recebeu a mensagem.
    """
    assert modulos_que_enviam() <= MODULOS_DAS_SITUACOES, (
        "um módulo novo passou a enviar mensagem: ou ele é uma situação nova — e a FR-084 da 010 "
        "precisa ser revisada de novo antes —, ou o envio não deveria estar ali"
    )


def test_todo_remetente_diz_a_quem_se_responde():
    """FR-14034 da `238`: o `Reply-To` tem uma regra só, e remetente que não a use reprova aqui.

    Errar isto também não dá erro em produção: a resposta do candidato cai na caixa que ninguém lê.
    """
    sem_a_regra = {
        modulo
        for modulo in modulos_que_enviam()
        if "responder_a" not in _nomes_do_codigo(RAIZ / modulo)
    }
    assert sem_a_regra == set()


# --- Todo envio deixa rastro (239) ----------------------------------------------------------------
# Compor uma mensagem não basta para enviá-la: quem a entrega ao servidor é um destes três, e cada
# um grava antes de entregar e depois da resposta. A lista de cima diz **o que** o GPS manda; esta,
# que nada sai sem registro. O aviso de CPF coincidente (182) e o convite (233) estavam na primeira
# e saíam sem deixar nada.

ENTREGAM = {
    "apoio/application/envios.py": "EnvioDeMensagem",
    "avisos/application/despacho.py": "TentativaDeEnvio",
    "diagnostico/application/mensagem_de_teste.py": "MensagemDeTeste",
}
#: Falam com o servidor e não mandam mensagem do GPS: a sonda abre e fecha, e o de homologação é o
#: próprio mecanismo de envio, que recebe a mensagem de um dos três.
SO_CONECTAM = {"diagnostico/sondas/correio.py", "shared/correio_de_homologacao.py"}
#: Os atalhos do Django: compõem e entregam numa chamada, e não passam por registro nenhum.
ATALHOS = {"send_mail", "send_mass_mail", "mail_admins", "mail_managers", "AdminEmailHandler"}
#: O que entrega ou abre a conexão, como método ou função.
ENTREGA = {
    "send",
    "send_messages",
    "sendmail",
    "send_message",
    "get_connection",
    "SMTP",
    "SMTP_SSL",
}


def _entregas(arvore):
    """As chamadas que entregam mensagem ou abrem conexão com o servidor de correio."""
    achadas = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Call):
            nome = getattr(no.func, "attr", getattr(no.func, "id", ""))
            if nome in ENTREGA:
                achadas.add(nome)
    return achadas


def _os_modulos():
    for arquivo in RAIZ.rglob("*.py"):
        if "migrations" not in arquivo.parts:
            yield str(arquivo.relative_to(RAIZ)), arquivo


def test_nenhuma_mensagem_vai_ao_servidor_sem_registro():
    """O envio novo que falhar aqui passa por `apoio.application.envios.enviar`, com um tipo seu."""
    fora = {
        modulo: sorted(achadas)
        for modulo, arquivo in _os_modulos()
        if modulo not in ENTREGAM.keys() | SO_CONECTAM
        and (achadas := _entregas(ast.parse(arquivo.read_text(encoding="utf-8"))))
    }
    assert fora == {}, "mensagem entregue ao servidor sem deixar registro (239, FR-14130)"


def test_ninguem_usa_os_atalhos_do_django():
    culpados = {
        modulo: sorted(usados)
        for modulo, arquivo in _os_modulos()
        if (usados := _nomes_do_codigo(arquivo) & ATALHOS)
    }
    assert culpados == {}
    ajustes = RAIZ.parent / "config" / "settings"
    for arquivo in ajustes.rglob("*.py"):
        assert not _nomes_do_codigo(arquivo) & (ATALHOS | {"ADMINS", "MANAGERS"}), arquivo.name


@pytest.mark.parametrize("modulo, registro", ENTREGAM.items())
def test_quem_entrega_grava_o_registro(modulo, registro):
    assert registro in _nomes_do_codigo(RAIZ / modulo)


@pytest.mark.parametrize(
    "codigo",
    [
        "mensagem.send(fail_silently=False)",
        "conexao.send_messages([mensagem])",
        "get_connection().open()",
        "smtplib.SMTP('servidor')",
    ],
)
def test_a_guarda_ve_o_envio_direto(codigo):
    assert _entregas(ast.parse(codigo))


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_toda_mensagem_esta_na_matriz():
    """A matriz é o que o usuário lê: tipo novo no código que não esteja nela falha (FR-14131)."""
    from processo_seletivo.apoio.domain import nomes as dos_envios
    from processo_seletivo.avisos.domain import nomes as dos_avisos

    matriz = (
        SPEC_DA_010.parents[1] / "239-rastro-de-todo-email" / "contracts" / "matriz.md"
    ).read_text(encoding="utf-8")
    faltam = {t for t in (*dos_envios.MENSAGENS, *dos_avisos.ORIGENS) if f"| `{t}` |" not in matriz}
    assert faltam == set()


def test_a_varredura_le_o_codigo_e_nao_a_prosa(tmp_path):
    """Comentário que **cita** `send_mail` não é um módulo que envia.

    O modo de errar aqui reprova a suíte por um parágrafo, e o parágrafo costuma ser justamente a
    explicação de por que aquele módulo não envia nada.
    """
    so_prosa = tmp_path / "so_prosa.py"
    so_prosa.write_text(
        '"""Este módulo não usa send_mail, e o comentário abaixo diz por quê."""\n'
        "# Nada aqui chama send_mail: o envio mora em `inscricoes`.\n"
        'AVISO = "não chame send_mail daqui"\n',
        encoding="utf-8",
    )
    envia = tmp_path / "envia.py"
    envia.write_text("from django.core.mail import send_mail\n", encoding="utf-8")

    assert not _nomes_do_codigo(so_prosa) & REMETENTES
    assert _nomes_do_codigo(envia) & REMETENTES


def test_sao_dezoito_situacoes_no_codigo():
    """Dezoito no código, como na norma: a última é o pedido de recuperação da `237` (FR-13940).

    A quarta (`066`, `FR-1280`), a quinta (`134`), a sexta (`156`), a da agenda (`167`), a da
    convocação publicada (`214`), a da programação (`179`) e as duas da `213` saem do mesmo
    despacho: são oito situações e um módulo. A confirmação do envio, o aviso de cancelamento e as
    duas da renúncia saem do mesmo módulo das inscrições. A mensagem de teste tem módulo próprio.
    """
    assert len(SITUACOES) == 18
    diagnostico = [s for m, s in SITUACOES if m == "diagnostico/application/mensagem_de_teste.py"]
    assert len(diagnostico) == 1 and "mensagem de teste" in diagnostico[0]
    assert "convocacao/application/comunicar.py" in MODULOS_DAS_SITUACOES
    despacho = [s for m, s in SITUACOES if m == "avisos/application/despacho.py"]
    assert len(despacho) == 8
    assert any("lembrete" in situacao for situacao in despacho)
    assert any("comprovante" in situacao for situacao in despacho)
    assert any("programação" in situacao for situacao in despacho)
    assert any("desfecho" in situacao for situacao in despacho)
    assert any("convocação publicada" in situacao for situacao in despacho)
    assert any("pendência documental" in situacao for situacao in despacho)
    assert any("agenda" in situacao for situacao in despacho)
    assert "coincidencias/application/notificacoes.py" in MODULOS_DAS_SITUACOES
    inscricoes = [s for m, s in SITUACOES if m == "inscricoes/application/mensagem.py"]
    assert len(inscricoes) == 4
    assert any("cancelamento" in situacao for situacao in inscricoes)
    assert sum("renúncia" in situacao for situacao in inscricoes) == 2


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_declaracao_no_codigo_concorda_com_a_norma_escrita():
    """A guarda de implantação existe para que norma e código não fiquem contraditórios (`FR-289`).

    **É aqui que a contradição é achada, e não em tempo de execução.** `comunicar.py` declara a data
    da revisão numa constante em vez de ler `specs/` ao enviar: ler a árvore de documentação de
    dentro do envio faria a convocação falhar, em produção, por ausência de um arquivo que o
    contêiner não carrega — falha pior do que a que a guarda impede. Quem lê as duas é a suíte.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]

    if REVISAO_DA_FR_084:
        assert "revisada pela `019`" in trecho, (
            "o código declara a revisão da FR-084 e a spec não a registra: ou a revisão foi "
            "desfeita, ou REVISAO_DA_FR_084 foi declarada antes de existir"
        )
        assert REVISAO_DA_FR_084 in trecho, "a data declarada não é a que a spec registra"
        assert "três" in trecho, "a redação da 019, preservada, dizia quantas situações admitia"
        assert "Redação anterior" in trecho, (
            "a regra mandava revisá-la, e não substituí-la em silêncio: a redação anterior fica"
        )
    else:
        assert "revisada pela `019`" not in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_066_esta_na_norma_escrita():
    """A quarta situação só existe porque a `FR-084` foi revisada de novo, e por escrito.

    **Revisar, e não substituir.** A regra manda revisá-la para admitir outra situação; a redação
    anterior fica, e é ela que se lê como "Redação anterior" no trecho.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]

    assert f"pela `066` em {REVISAO_DA_FR_084_PELA_066}" in trecho
    assert REVISAO_DA_FR_084_PELA_066 in trecho
    assert "**quatro**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "Redação anterior" in trecho
    assert "Redação original" in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_134_esta_na_norma_escrita():
    """A quinta situação só existe porque a `FR-084` foi revisada pela terceira vez (FR-4601).

    **As três redações anteriores ficam**: a da `066`, a da `019` e a original. Revisar é
    acrescentar por cima, e a guarda confere que nenhuma delas foi apagada no caminho.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]

    assert f"pela `134` em {REVISAO_DA_FR_084_PELA_134}" in trecho
    assert "**cinco**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "aviso de pendência documental" in trecho
    assert "Redação anterior, da revisão da `066`" in trecho
    assert "**quatro**" in trecho, "a redação da 066, preservada, dizia quantas admitia"
    assert "Redação da revisão da `019`" in trecho
    assert "Redação original" in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_156_esta_na_norma_escrita():
    """A sexta situação só existe porque a `FR-084` foi revisada antes do código (156, FR-6429)."""
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `156` em {REVISAO_DA_FR_084_PELA_156}" in trecho
    assert "**seis**" in trecho
    assert "aviso do desfecho" in " ".join(trecho.replace(">", " ").split())
    assert "Redação anterior, da revisão da `134`" in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_182_esta_na_norma_escrita():
    """A oitava situação só existe porque a FR-084 foi revisada antes da implementação."""
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert "pela `182`" in trecho
    assert REVISAO_DA_FR_084_PELA_182 in trecho
    assert "**oito**" in trecho
    assert "aviso operacional de abertura de caso de CPF coincidente" in trecho
    assert "Redação anterior, da revisão da `167`" in trecho
    assert "**sete**" in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_167_esta_na_norma_escrita():
    """A sétima situação só existe porque a `FR-084` foi revisada de novo (167, FR-7230, D-010).

    **A redação da `156` fica**, como ficaram as anteriores: revisar é acrescentar por cima.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `167` em {REVISAO_DA_FR_084_PELA_167}" in trecho
    assert "**sete**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "aviso de agenda" in trecho
    assert "Redação anterior, da revisão da `156`" in trecho
    assert "**seis**" in trecho, "a redação da 156, preservada, dizia quantas admitia"
    assert "Redação anterior, da revisão da `134`" in trecho
    assert "Redação original" in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_187_esta_na_norma_escrita():
    """A nona situação só existe porque a FR-084 foi revisada antes da implementação (190, FR-9217).

    **A redação da `182` fica**, como ficaram as anteriores: revisar é acrescentar por cima.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `190` em {REVISAO_DA_FR_084_PELA_187}" in trecho
    assert "**nove**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "aviso de cancelamento da inscrição" in trecho
    assert "Redação anterior, da revisão da `182`" in trecho
    assert "**oito**" in trecho, "a redação da 182, preservada, dizia quantas admitia"
    assert "Redação anterior, da revisão da `167`" in trecho


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_208_esta_na_norma_escrita():
    """A décima e a décima primeira só existem porque a FR-084 foi revisada (208, FR-11245).

    **A redação da `190` fica**, como ficaram as anteriores: revisar é acrescentar por cima.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `208` em {REVISAO_DA_FR_084_PELA_208}" in trecho
    assert "**onze**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "recibo da renúncia à vaga" in trecho
    assert "aviso de renúncia sem efeito" in trecho
    assert "Redação anterior, da revisão da `190`" in trecho
    assert "**nove**" in trecho, "a redação da 190, preservada, dizia quantas admitia"


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_214_esta_na_norma_escrita():
    """A décima segunda só existe porque a FR-084 foi revisada (214, FR-11847)."""
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `214` em {REVISAO_DA_FR_084_PELA_214}" in trecho
    assert "**doze**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "aviso da convocação" in trecho
    assert "Redação anterior, da revisão da `208`" in trecho
    assert "**onze**" in trecho, "a redação da 208, preservada, dizia quantas admitia"


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_224_esta_na_norma_escrita():
    """A décima terceira só existe porque a FR-084 foi revisada antes do código (224, FR-12661).

    **A redação da `214` fica**, como ficaram as anteriores: revisar é acrescentar por cima. E a
    norma diz o que delimita a décima terceira — não é comunicação com candidato.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `224` em {REVISAO_DA_FR_084_PELA_224}" in trecho
    assert "**treze**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "mensagem de teste do ambiente" in trecho
    assert "não é comunicação com candidato" in trecho
    assert "Redação anterior, da revisão da `214`" in trecho
    assert "**doze**" in trecho, "a redação da 214, preservada, dizia quantas admitia"


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_179_esta_na_norma_escrita():
    """A décima quarta só existe porque a FR-084 foi revisada (179, FR-8229, SC-2849).

    **A redação da `224` fica**, como ficaram as anteriores: revisar é acrescentar por cima.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `179` em {REVISAO_DA_FR_084_PELA_179}" in trecho
    assert "**quatorze**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "**aviso de\n  programação** (`179`)" in trecho
    assert "Redação anterior, da revisão da `224`" in trecho
    assert "**treze**" in trecho, "a redação da 224, preservada, dizia quantas admitia"


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_213_esta_na_norma_escrita():
    """A décima quinta e a décima sexta só existem porque a FR-084 foi revisada (213, FR-11751).

    **A redação da `179` fica**, como ficaram as anteriores: revisar é acrescentar por cima. E a
    norma diz o que admite as duas que ninguém da comissão pede.
    """
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `213` em {REVISAO_DA_FR_084_PELA_213}" in trecho
    assert "**dezesseis**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "**lembrete da\n  convocação** (`213`)" in trecho
    assert "**comprovante de recebimento** (`213`)" in trecho
    assert "saem sem gesto da comissão" in trecho
    assert "Redação anterior, da revisão da `179`" in trecho
    assert "**quatorze**" in trecho, "a redação da 179, preservada, dizia quantas admitia"


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_233_esta_na_norma_escrita():
    """A décima sétima só existe porque a FR-084 foi revisada (233, FR-13503)."""
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `233` em\n  {REVISAO_DA_FR_084_PELA_233}" in trecho
    assert "**dezessete**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "**convite\n  para acompanhar as inscrições** (`233`)" in trecho
    assert "Redação anterior, da revisão da `213`" in trecho
    assert "**dezesseis**" in trecho, "a redação da 213, preservada, dizia quantas admitia"


@pytest.mark.skipif(not SPEC_DA_010.exists(), reason="a árvore de specs não está neste checkout")
def test_a_revisao_da_237_esta_na_norma_escrita():
    """A décima oitava só existe porque a FR-084 foi revisada (237, FR-13940)."""
    texto = SPEC_DA_010.read_text(encoding="utf-8")
    trecho = texto[texto.index("- **FR-084**") : texto.index("- **FR-084a**")]
    assert f"pela `237` em {REVISAO_DA_FR_084_PELA_237}" in trecho
    assert "**dezoito**" in trecho, "a regra vigente precisa dizer quantas situações admite"
    assert "**aviso de pedido de recuperação\n  de acesso** (`237`)" in trecho
    assert "Redação anterior, da revisão da `233`" in trecho
    assert "**dezessete**" in trecho, "a redação da 233, preservada, dizia quantas admitia"
