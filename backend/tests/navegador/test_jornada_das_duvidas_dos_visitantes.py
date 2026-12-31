"""Da página do Edital às dúvidas dos visitantes, num navegador de verdade (258, SC-9206).

O Gestor abre a página pelo link do Edital, filtra, abre uma resposta que não esclareceu e pagina; e
a mesma página, a 375 px, não rola de lado (UX-4901). Sem script nenhum da tela (UX-4906).
"""

import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.duvidas.domain.estruturas import NAO_INFORMA, RESPONDIDA  # noqa: E402
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (  # noqa: E402
    INDISPONIVEL,
    PAGINA,
    RESPONDIDA_E_CONFERIDA,
    RESPOSTA_DA_SUGESTAO,
)
from processo_seletivo.duvidas.models import TrocaDoPiloto, UsoDoAssistente  # noqa: E402
from tests.fixtures.corpus import publicar_do_corpus  # noqa: E402
from tests.seguranca.apoio import pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

GIL = {"nome": "Gil Gestor", "email": "gil@ifes.edu.br"}
DOCUMENTO = {
    "natureza": "Texto do Edital",
    "lugar": "Documento exigido “Histórico escolar”",
    "conteudo": "Cópia digitalizada legível, frente e verso, dispensada a autenticação.",
}
PERGUNTAS = (
    ("Preciso autenticar o histórico em cartório?", RESPONDIDA, False, [DOCUMENTO]),
    ("Posso usar a nota do Enem de 2019?", NAO_INFORMA, False, []),
    ("Servidor em estágio probatório pode se inscrever?", NAO_INFORMA, None, []),
    ("Fiz a graduação fora do país, meu CPF é [CPF]. Preciso revalidar?", NAO_INFORMA, False, []),
    ("Até quando mando os documentos?", RESPONDIDA, True, [DOCUMENTO]),
)


def _semear(edital):
    agora = timezone.now()

    def trocar(n, pergunta, tipo, esclareceu, fontes, estado=RESPONDIDA_E_CONFERIDA):
        fontes = [{**fonte, "id": f"F{i}"} for i, fonte in enumerate(fontes, 1)]
        texto = (
            "O Edital pede a cópia digitalizada legível, frente e verso."
            if fontes
            else "Não encontrei regra sobre isso no que consultei."
        )
        troca = TrocaDoPiloto.objects.create(
            conversa=uuid.uuid4(),
            ordem=1,
            edital=edital,
            instante=agora,
            origem=PAGINA,
            pergunta=pergunta,
            estado=estado,
            tipo=tipo,
            esclareceu=esclareceu,
            trechos=[{"natureza": "explicacao", "texto": texto, "fontes": []}],
            fontes_citadas=fontes,
            servico="litellm",
            modelo_configurado="m",
            versao_das_instrucoes="1",
        )
        TrocaDoPiloto.objects.filter(pk=troca.pk).update(criada_em=agora - timedelta(minutes=7 * n))

    for n, dados in enumerate(PERGUNTAS):
        trocar(n, *dados)
    for n in range(24):
        trocar(10 + n, f"Dúvida sobre o polo {n + 1}", NAO_INFORMA, None, [])
    for n in range(6):
        trocar(50 + n, "Quais são as próximas datas?", RESPONDIDA, None, [], RESPOSTA_DA_SUGESTAO)
    trocar(60, "O serviço caiu?", "", None, [], INDISPONIVEL)
    # O que já saiu pela retenção, e só existe como número.
    UsoDoAssistente.objects.create(
        edital=edital,
        mes=(agora - timedelta(days=120)).date().replace(day=1),
        estado=RESPONDIDA_E_CONFERIDA,
        tipo=RESPONDIDA,
        perguntas=1148,
        conversas=380,
        esclareceu=230,
        nao_esclareceu=61,
    )


def test_do_edital_a_resposta_que_nao_esclareceu(jornada, api_client):
    edital, _ = publicar_do_corpus(api_client, "91", chave="visitantes91")
    _semear(edital)
    vincular(pessoa("gil", **GIL), edital.institution_scope, "gestor")
    pagina = jornada.pessoa()
    jornada.entrar(pagina, "gil", **GIL)
    pagina.goto(jornada.servidor.url + reverse("interface:detalhe", args=[edital.id]))
    pagina.locator(".cc-historico > summary").click()
    pagina.get_by_role("link", name="Dúvidas dos visitantes").click()

    expect(pagina.get_by_role("heading", name="Dúvidas dos visitantes")).to_be_visible()
    resumo = pagina.get_by_role("list", name="Resumo de todo o período")
    expect(resumo).to_contain_text("1.184 perguntas")
    expect(resumo).to_contain_text("das avaliações dizem que esclareceu: 231 de 295")
    jornada.capturar(pagina, "merecem-atencao")

    filtros = pagina.get_by_role("navigation", name="Filtrar as perguntas")
    filtros.get_by_role("link", name="Não esclareceu").click()
    expect(filtros.locator("[aria-current=page]")).to_contain_text("Não esclareceu")
    linhas = pagina.locator(".lista-de-duvidas > li")
    expect(linhas).to_have_count(3)
    linhas.nth(0).locator("summary").click()
    expect(linhas.nth(0).get_by_text("O Edital pede a cópia digitalizada")).to_be_visible()
    expect(linhas.nth(0).get_by_text("dispensada a autenticação")).to_be_visible()
    jornada.capturar(pagina, "nao-esclareceu")

    filtros.get_by_role("link", name="Informação não encontrada").click()
    expect(linhas).to_have_count(20)
    pagina.get_by_role("link", name="Próxima").click()
    expect(linhas).to_have_count(7)
    expect(filtros.locator("[aria-current=page]")).to_contain_text("Informação não encontrada")

    # O universo das perguntas: a que esclareceu e a que falhou também se leem.
    filtros.get_by_role("link", name="Todas as perguntas").click()
    expect(linhas).to_have_count(20)
    esclarecida = linhas.filter(has_text="Até quando mando os documentos?")
    expect(esclarecida.get_by_text("Esclareceu", exact=True)).to_be_visible()
    esclarecida.locator("summary").click()
    expect(esclarecida.get_by_text("dispensada a autenticação")).to_be_visible()
    jornada.capturar(pagina, "todas-as-perguntas")
    pagina.get_by_role("link", name="Próxima").click()
    falhou = linhas.filter(has_text="O serviço caiu?")
    falhou.locator("summary").click()
    expect(falhou.get_by_text("não conseguiu responder agora")).to_be_visible()

    # A 375 px, a página inteira, com uma pergunta aberta.
    pagina.set_viewport_size({"width": 375, "height": 812})
    filtros.get_by_role("link", name="Não esclareceu").click()
    linhas.nth(0).locator("summary").click()
    assert pagina.evaluate("document.documentElement.scrollWidth") <= 375
    # E com a fonte larga do Android e do runner. A captura volta à comum.
    pagina.evaluate("document.body.style.fontFamily = 'Verdana, \"DejaVu Sans\", sans-serif'")
    assert pagina.evaluate("document.documentElement.scrollWidth") <= 375
    pagina.evaluate("document.body.style.fontFamily = ''")
    jornada.capturar(pagina, "375")

    # Sem pergunta guardada, e com números: a página diz por quê.
    TrocaDoPiloto.objects.filter(edital=edital).delete()
    pagina.set_viewport_size({"width": 1280, "height": 900})
    pagina.reload()
    expect(pagina.get_by_text("não estão mais disponíveis")).to_be_visible()
    expect(resumo).to_contain_text("1.148 perguntas")
    jornada.capturar(pagina, "ja-sairam")
