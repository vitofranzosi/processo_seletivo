"""A linha de "Minhas atividades" como chega ao navegador (196, UX-1502, UX-1504, UX-1506).

Sem banco: o modelo `_atividade.html` com grupos montados à mão. Prende o que a pessoa lê em cada
coluna — a situação em palavra, a data com a origem, quem resolve o impedimento, o verbo do botão —,
e o que ela não pode ler: "atrasado", nem botão primário fora de "Requerem sua ação".
"""

import re
import uuid
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.template.loader import render_to_string

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface.providencias import Providencia

BRT = ZoneInfo("America/Sao_Paulo")
EDITAL = SimpleNamespace(id=uuid.uuid4(), number="SIM18", year=2026)


def grupo(ato, *, situacao=a.PENDENTE, vencida=False, bases=(at.PRESIDENCIA,), **extra):
    item = Providencia(
        natureza=extra.pop("natureza", a.AVALIAR),
        chave=("x", ato),
        onde="Verificação da autodeclaração",
        lugar="Verificação da autodeclaração",
        ato=ato,
        situacao=situacao,
        responsavel=a.CONDUZ,
        sua=situacao in a.A_PRATICAR,
        url="/gestao/destino" if situacao in a.A_PRATICAR else "",
        **extra,
    )
    linha = at.Linha(item, EDITAL, bases, c.NOMES[c.AVALIACAO], 0, vencida)
    return at.Grupo([linha])


def linha_html(g, secao, atividades=None):
    return render_to_string(
        "interface/_atividade.html",
        {"grupo": g, "secao": secao, "atividades": atividades or at.Atividades()},
    )


def texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def test_a_vencida_diz_venceu_a_data_e_a_origem_e_nunca_atrasado():
    g = grupo(
        "Avaliar 3 inscrições",
        vencida=True,
        ate=datetime(2026, 12, 15, 23, tzinfo=BRT),
        origem=a.ORIGEM_PERIODO_DA_ETAPA,
    )
    html = linha_html(g, at.REQUEREM)
    assert 'class="atividade vencida"' in html
    assert "! Vencida" in texto(html)
    assert "venceu em 15/12" in texto(html)
    assert "período da Etapa, no Cronograma" in html
    assert 'class="botao" href="/gestao/destino">Avaliar</a>' in html
    assert "atrasad" not in html.lower()


def test_a_pendente_com_prazo_diz_ate_e_a_sem_data_o_diz():
    com = grupo(
        "Avaliar 5 inscrições",
        ate=datetime(2026, 12, 24, 23, tzinfo=BRT),
        origem=a.ORIGEM_PERIODO_DA_ETAPA,
    )
    assert "até 24/12" in texto(linha_html(com, at.REQUEREM))
    sem = grupo("Emitir a ordem", natureza=a.ORDEM)
    html = linha_html(sem, at.REQUEREM)
    assert "● Agora" in texto(html)
    assert 'aria-label="sem data">—<' in html
    # O verbo do nome do ato, e não o do termo do GPS (U2): "Classificar a lista".
    assert ">Classificar</a>" in html


def test_se_preciso_tem_sinal_vazado_e_botao_secundario():
    """UX-1504."""
    g = grupo("Convocar a próxima pessoa da fila", natureza=a.CONVOCACAO, condicional=True)
    html = linha_html(g, at.SE_PRECISO)
    assert 'class="atividade condicional"' in html
    assert "○ Se preciso" in texto(html)
    assert 'class="botao secundario" href="/gestao/destino">Convocar</a>' in html


def test_a_impedida_diz_quem_resolve_e_so_tem_botao_quando_a_pessoa_resolve():
    """UX-1502, FR-9818."""
    g = grupo(
        "Congelar a relação",
        situacao=a.IMPEDIDO,
        razao="falta a data da extração no Edital",
        quem_resolve=a.RETIFICA,
    )
    html = linha_html(g, at.IMPEDIDAS)
    assert "⊘ Impedida" in texto(html)
    assert "resolve quem elabora retificações" in texto(html)
    assert "falta a data da extração no Edital" in html
    assert "botao" not in html
    com_saida = grupo(
        "Congelar a relação",
        situacao=a.IMPEDIDO,
        quem_resolve=a.RETIFICA,
        pode_resolver=True,
        url_da_saida="/gestao/retificar",
    )
    assert 'href="/gestao/retificar">Resolver</a>' in linha_html(com_saida, at.IMPEDIDAS)
    sem_quem = grupo("Determinar quem participa", situacao=a.IMPEDIDO)
    assert "o GPS não identifica quem resolve" in linha_html(sem_quem, at.IMPEDIDAS)


def test_a_espera_nao_tem_link_nem_botao_e_a_atividade_propria_diz_disponivel():
    """FR-9832, D-013."""
    g = grupo(
        "Publicar o resultado definitivo",
        situacao=a.AGUARDA,
        ate=datetime(2026, 12, 22, 18, tzinfo=BRT),
        origem=a.ORIGEM_PRAZO_RECURSAL,
    )
    html = linha_html(g, at.AGUARDANDO)
    assert "<a " not in html
    assert "◷ 22/12" in texto(html)
    assert "disponível em 22/12" in texto(html)
    assert "prazo de recurso aberto pela publicação" in html
    alheia = grupo(
        "Resposta de 2 convocações",
        situacao=a.AGUARDA,
        bases=at.SEM_BASE,
        ate=datetime(2026, 12, 30, 18, tzinfo=BRT),
        origem=a.ORIGEM_PRAZO_DO_CANDIDATO,
    )
    assert "até 30/12" in texto(linha_html(alheia, at.AGUARDANDO))


def test_a_pilula_some_com_uma_base_so_e_diz_o_atribuido_em_verde():
    """FR-9812, FR-9813."""
    g = grupo("Emitir a ordem", bases=(at.PRESIDENCIA, at.GESTAO))
    html = linha_html(g, at.REQUEREM)
    assert 'class="base-da-atividade atribuida">Presidência<' in html
    assert 'class="base-da-atividade">Gestão<' in html
    so_uma = at.Atividades(requerem=[grupo("Emitir a ordem")])
    assert "base-da-atividade" not in linha_html(so_uma.requerem[0], at.REQUEREM, so_uma)
