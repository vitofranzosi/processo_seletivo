"""As seções da gestão e quem as alcança — a barra lateral do shell (076).

A barra está em toda tela, e por isso não pode oferecer o que a autorização recusa: seria o `N-03`
da 038 repetido em 59 telas. Cada item leva o predicado que a **lista** usava para o seu botão
(`R-002`). Desde a 077 a lista não tem mais esses botões (`FR-1740`), e o predicado mora só aqui.
Retirar o link não substitui a recusa — a view de cada destino continua decidindo (`FR-482` da
033).

Nada aqui consulta o banco. As capacidades vêm da sessão (`FR-1715`), e a seção atual sai do
endereço (`R-003`), que é hierárquico de propósito: as rotas da Mesa pendem de `minhas-etapas`.
"""

import re
from dataclasses import dataclass

from django.conf import settings
from django.urls import reverse
from django.utils.functional import SimpleLazyObject

from processo_seletivo.interface import identidade
from processo_seletivo.interface import visao_geral as visao_institucional
from processo_seletivo.novidades import leitura as leitura_das_novidades
from processo_seletivo.unidades.domain.nomes import GERIR as GERIR_AUTORIDADES


def pode_ver_visao(ator):
    # Sem consulta nova: a capacidade já veio na sessão (040, FR-605).
    return ator.can(visao_institucional.CONSULTAR)


def pode_ver_central(ator):
    # A central de captação (232, FR-13443): a permissão, e a chave que a liga no ambiente. Escrita,
    # e não importada: nenhum app importa `captacao`, que é ponta.
    return settings.CENTRAL_DE_CAPTACAO and ator.can("captacao:consultar")


def pode_gerir_autoridades(ator):
    # O caminho para as autoridades da unidade (060), condicionado à permissão pela razão da visão
    # geral: oferecer um destino que a autorização recusa é o `N-03` da 038.
    return ator.can(GERIR_AUTORIDADES)


def pode_gerir_modelos(ator):
    # Os modelos de aviso da unidade (066): por papel, como as autoridades.
    return ator.can("aviso:enviar")


def pode_ver_modelos_de_edital(ator):
    # A biblioteca institucional de Modelos de Edital (188, FR-9044): quem elabora, em qualquer
    # unidade, e quem cura, no escopo institucional. **Não é `pode_gerir_modelos`**, que é dos
    # modelos de aviso da unidade — os dois nomes se parecem, e as duas coisas não.
    return ator.can("edital:elaborar") or ator.can("modelo:curar")


def pode_ver_trilha_da_unidade(ator):
    # A trilha administrativa da unidade (108, `D-001`): a mesma permissão com que o Auditor lê a
    # trilha de todo Edital. No `SECOES`, e não no `SECOES_DE_ACESSO`: o Auditor do seletor a tem.
    # Fora do escopo institucional, como a view: lá não há unidade a ler (`D-003`), e o item levaria
    # a uma recusa.
    from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL

    return ator.can("auditoria:consultar") and ator.institution_scope != ESCOPO_INSTITUCIONAL


def pode_ver_acessos(ator):
    # A gestão de acessos da unidade (107), pela capacidade e não pelo papel (`D-001`): quem concede
    # na unidade é proposta da `106`, e a barra não deve ter opinião sobre ela.
    return ator.can("acesso:consultar")


def pode_administrar_acessos(ator):
    # O nível institucional (107): a capacidade só existe com o escopo institucional ativo, e por
    # isso o item aparece depois da troca no seletor da barra.
    return ator.can("acesso:administrar")


def pode_administrar_unidades(ator):
    # O registro de Unidades (110): a permissão também só existe no escopo institucional, e por
    # isso o item aparece ao lado da administração de acessos, do mesmo papel.
    return ator.can("unidade:administrar")


def pode_habilitar_assistente(ator):
    # A habilitação do assistente (170): como Unidades, a permissão só existe no escopo
    # institucional, e o item aparece ao lado dela, do mesmo papel.
    return ator.can("assistente:habilitar")


def pode_diagnosticar_ambiente(ator):
    # O diagnóstico do ambiente (224): como Unidades e o Assistente, a permissão só existe no
    # escopo institucional, e o item aparece ao lado deles, do mesmo papel.
    return ator.can("ambiente:diagnosticar")


def pode_ver_formalizacao(ator):
    # A página do setor que formaliza (117, `FR-3675`): pela capacidade do papel, sem consulta. A
    # designação se confere na página, e sem ela a lista diz que não há Edital.
    return ator.can("formalizacao:acessar")


def pode_ver_apoio(ator):
    # A consulta de quem responde ao candidato (236): permissão própria, que não abre ficha nem ato.
    return ator.can("apoio:consultar")


def _ha_tutorial_disponivel(ator):
    # Não depende do ator (`Q-GUIA-2`): todos veem todos os tutoriais. Nem do banco: o catálogo é um
    # arquivo da release, lido uma vez.
    from processo_seletivo.guia import catalogo

    return bool(catalogo.disponiveis())


def _toda_identidade(ator):
    # A lista e Minhas Etapas não dependem de papel: a primeira diz a quem não tem papel o que
    # falta, e a segunda é o caminho de quem só tem vínculo (UX-008).
    return True


@dataclass(frozen=True)
class Secao:
    rotulo: str
    rota: str
    grupo: str
    alcanca: object
    # O símbolo no sprite do `base.html` (`FR-1731`). Pelo significado: a pasta do Processo, a
    # prancheta do trabalho alocado, o gráfico da visão, o calendário da agenda, o prédio da
    # unidade, o envelope do aviso, a lista com relógio da trilha, o livro do manual.
    icone: str


ROTA_DAS_NOVIDADES = "interface:novidades"

TRABALHO = "Trabalho"
UNIDADE = "Unidade"
AJUDA = "Ajuda"

# A ordem é a da barra. "Novo Processo Seletivo" não está aqui: é ação, e não lugar (DP-1).
SECOES = (
    Secao("Processos Seletivos", "interface:lista", TRABALHO, _toda_identidade, "i-pasta"),
    # "Minhas Etapas" até a `160` (D-001): o nome mudou, e o endereço não.
    Secao(
        "Minhas atividades", "interface:minhas-etapas", TRABALHO, _toda_identidade, "i-prancheta"
    ),
    Secao("Visão Geral", "interface:visao-geral", TRABALHO, pode_ver_visao, "i-grafico"),
    # A central de captação (232): ao lado da Visão Geral, porque são os mesmos números, ao vivo.
    # Abre fora da moldura da gestão, como o manual, e traz o caminho de volta.
    Secao(
        "Central de captação",
        "interface:central-de-captacao",
        TRABALHO,
        pode_ver_central,
        "i-televisao",
    ),
    # A biblioteca de Modelos de Edital (188): no trabalho, porque é de onde se parte para compor,
    # e ao lado da lista, que é onde o Edital vazio está. Ícone próprio, as duas folhas
    # sobrepostas: cada seção tem o seu (`FR-1731`), e o documento já é do arquivo de configuração.
    Secao(
        "Modelos de Edital",
        "interface:modelos-de-edital",
        TRABALHO,
        pode_ver_modelos_de_edital,
        "i-modelos",
    ),
    # Toda identidade, como a lista: a agenda só mostra cronograma publicado (101, `D-004`).
    Secao("Agenda", "interface:agenda", TRABALHO, _toda_identidade, "i-calendario"),
    # O setor que formaliza (117): no grupo do trabalho, porque é onde ele trabalha. Pelo papel,
    # que o seletor de demonstração oferece como os demais do `PAPEIS`.
    Secao("Formalização", "interface:formalizacao", TRABALHO, pode_ver_formalizacao, "i-pacote"),
    # O Apoio ao atendimento (236): no trabalho, porque é onde se responde a quem escreve.
    Secao("Apoio ao atendimento", "interface:apoio", TRABALHO, pode_ver_apoio, "i-apoio"),
    Secao(
        "Autoridades da unidade",
        "interface:autoridades",
        UNIDADE,
        pode_gerir_autoridades,
        "i-predio",
    ),
    Secao(
        "Modelos de aviso", "interface:modelos-de-aviso", UNIDADE, pode_gerir_modelos, "i-envelope"
    ),
    Secao(
        "Trilha da unidade",
        "interface:trilha-da-unidade",
        UNIDADE,
        pode_ver_trilha_da_unidade,
        "i-trilha",
    ),
    # A orientação do arquivo de configuração (183, FR-8555): "na Documentação da gestão". O manual
    # não pode apontar para ela — o link relativo sairia da pasta servida (`D-002` da `105`) —, e
    # só o cartão da Identificação e a tela de importar a alcançavam: quem quer obter o arquivo
    # antes de ter um Edital vazio não a achava. Toda identidade, porque não mostra dado de Edital.
    # Antes das Novidades, que ficam coladas ao manual (FR-7413 da 168).
    Secao(
        "Arquivo de configuração",
        "interface:arquivo-de-configuracao",
        AJUDA,
        _toda_identidade,
        "i-documento",
    ),
    # O Guia do GPS (203, FR-10720): "como faço", tarefa a tarefa. Antes das Novidades, que ficam
    # coladas ao manual (FR-7413). Só com tutorial disponível no ambiente (`D-005`): uma entrada que
    # leva a uma página vazia seria oferecer o que não existe.
    Secao("Guia do GPS", "interface:guia", AJUDA, _ha_tutorial_disponivel, "i-guia"),
    # O que mudou no produto (168, FR-7413): na ajuda, antes do manual, porque é o que muda toda
    # semana e o manual descreve o todo. Toda identidade, pela razão da Agenda.
    Secao("Novidades", ROTA_DAS_NOVIDADES, AJUDA, _toda_identidade, "i-novidades"),
    # Por último e em grupo próprio: não é lugar de trabalho, e abre o manual fora da moldura da
    # gestão (105, `D-004`). Toda identidade, pela razão da Agenda (`D-001`).
    Secao("Documentação do Sistema", "interface:documentacao", AJUDA, _toda_identidade, "i-livro"),
)


# A gestão de acessos (107), em lista própria, e não no `SECOES`: as capacidades dela só existem no
# modo institucional — o seletor de demonstração desenha só os papéis do `PAPEIS` (`FR-3001` da
# 106) —, e o `SECOES` é a barra que a demonstração percorre inteira. Entra no grupo da unidade,
# antes da ajuda, porque é dela que se fala: quem atua aqui.
SECOES_DE_ACESSO = (
    Secao("Acessos da unidade", "interface:acessos", UNIDADE, pode_ver_acessos, "i-chave"),
    Secao(
        "Administração de acessos",
        "interface:administracao-de-acessos",
        UNIDADE,
        pode_administrar_acessos,
        "i-escudo",
    ),
    Secao(
        "Unidades",
        "interface:unidades",
        UNIDADE,
        pode_administrar_unidades,
        "i-predio",
    ),
    Secao(
        "Assistente do Edital",
        "interface:administracao-do-assistente",
        UNIDADE,
        pode_habilitar_assistente,
        "i-livro",
    ),
    Secao(
        "Diagnóstico do ambiente",
        "interface:diagnostico-do-ambiente",
        UNIDADE,
        pode_diagnosticar_ambiente,
        "i-grafico",
    ),
)


def _secoes_da_barra():
    antes_da_ajuda = [secao for secao in SECOES if secao.grupo != AJUDA]
    ajuda = [secao for secao in SECOES if secao.grupo == AJUDA]
    return (*antes_da_ajuda, *SECOES_DE_ACESSO, *ajuda)


# As telas cuja matriz não cabe ao lado da barra a 1.280 px (DP-4). Nelas a barra fica recolhida
# em qualquer largura, como no celular: a Alocação por Etapa, com nove Etapas, tem ~1.213 px de
# matriz, e a 057 exige que ela caiba sem rolagem interna e com o cabeçalho preso à janela
# (`FR-1062`). Pela rota, e não por marcação na tela, para não tocar o conteúdo dela.
TELAS_LARGAS = frozenset({"interface:alocacoes"})


def secao_da_rota(rota):
    """A seção da barra daquela rota, ou None — a mesma lista que a barra percorre."""
    return next((secao for secao in _secoes_da_barra() if secao.rota == rota), None)


def secao_do_caminho(caminho, enderecos=None):
    """A seção a que pertence a tela daquele endereço — a de prefixo mais longo.

    A lista responde na raiz da gestão, e por isso é o prefixo de todos: toda tela que não está sob
    outra seção é de Processos Seletivos — o Processo, o Edital, a composição, o recurso.
    """
    enderecos = enderecos or _enderecos()
    candidatas = [s for s in _secoes_da_barra() if caminho.startswith(enderecos[s.rota])]
    return max(candidatas, key=lambda s: len(enderecos[s.rota]), default=None)


def declarar_secao(request, rota):
    """A view diz a seção quando o endereço não basta para dizê-la (077, `FR-1752`).

    A Etapa mora sob `minhas-etapas` porque é dali que o avaliador a alcança, mas quem gere a
    comissão chega a ela pela Alocação, que é de Processos Seletivos. Pelo endereço, a barra
    marcava Minhas Etapas e a trilha do cabeçalho, ao lado, dizia Alocação por Etapa: duas
    orientações contraditórias na mesma faixa da tela. Só a view sabe a porta; ela a declara
    antes de renderizar, e a barra, que só se monta quando lida, já a encontra.
    """
    request.secao_da_gestao = rota


def _secao_da_tela(request, enderecos):
    rota = getattr(request, "secao_da_gestao", None)
    if rota is not None:
        return next(secao for secao in _secoes_da_barra() if secao.rota == rota)
    return secao_do_caminho(request.path, enderecos)


def _enderecos():
    # Uma vez por pedido, e não guardado no módulo: o prefixo do endereço é do pedido.
    return {secao.rota: reverse(secao.rota) for secao in _secoes_da_barra()}


def grupos_da_barra(ator, caminho, atual, enderecos, novidades=0):
    """Os grupos com os itens que o ator alcança. Grupo sem item não vem (`FR-1714`).

    `novidades` é quantas notas a identidade não viu, lida da sessão pelo chamador (168): a barra
    continua sem consultar o banco.
    """
    grupos = {}
    for secao in _secoes_da_barra():
        if not secao.alcanca(ator):
            continue
        endereco = enderecos[secao.rota]
        grupos.setdefault(secao.grupo, []).append(
            {
                "rotulo": secao.rotulo,
                "endereco": endereco,
                "icone": secao.icone,
                # Na própria página, `page`; abaixo dela, `true` — a tela é daquela seção.
                "atual": ("page" if caminho == endereco else "true") if secao is atual else "",
                "contagem": novidades if secao.rota == ROTA_DAS_NOVIDADES else 0,
                "rotulo_da_contagem": leitura_das_novidades.rotulo_da_contagem(novidades),
            }
        )
    return [{"nome": nome, "itens": itens} for nome, itens in grupos.items()]


def iniciais(nome):
    """As duas letras do avatar da barra recolhida: `gustavo.gestor` vira `GG`, `ana` vira `A`.

    O nome da demonstração é um identificador, e não um nome civil: as partes se separam por ponto,
    hífen, sublinhado ou espaço. O diretório institucional, quando chegar, traz o nome de verdade.
    """
    partes = [parte for parte in re.split(r"[.\-_\s]+", nome or "") if parte]
    return "".join(parte[0] for parte in partes[:2]).upper()


def _navegacao(request):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return {}
    enderecos = _enderecos()
    atual = _secao_da_tela(request, enderecos)
    return {
        "barra": grupos_da_barra(
            ator, request.path, atual, enderecos, leitura_das_novidades.contagem(request, ator)
        ),
        "no_topo": getattr(request.resolver_match, "view_name", None) in TELAS_LARGAS,
        # Do nome, e não do identificador (107, `FR-3103`): `pessoa-1b4e…` dava "P1".
        "iniciais": iniciais(identidade.nome_do_ator(request, ator)),
        "secao_atual": atual.rotulo if atual else "",
    }


def contexto_da_navegacao(request):
    """A barra e a seção atual, a todo template da gestão, sob o nome `navegacao`.

    **Preguiçosa**: só se monta quando o `base.html` a lê. O processador roda em toda resposta, e
    os fragmentos que o htmx troca — muitos por minuto na composição — não têm barra. No portal,
    que também não tem, ele nem a oferece.
    """
    if not request.path.startswith(reverse("interface:lista")):
        return {}
    return {"navegacao": SimpleLazyObject(lambda: _navegacao(request))}
