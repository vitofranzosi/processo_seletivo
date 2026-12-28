"""Para onde foi cada vaga sem quem a ocupasse, como o público e o relatório leem (155, US7).

**Nenhum nome nem protocolo** (FR-6337): nada aqui lê inscrição. **Os nomes são os da versão que o
ato leu**, e não os de hoje: uma Retificação que renomeie a lista não reescreve o que o ato disse.

**Custo fixo**: duas consultas, e nenhuma por ato. A versão vem junto, porque é dela o nome da lista
e a frase que o Edital publicou.
"""

from django.db.models import Q

from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.editais.domain.recortes import recortes_do_perfil
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import MovimentoDeVaga, VagaNaoPreenchida
from processo_seletivo.shared.tempo import ZONA


def destinacoes_publicas(edital):
    """`[{"data", "frase", "fundamento"}]`, do mais recente ao mais antigo (FR-6337, FR-6338).

    A frase diz origem, destino e quantidade; o desfazimento é item próprio, que cita a data do que
    desfaz — nada some (FR-6336). **O movimento que a apuração gravou entra também** (FR-6316): quem
    lê quer saber para onde a vaga foi, e não por qual caminho do sistema.

    **O fundamento do desfazimento não vai a público**: é o motivo de quem corrige um engano, texto
    interno do ato, e continua na ocupação e na trilha.
    """
    movimentos = (
        MovimentoDeVaga.objects.filter(Q(edital=edital) | Q(apuracao__edital=edital))
        .select_related(
            "versao__source_publication", "apuracao__versao__source_publication", "desfaz"
        )
        .defer("apuracao__universo")
    )
    declaracoes = VagaNaoPreenchida.objects.filter(edital=edital).select_related("versao", "desfaz")
    itens = [_do_movimento(m) for m in movimentos] + [_da_declaracao(d) for d in declaracoes]
    return sorted(itens, key=lambda item: item["data"], reverse=True)


def _do_movimento(movimento):
    from processo_seletivo.ocupacao.application.destinacao import frase_publicada
    from processo_seletivo.ocupacao.domain import reversao

    lida = movimento.apuracao
    versao = movimento.versao or lida.versao
    perfil_id = movimento.perfil_id or lida.perfil_id
    vagas, dia = _vagas(movimento.quantidade), _dia(movimento.registrado_em)
    if movimento.especie == nomes.MOVIMENTO_DESFAZIMENTO:
        onde = _onde(versao, perfil_id, movimento.destino_lista_id)
        return {
            "data": movimento.registrado_em,
            "frase": f"A destinação de {_dia(movimento.desfaz.registrado_em)} foi desfeita em "
            f"{dia}: {vagas} de volta à {onde}.",
            "fundamento": "",
        }
    uma = movimento.quantidade == 1
    onde = _onde(versao, perfil_id, movimento.origem_lista_id)
    perfil = por_identidade((versao.content or {}).get("profiles"), perfil_id) or {}
    return {
        "data": movimento.registrado_em,
        "frase": f"{vagas} da {onde} {'foi destinada' if uma else 'foram destinadas'} à ampla "
        f"concorrência em {dia}.",
        # A frase do Edital sozinha: a versão, que o fundamento gravado também diz, é da comissão. A
        # transcrita (184) não está na versão, e então vale o que o ato gravou.
        "fundamento": frase_publicada(versao, reversao.declarada(perfil)) or movimento.fundamento,
    }


def _da_declaracao(declaracao):
    onde = _onde(declaracao.versao, declaracao.perfil_id, declaracao.lista_id)
    vagas, dia = _vagas(declaracao.quantidade), _dia(declaracao.registrado_em)
    uma = declaracao.quantidade == 1
    if declaracao.especie == nomes.NAO_PREENCHIDA_DESFAZIMENTO:
        return {
            "data": declaracao.registrado_em,
            "frase": f"A declaração de {_dia(declaracao.desfaz.registrado_em)} foi desfeita em "
            f"{dia}: {vagas} da {onde} de volta às vagas a ocupar.",
            "fundamento": "",
        }
    return {
        "data": declaracao.registrado_em,
        "frase": f"{vagas} da {onde} "
        + ("foi declarada não preenchida" if uma else "foram declaradas não preenchidas")
        + f" em {dia}.",
        "fundamento": declaracao.fundamento if declaracao.fundamento_publico else "",
    }


def _onde(versao, perfil_id, lista_id):
    """`lista «PPP» de Professor`, com os nomes que a versão do ato publicou."""
    conteudo = versao.content or {}
    perfil = por_identidade(conteudo.get("profiles"), perfil_id) or {}
    nome = perfil.get("name") or "perfil de vaga"
    if lista_id is None:
        return f"ampla concorrência de {nome}"
    rotulo = next(
        (
            r
            for i, r in recortes_do_perfil(conteudo, perfil_id=perfil_id)
            if str(i) == str(lista_id)
        ),
        "reservada",
    )
    return f"lista «{rotulo}» de {nome}"


def _vagas(quantidade):
    return f"{quantidade} vaga" if quantidade == 1 else f"{quantidade} vagas"


def _dia(instante):
    return instante.astimezone(ZONA).strftime("%d/%m/%Y")


__all__ = ["destinacoes_publicas"]
