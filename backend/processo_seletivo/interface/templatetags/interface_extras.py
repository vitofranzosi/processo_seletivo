"""Apresentação de valores do domínio. Nenhuma regra aqui — só como o dado é lido."""

from datetime import datetime
from decimal import Decimal, InvalidOperation

from django import template
from django.http import QueryDict
from django.utils import timezone
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

from processo_seletivo.convocacao.domain import vocabulario_dos_documentos
from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.interface import andamento
from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento

register = template.Library()


@register.simple_tag
def ajuda_do_contato():
    """A ajuda do e-mail de contato (238, FR-14005), a mesma nas três telas que o pedem."""
    from processo_seletivo.editais.domain.contato import AJUDA_DO_EMAIL

    return AJUDA_DO_EMAIL


@register.simple_tag
def nome_da_pagina(chave):
    """O nome da página que avisa, comunica ou publica, da tabela única (U2, B8).

    Chave desconhecida é erro, e não texto vazio: um título em branco passaria pela suíte calado.
    """
    from processo_seletivo.interface.conceitos import CANAIS

    return CANAIS[chave]


@register.simple_tag
def nome_do_ato(natureza, avanca=False):
    """O nome do ato, o mesmo do Centro e de Minhas atividades (U2, B7): "Classificar a lista".

    `avanca` só importa no corte: ele alimenta uma Etapa, e o ato é "Definir quem avança" (267)."""
    from processo_seletivo.interface.conceitos import CONCEITOS, nome_do_corte

    return nome_do_corte(avanca) if natureza == "corte" else CONCEITOS[natureza]["simples"]


@register.simple_tag
def o_que_o_corte_define(avanca=False):
    """ "quem avança" ou "até quem pode ser convocado": o nome do ato sem o verbo (267)."""
    from processo_seletivo.interface.conceitos import nome_do_corte

    return nome_do_corte(avanca).removeprefix("Definir ")


@register.simple_tag
def termo_do_ato(natureza):
    """O termo do GPS, para a linha pequena "no GPS: …" na tela do próprio ato (U2, B7)."""
    from processo_seletivo.interface.conceitos import CONCEITOS

    return CONCEITOS[natureza]["termo"]


#: Como o cálculo grava a falta de nota. O registro não muda; só a leitura dele (273).
SEM_NOTA_GRAVADO = "Sem pontuação nas Etapas enumeradas:"


@register.filter
def motivo_sem_jargao(motivo):
    """O motivo gravado de quem ficou sem posição, sem "Etapas enumeradas" (273)."""
    motivo = motivo or ""
    if motivo.startswith(SEM_NOTA_GRAVADO):
        return "Sem nota em:" + motivo.removeprefix(SEM_NOTA_GRAVADO)
    return motivo


@register.filter
def reenviados(quantos, forma=""):
    """A contagem do reenviado, com o nome da `154` (FR-6212, D-004), e não um terceiro nome.

    `"rotulo"` é a forma do resumo de cartões, em que o número vem à parte, em destaque:
    *"Reenviados — aguardando nova conferência"*. Sem forma, a contagem corrida da condução.
    """
    if forma == "rotulo":
        return vocabulario_dos_documentos.rotulo_da_contagem(quantos)
    return vocabulario_dos_documentos.reenviados(quantos)


# Edital e Processo usam a forma masculina; Retificação, a feminina. Sem as duas, a trilha
# de auditoria mistura "Em revisão → HOMOLOGADA" com o código cru na tela.
SITUACOES = {
    "EM_ELABORACAO": "Em elaboração",
    "EM_REVISAO": "Em revisão",
    "HOMOLOGADO": "Homologado",
    "HOMOLOGADA": "Homologada",
    "PUBLICADO": "Publicado",
    "PUBLICADA": "Publicada",
    "ENCERRADO": "Encerrado",
    "CANCELADO": "Cancelado",
    "CANCELADA": "Cancelada",
    "ATIVO": "Ativo",
}


@register.filter
def forma_de_atender(forma):
    """*"Pessoalmente"*, a palavra que o Edital publicado usa (217)."""
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
        forma_de_atender_por_extenso,
    )

    return forma_de_atender_por_extenso(forma)


@register.filter
def especie_da_convocacao(especie):
    """O rótulo da espécie nas telas da gestão (263, UX-5201): "Para vaga disponível".

    É a palavra do fundamento que o candidato lê ("Convocação para vaga disponível"). O rótulo do
    modelo, "Para vaga que vagou", continua onde outros o leem: o portal e o Apoio, que mostra o que
    o portal mostra.
    """
    from processo_seletivo.convocacao.domain import nomes
    from processo_seletivo.convocacao.models import Convocacao

    if especie == nomes.SUPLENCIA:
        return "Para vaga disponível"
    return dict(Convocacao._meta.get_field("especie").choices).get(especie, especie)


@register.filter
def nao_chegaram(resposta):
    """*"chegaram: Certidão, Histórico e o Requerimento de Matrícula"* (211, FR-11512, UX-3100).

    Depois de um "não": o que a pessoa devia nesta chamada e não enviou. Dois nomes cabem na linha;
    de três documentos em diante, o número.
    """
    nomes = [lido.nome for lido in resposta.por_apresentar]
    itens = [f"{len(nomes)} documentos"] if len(nomes) > 2 else list(nomes)
    # O obrigatório dado por pendente sem que a pessoa o tenha enviado também não chegou.
    pendentes = [lido.nome for lido in resposta.desconformes if not lido.apresentado_pela_pessoa]
    itens += [f"{nome}, pendente" for nome in pendentes]
    if resposta.requerimento.falta_na_chamada:
        itens.append(
            "o Requerimento de Matrícula"
            + (", começado e não enviado" if resposta.requerimento.comecado else "")
        )
    plural = len(nomes) > 1 or len(itens) > 1
    # Ponto e vírgula só na lista de três ou mais: o nome do documento pode ter vírgula.
    ligacao = " e " if len(itens) == 2 else "; e "
    lista = itens[0] if len(itens) == 1 else "; ".join(itens[:-1]) + ligacao + itens[-1]
    return f"{'chegaram' if plural else 'chegou'}: {lista}"


@register.filter
def inicial_minuscula(texto):
    """ "Consolidar a Prova Prática" → "consolidar a Prova Prática", no meio de uma frase (136).

    O `lower` do Django baixava a frase inteira, e com ela o nome da Etapa, o código da lista e o
    "Edital" que os atos e os papéis carregam.
    """
    texto = str(texto or "")
    return texto[:1].lower() + texto[1:]


@register.filter
def ancora_do_recorte(lista_id):
    """O id do recorte na tela do sorteio, da mesma função que o põe no endereço da providência
    (139, FR-4762): a tela e a derivação não escrevem a regra cada uma."""
    return andamento.ancora_do_recorte(lista_id)


@register.filter
def ancora_do_sorteio(lista_id):
    """O id da execução da lista na tela do sorteio (142, FR-4915), da mesma função da derivação."""
    return andamento.ancora_do_sorteio(lista_id)


@register.filter
def ancora_da_ordem(lista_id):
    """O id da ordem gravada da lista no passo 4 da tela do sorteio (142)."""
    return andamento.ancora_da_ordem(lista_id)


@register.filter
def situacao(valor):
    return SITUACOES.get(valor, valor)


# Em minúscula e no meio da frase: as telas do reaproveitamento dizem "Requerimento de Matrícula na
# convocação", e o rótulo do seletor da etapa Inscrição começa frase.
MOMENTOS_DO_REQUERIMENTO = {
    nomes_do_requerimento.NA_INSCRICAO: "na inscrição",
    nomes_do_requerimento.NA_CONVOCACAO: "na convocação",
}


@register.filter
def momento_do_requerimento(valor):
    return MOMENTOS_DO_REQUERIMENTO.get(valor, valor)


@register.simple_tag
def recusa_de(recusas, prefixo, indice, campo, sub=None):
    """A mensagem de recusa daquele controle, ou vazio.

    Existe como tag, e não como filtro, porque o `id` do controle é composto de três partes —
    `perfil-3-immediateVacancies` — e `{% include ... with alvo="perfil-{{ indice }}-..." %}` não
    interpola: dentro de uma tag, `{{ }}` é texto literal, e o alvo nunca casaria.

    `sub` é a quarta parte, e existe para as coleções aninhadas no Perfil, cujo controle se chama
    `linha-3-1-immediateVacancies`. Sem ela, a recusa que o domínio ancora na **linha** só teria
    onde aparecer no resumo, e quem compõe um Edital de sete polos teria de procurar em qual deles
    o número não fecha (025, E2E25-003).
    """
    partes = [prefixo, str(indice)] + ([str(sub)] if sub is not None else []) + [campo]
    return (recusas or {}).get("-".join(partes), "")


@register.filter
def dicionario_simples(dados, chave):
    """Valor de uma chave — o que o template não consegue fazer sozinho.

    Existe para `_recusa.html` ler a mensagem daquele campo entre as recusas da tela.
    """
    return (dados or {}).get(chave, "")


@register.filter
def rotulo_do_ato(chave):
    """O nome humano do ato praticado, lido da tabela que já o declara.

    A faixa dizia "Ato registrado: submeter." porque passava a chave pelo filtro `situacao`, que
    mapeia **situações** — `submeter` não está lá, e o filtro devolve o que não conhece. A trilha
    de auditoria, ao lado, sempre escreveu "Submissão para revisão" corretamente: o rótulo existia
    e não era consultado.
    """
    from processo_seletivo.interface import atos, atos_processo, atos_retificacao

    for tabela in (atos.ATOS, atos_retificacao.ATOS, atos_processo.ATOS):
        ato = tabela.get(valor := str(chave))
        if ato is not None:
            return ato.rotulo
    return SITUACOES.get(valor, valor)


@register.filter
def dicionario(dados, referencia):
    """Lê `campo:<referência>` do que foi enviado, para reexibir sem perder o digitado.

    A referência é a posição do campo no formulário, não o caminho normativo: a tela de
    Retificação não expõe representação a quem elabora (FR-019).
    """
    return dados.get(f"campo:{referencia}", "") if dados else ""


@register.filter
def plural(quantidade, formas):
    """Plural em português não se resolve com sufixo: Edital vira Editais, não Editalis."""
    singular, _, plural_ = str(formas).partition(",")
    return singular if quantidade == 1 else (plural_ or singular)


@register.filter
def contagem(quantidade, formas):
    """`1 vaga`, `3 vagas imediatas`: o número e as palavras no número dele (057, FR-1058).

    A tela escrevia `vaga(s) imediata(s)` em quatro módulos, cada um com a sua grafia; o lugar de
    resolver o plural é um só, e é este, ao lado de `plural`.
    """
    return f"{quantidade} {plural(quantidade, formas)}"


@register.filter
def legenda_do_perfil(perfil):
    """`Perfil LP03 — Vitória`: o que distingue um cartão dos outros (052, FR-944).

    A legenda era *"Perfil de Vaga"* em todos, e o código morava no valor de um campo — que a busca
    do navegador não encontra e que o leitor de tela, navegando por grupos, anunciava sete vezes
    igual. A localidade vem antes da denominação porque é ela que distingue os polos; sem polo, a
    denominação é o que resta. Sem código, o Perfil ainda não tem nome a dar.
    """
    codigo = (perfil.get("code") or "").strip()
    if not codigo:
        return "Perfil novo"
    complemento = (perfil.get("locality") or "").strip() or (perfil.get("name") or "").strip()
    return f"Perfil {codigo} — {complemento}" if complemento else f"Perfil {codigo}"


@register.filter
def marcado(dados, referencia):
    """A marcação de remoção precisa voltar marcada depois do POST, como os campos digitados."""
    return bool(dados and dados.get(f"remover:{referencia}"))


BASES_DE_AUTORIZACAO = {
    "comissao:presidir": "presidência desta comissão",
    "comissao:gerir": "permissão de gerir comissões",
}


@register.filter
def base_de_autorizacao(permissao):
    """O nome humano da base que autorizou o ato (011, FR-016).

    A trilha guarda o codename porque é ele que identifica a base sem ambiguidade; quem lê a
    tela precisa da frase. Permissão desconhecida cai no próprio codename, que é melhor do que
    esconder de onde veio a autorização.
    """
    return BASES_DE_AUTORIZACAO.get(permissao, permissao)


@register.simple_tag(takes_context=True)
def pagina_seguinte(context, cursor):
    """O endereço da próxima página **carregando os filtros da atual**.

    Um link que leva só o cursor descarta o filtro no primeiro clique: a pessoa filtra por
    avaliador, folheia, e a segunda página traz a trilha inteira sob o rótulo do filtro que ela
    escolheu. Mostrar atos de terceiros sob um filtro é pior que não paginar.
    """
    pedido = context.get("request")
    parametros = pedido.GET.copy() if pedido is not None else QueryDict(mutable=True)
    parametros["cursor"] = cursor
    return f"?{parametros.urlencode()}"


@register.filter
def pontuacao(valor):
    """A nota como uma pessoa a escreve: `60`, `87,5`, `60,005`.

    O campo guarda quatro casas porque a norma pode exigi-las, e a tela mostrava `60.0000` — que é
    o valor certo apresentado como saída de máquina. Zeros à direita não informam nada e ainda
    fazem a coluna parecer mais precisa do que a nota é; o ponto decimal em português é vírgula.

    Nada é arredondado: o que sai é exatamente o que está gravado, sem os zeros que não dizem nada.
    """
    if valor in (None, ""):
        return "—"
    try:
        exato = Decimal(str(valor)).normalize()
    except (TypeError, ValueError, InvalidOperation):
        return valor
    # `normalize()` transforma 100.0000 em 1E+2; `quantize` desfaz isso sem reintroduzir zeros.
    if exato == exato.to_integral_value():
        exato = exato.quantize(Decimal(1))
    return f"{exato:f}".replace(".", ",")


@register.filter
def instante(valor):
    """O instante que vem do conteúdo publicado, lido no fuso institucional.

    O snapshot materializa cada instante como texto ISO em UTC, e é assim que ele chega ao
    template: `2026-09-06T18:43:10.761405+00:00`, na tabela de proveniência que sustenta a
    resposta a um recurso. O filtro `date` do Django não o alcança — ele espera um `datetime`, e
    diante de texto devolve vazio —, então a data ficava crua, em UTC e em notação de máquina, na
    mesma tela em que todas as outras já saem em `06/09/2026 15:43` (E2E17-003).

    Só apresentação: nada aqui decide fuso institucional por conta própria — `localtime` lê o que
    as configurações declaram, como o resto do sistema.
    """
    if valor in (None, ""):
        return ""
    momento = valor
    if not isinstance(momento, datetime):
        try:
            momento = datetime.fromisoformat(str(valor))
        except (TypeError, ValueError):
            return valor
    if timezone.is_aware(momento):
        momento = timezone.localtime(momento)
    return momento.strftime("%d/%m/%Y %H:%M")


@register.filter
def declarou(dados, prefixo):
    """Se alguma chave com este prefixo tem valor — "este bloco foi preenchido".

    Existe para o disclosure progressivo do marco classificatório: um bloco fechado sobre conteúdo
    já declarado é uma armadilha — quem reabre o Edital não veria o corte que alguém publicou —, e
    a alternativa em template seria um `{% if %}` de dez termos repetido em cada bloco, que se
    desatualiza na primeira coluna nova sem que nada avise.

    O prefixo, e não a lista de campos, **porque o achatamento já usa prefixo**: `_metodo_para_
    exibicao` devolve `drawAlgorithm`, `drawSource`, e assim por diante. Campo novo no método entra
    aqui sem que ninguém precise lembrar.
    """
    return any(
        valor not in (None, "", [], {})
        for chave, valor in (dados or {}).items()
        if chave.startswith(prefixo)
    )


@register.simple_tag
def nome_no_sorteio(campo):
    """O nome de um dado do sorteio, da tabela única (207, FR-11141)."""
    from processo_seletivo.editais.domain import nomes_do_sorteio

    return nomes_do_sorteio.nome(campo)


@register.simple_tag
def ajuda_no_sorteio(campo, parte="tudo"):
    """A ajuda de um campo do sorteio: inteira, só a `frase` à vista, ou só o `resto` (207)."""
    from processo_seletivo.interface import ajuda_do_sorteio

    if parte == "tudo":
        return ajuda_do_sorteio.completa(campo)
    return ajuda_do_sorteio.AJUDAS[campo][0 if parte == "frase" else 1]


@register.simple_tag
def leitura_do_sorteio(base, valores, do_marco=False):
    """O que o sorteio da tela vai declarar (207). `base` ausente é o cartão desenhado sozinho."""
    from processo_seletivo.interface import forms, leitura_do_sorteio

    return leitura_do_sorteio.ler(
        forms.sorteio_da_exibicao(valores or {}),
        base=base or leitura_do_sorteio.Base(None),
        marco=valores if do_marco else None,
    )


@register.simple_tag
def leitura_do_edital(base):
    """O sorteio do Edital, para o cartão dizer o que ele usa (207, FR-11132)."""
    from processo_seletivo.interface import leitura_do_sorteio

    base = base or leitura_do_sorteio.Base(None)
    return leitura_do_sorteio.ler(base.comum, base=base)


@register.simple_tag
def prefixo_do_sorteio(indice, sub):
    return f"marco-{indice}-{sub}-draw"


@register.simple_tag
def corte_no_documento(base, marco, perfil_id):
    """As frases do documento sobre o corte do marco da tela (207, FR-11127)."""
    from processo_seletivo.interface import forms, leitura_do_sorteio

    normativo = {
        "id": marco.get("id"),
        "orderProduction": marco.get("orderProduction") or "",
        "cutRule": forms.corte_da_exibicao(marco),
    }
    return leitura_do_sorteio.corte_no_documento(normativo, base=base, perfil_id=perfil_id)


@register.filter
def ordena_por_sorteio(marco):
    """Este marco, como a tela o tem agora, ordena por sorteio? (030, FR-414)

    A **regra** mora em `editais/domain/marcos`, e não aqui: ela é a mesma que a validação e os
    serializers aplicam, e duplicá-la no template seria a segunda resposta para a pergunta que a
    FR-413 existe para tornar única. O que este filtro faz é traduzir a forma do formulário — em
    que o método viaja achatado, `drawAlgorithm` e companhia — para os dois argumentos da regra.
    """
    from processo_seletivo.editais.domain import marcos

    return marcos.ordena_por_sorteio(
        (marco or {}).get("orderProduction") or "",
        metodo_declarado=declarou(marco, "draw"),
    )


@register.filter
def declara_sorteio(marco):
    """O marco, como a tela o tem agora, **declara** ordem por sorteio? (067, D-004)

    Não é `ordena_por_sorteio`, que também lê o método: o arredondamento sai da tela pela forma
    declarada, a mesma que a validação dispensa e o documento omite. Um cartão do acervo sem forma
    e com método continua perguntando o arredondamento — e a validação continua exigindo.
    """
    from processo_seletivo.editais.domain import marcos

    return marcos.declara_sorteio(marco or {})


@register.filter
def arredondamento_oculto(marco, campo):
    """O valor que o campo oculto do arredondamento leva sob sorteio: o do marco, ou o padrão.

    É o padrão de marco novo (`ARREDONDAMENTO_PADRAO`), e não um segundo padrão do template: a
    troca para pontuação devolve os campos com o mesmo valor com que um marco novo nasceria.
    """
    from processo_seletivo.editais.domain.marcos import ARREDONDAMENTO_PADRAO

    valor = (marco or {}).get(campo)
    return ARREDONDAMENTO_PADRAO[campo] if valor in (None, "") else valor


@register.filter
def pergunta_a_combinacao(marco):
    """A tela pergunta como as pontuações se combinam? Só com duas ou mais Etapas (FR-415), e nunca
    sob sorteio, em que não há pontuação a combinar (225, FR-12716)."""
    from processo_seletivo.editais.domain import marcos

    return not ordena_por_sorteio(marco) and marcos.pergunta_a_combinacao(
        (marco or {}).get("etapas")
    )


@register.filter
def combinacao_efetiva(marco):
    """`{"operation": …, "normalization": …}` — o que este marco aplica agora (030, FR-416).

    Existe para os campos ocultos que carregam a combinação quando a tela deixa de perguntá-la: o
    valor precisa ser o declarado, quando há, e o derivado quando não há. A regra está em
    `editais/domain/marcos`; aqui só se lê o marco do formulário.
    """
    from processo_seletivo.editais.domain import marcos

    marco = marco or {}
    return marcos.combinacao_efetiva(
        operacao=marco.get("operation") or "",
        normalizacao=marco.get("normalization") or "",
        # Sob sorteio a tela não pergunta, com quantas Etapas for (225): o vazio se deriva sempre,
        # porque o contrato do rascunho recusa operação em branco.
        etapas=None if ordena_por_sorteio(marco) else marco.get("etapas"),
    )


@register.filter
def pontuacao_e_a_da_etapa(marco):
    """A frase de FR-416 é verdadeira sobre este marco?"""
    from processo_seletivo.editais.domain import marcos

    efetiva = combinacao_efetiva(marco)
    return marcos.pontuacao_combinada_e_a_da_etapa(
        operacao=efetiva["operation"], normalizacao=efetiva["normalization"]
    )


@register.simple_tag
def escolhas_do_metodo(campo, declarado):
    """As opções de um campo fechado do método, e o valor que veio da origem (035, FR-511).

    **Existe como tag, e não como contexto de view, porque são três telas que desenham o método** —
    o passo da Classificação, o fragmento que acrescenta um marco e o fragmento que o recompõe — e
    um quarto ponto de renderização apareceria sem as listas, com os `select` vazios. Foi o que a
    `030` registrou ao acrescentar `etapas_classificatorias` aos fragmentos: *"sem as listas, a
    linha nova nasceria com os selects vazios"*. Aqui o esquecimento não é possível, porque a lista
    é pedida pelo próprio template que a usa.

    A origem do vocabulário é **uma só** — `forms.opcoes_do_metodo`, que a Retificação também lê.

    **O valor de fora do vocabulário entra na lista, selecionado** (`FR-511`). O caminho por onde
    ele chega é o rascunho criado a partir de Edital anterior: se o vocabulário encolheu desde a
    publicação de origem, um `select` que só oferecesse o de hoje faria o campo parecer **vazio**
    num Edital que o declarou — e a gravação seguinte publicaria a ausência como se alguém a
    tivesse escolhido.

    **E ele entra SEM `disabled`, que foi a primeira tentativa e estava errada.** Medido no
    navegador: um `<option selected disabled>` dá `select.value == "HERDADO"` e
    `new FormData(form).get(campo) == null` — o valor **não é submetido**. Desabilitar para impedir
    a escolha teria produzido exatamente a perda que a `FR-511` existe para impedir, e nenhum teste
    de Python a pegaria: eles afirmam sobre o HTML renderizado, e não sobre o que o navegador envia.
    É a mesma armadilha que `test_round_trip_do_rascunho.py` já registrou por escrito — *"campo
    `disabled` não é submetido pelo navegador: seria a perda que este contrato impede"*.

    **O que impede que ele seja escolha válida é outra coisa, e ela já existia**: o rótulo diz que
    o sistema não o executa, e `_validar_algoritmo_publicado` recusa ao gravar. O valor sobrevive à
    travessia, e quem o mantiver lê por que ele não serve.
    """
    from processo_seletivo.interface.forms import opcoes_do_metodo

    publicadas = opcoes_do_metodo().get(campo, ())
    declarado = str(declarado or "")
    escolhas = [
        {
            "valor": valor,
            "rotulo": rotulo,
            "selecionado": valor == declarado,
            "de_origem": False,
        }
        for valor, rotulo in publicadas
    ]
    if declarado and declarado not in {valor for valor, _ in publicadas}:
        escolhas.append(
            {
                "valor": declarado,
                "rotulo": f"{declarado} — veio do Edital de origem, e este sistema não o executa",
                "selecionado": True,
                "de_origem": True,
            }
        )
    return escolhas


@register.filter
def enumeradas_sem_peso(etapas_classificatorias, marco):
    """As Etapas que **este** marco enumera e que ainda não declaram peso (037, `FR-551`).

    **Filtro, e não campo pronto no contexto**, porque o cruzamento depende de dois lados que
    mudam em tempos diferentes: a lista de Etapas é do Edital e vem da view; a seleção é do marco
    e vem do formulário, reconstruída a cada mudança pelo fragmento recomposto. Montar o
    cruzamento na view obrigaria os **quatro** pontos que servem a lista a repeti-lo, e o que a
    `034` mediu é que três se lembram e um esquece.

    A pergunta "tem peso?" não é respondida aqui: ela chega pronta, como `tem_peso`, de quem lê a
    Etapa. Este filtro só cruza — e por isso não há segunda verdade sobre o peso.

    **Lista vazia não escreve nada**, e é isso que faz a frase do cartão ser aviso derivado do
    estado e não ajuda instrucional (`FR-554a`): declarado o peso, a cobrança some sozinha.
    """
    enumeradas = {str(identidade) for identidade in (marco or {}).get("etapas") or []}
    return [
        etapa
        for etapa in (etapas_classificatorias or [])
        if str(etapa.get("id")) in enumeradas and not etapa.get("tem_peso")
    ]


# As advertências que se repetem uma por Evento, e o que dizer delas juntas. Só advertência entra
# aqui: um impedimento dobrado sob um resumo seria um impedimento que a pessoa pode não abrir.
RESUMO_DAS_REPETIDAS = {
    "schedule_event_in_past": "{n} Eventos com data que já passou",
    "schedule_event_year_mismatch": "{n} Eventos que começam em ano diferente do ano do Edital",
    # A Etapa sem Evento (045, `FR-739`): o seed e muitos Editais reais têm mais de uma, e dez
    # linhas iguais empurrariam os impedimentos para fora da Revisão, como os avisos de data.
    "stage_without_schedule_event": "{n} Etapas sem vínculo com o Cronograma",
    # A Etapa classificatória que nenhum marco usa (199, FR-10148): o Edital que sorteia e ainda
    # declara as Etapas como classificatórias tem uma por Etapa.
    "classificatory_stage_outside_milestones": (
        "{n} Etapas classificatórias que nenhum marco enumera"
    ),
    # A Etapa de que nenhum ato depende (225, FR-12715): o Edital que cadastra recurso e convocação
    # como Etapas tem uma por item do cronograma.
    "stage_without_dependent_act": "{n} Etapas de que nenhum ato do GPS depende",
    # As duas seções universais vazias (054, FR-986) — no Edital intocado, as duas juntas.
    "section_universal_empty": "{n} seções que todo Edital do Cefor tem estão vazias",
    "attachment_cited_without_label": "{n} remissões a anexo sem rótulo correspondente",
    # As remissões internas (065, D-016), como as remissões a anexo. "Avisos", e não "remissões a
    # conferir": a FR-1209 proíbe dizer que alguma foi conferida, e as duas palavras ficariam perto
    # demais. O conflito de numeração não entra: é impeditivo, e impedimento não se dobra.
    "cross_reference_ambiguous": "{n} avisos de remissão",
    "cross_reference_without_target": "{n} avisos de remissão",
    "cross_reference_suspected": "{n} avisos de remissão",
}


@register.filter
def agrupar_repetidas(itens):
    """As pendências com as advertências repetidas dobradas numa linha só (§12, itens 6 e 13).

    O estudo de esforço mediu onze avisos idênticos de data passada — e treze de ano divergente logo
    depois do reuso — empurrando os impedimentos para fora da tela da Revisão. **O achado continua
    sendo um por Evento** (FR-343a): nenhum some, e cada um mantém a frase e o caminho que tem. O
    que muda é que eles se leem como um, e se abrem quando a pessoa quer saber quais.

    Um só não se dobra: resumo de um item é a mesma frase, mais longa. O grupo fica onde estava o
    primeiro, para que a ordem da lista continue sendo a do domínio.
    """
    itens = list(itens or [])
    contagem = {}
    for item in itens:
        if item.get("codigo") in RESUMO_DAS_REPETIDAS and item.get("severidade") == "aviso":
            contagem[item["codigo"]] = contagem.get(item["codigo"], 0) + 1
    entradas, grupos = [], {}
    for item in itens:
        codigo = item.get("codigo")
        if item.get("severidade") != "aviso" or contagem.get(codigo, 0) < 2:
            entradas.append({"item": item})
            continue
        if codigo not in grupos:
            grupos[codigo] = {
                "resumo": RESUMO_DAS_REPETIDAS[codigo].format(n=contagem[codigo]),
                "severidade": item["severidade"],
                "itens": [],
            }
            entradas.append(grupos[codigo])
        grupos[codigo]["itens"].append(item)
    return entradas


@register.filter
def conducao_da_lista(itens):
    """A condução comum a estas pendências, para ser dita **uma vez** (037, `FR-542`).

    **O dado é por item, e a fala é da lista.** Quem monta as pendências responde, item a item, se
    quem lê consegue resolver aquela — e a resposta é a mesma para todas, porque o predicado é do
    par Edital×ator. Impressa dentro do laço, a mesma frase saía três vezes seguidas na Revisão,
    que é ruído exatamente na tela que a auditoria já acusa de densa.

    **Colher em vez de recalcular** é o que mantém a derivação única: a condição de quando falar
    continua sendo a de quem montou a lista — só as pendências que têm onde se resolver a carregam
    —, e este filtro não a reescreve.
    """
    for item in itens or []:
        if item.get("conducao"):
            return item["conducao"]
    return ""


@register.filter
def instante_de_evento(valor, eventos):
    """O instante é o de um dos Eventos oferecidos? (051, FR-929)

    Quando é, o campo de texto fica vazio e a escolha fica marcada: mostrar o mesmo instante nos
    dois lugares faria o digitado — que vale sobre o escolhido — prender o valor antigo quando
    alguém trocasse o Evento.
    """
    return bool(valor) and any(evento["instante"] == valor for evento in eventos or [])


@register.simple_tag
def arredondamentos_da_reserva():
    """As escolhas do arredondamento da regra normativa, da lista fechada do domínio (051)."""
    from processo_seletivo.editais.domain.quadro import ARREDONDAMENTOS

    return list(ARREDONDAMENTOS.items())


@register.filter
def em_trechos(linhas):
    """As linhas de um item da Revisão, em trechos: os rotulados juntos, os corridos juntos.

    O rotulado vira `dl` — o rótulo numa coluna, o valor ao lado (056, FR-1033) —, e o corrido
    continua `span`. A ordem é a das linhas: um trecho só junta vizinhos, e nenhuma linha muda de
    lugar (FR-1034). Linha vazia não desenha, como antes.

    "Rotulada" é a linha que nasceu por `origens.Rotulada`, e não a que tem dois-pontos: o texto de
    quem elabora também pode ter, e não é rótulo.
    """
    trechos = []
    for linha in linhas or []:
        if not linha:
            continue
        pares = hasattr(linha, "rotulo")
        if trechos and trechos[-1]["pares"] is pares:
            trechos[-1]["linhas"].append(linha)
        else:
            trechos.append({"pares": pares, "linhas": [linha]})
    return trechos


@register.filter
def campos_na_ordem_do_compor(grupo):
    """Os campos de uma linha do Retificar na ordem em que se desenham (056, FR-1038)."""
    from processo_seletivo.interface.retificacao import na_ordem_do_compor

    return na_ordem_do_compor(grupo)


# O mapa de identificador interno → nome, guardado na própria requisição (107, `D-019`).
_NOMES_DA_REQUISICAO = "_nomes_das_pessoas"


@register.filter
def e_pessoa_institucional(valor):
    """Se o texto é o identificador interno de uma pessoa institucional (107)."""
    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    return str(valor or "").startswith(PREFIXO_DO_IDENTIFICADOR)


@register.simple_tag(takes_context=True)
def rotulo_ou_nome(context, rotulo, subject):
    """O rótulo de exibição do membro; sem ele, o nome da pessoa, e não `pessoa-<uuid>` (107).

    É o `display_label|default:identity_subject` das telas da comissão, com o fallback passando
    pela mesma tradução de `nome_de_pessoa` (revisão do #346).
    """
    return rotulo or nome_de_pessoa(context, subject)


@register.simple_tag(takes_context=True)
def nome_de_pessoa(context, valor):
    """Quem praticou o ato, pelo nome, e não por `pessoa-<uuid>` (107, `FR-3150`, `FR-3151`).

    **Sem consulta para a demonstração**: o `subject` escolhido no seletor não tem o prefixo
    institucional, e volta como veio — as telas da demonstração e os testes que leem o identificador
    nelas não mudam. Para o primeiro identificador institucional da página, uma consulta só traz o
    nome de todas as pessoas institucionais, e o mapa fica na requisição: são os servidores da
    unidade, centenas, e é o que mantém a página em uma consulta por mais autores que ela mostre.
    """
    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    texto = "" if valor is None else str(valor)
    if not texto.startswith(PREFIXO_DO_IDENTIFICADOR):
        return texto
    request = context.get("request")
    nomes = getattr(request, _NOMES_DA_REQUISICAO, None) if request is not None else None
    if nomes is None:
        from django.contrib.auth import get_user_model

        from processo_seletivo.seguranca.application.acessos import nome_legivel

        nomes = {
            pessoa.username: nome_legivel(pessoa)
            for pessoa in get_user_model()
            .objects.filter(username__startswith=PREFIXO_DO_IDENTIFICADOR)
            .only("username", "first_name", "email")
        }
        if request is not None:
            setattr(request, _NOMES_DA_REQUISICAO, nomes)
    return nomes.get(texto, texto)


@register.simple_tag
def opcoes_do_alcance(modalidades, etapa):
    """As linhas do grupo "A quem a Etapa se aplica", com o que cada uma diz (163, UX-731).

    O código marcado que nenhum Perfil tem mais continua na lista, marcado e dito como tal: some-lo
    da tela faria a próxima gravação apagá-lo sem que ninguém tivesse escolhido isso (FR-6963).
    """
    modalidades = modalidades or {"codigos": [], "perfis": []}
    todos_os_perfis = [perfil for perfil in modalidades.get("perfis") or [] if perfil]
    marcados = set((etapa or {}).get("modalityCodes") or [])
    opcoes = []
    for item in modalidades.get("codigos") or []:
        perfis = item["perfis"]
        onde = (
            "todos os Perfis"
            if todos_os_perfis and len(perfis) == len(todos_os_perfis)
            else alcance_da_etapa.enumerar(perfis)
        )
        opcoes.append(
            {
                "codigo": item["codigo"],
                "denominacao": item["denominacao"],
                "onde": onde,
                "marcada": item["codigo"] in marcados,
                "inexistente": False,
            }
        )
    conhecidos = {opcao["codigo"] for opcao in opcoes}
    amplas = set(modalidades.get("amplas") or [])
    for codigo in sorted(marcados - conhecidos):
        # A ampla de algum Perfil não está entre as opções, mas existe: dizer que "nenhum Perfil a
        # tem mais" contradiria a recusa que a publicação vai dar (FR-6968).
        opcoes.append(
            {
                "codigo": codigo,
                "denominacao": codigo,
                "onde": "",
                "marcada": True,
                "inexistente": codigo not in amplas,
                "ampla": codigo in amplas,
            }
        )
    alcancados = {
        perfil
        for item in modalidades.get("codigos") or []
        if item["codigo"] in marcados
        for perfil in item["perfis"]
    }
    sem_alcancado = [perfil for perfil in todos_os_perfis if perfil not in alcancados]
    return {
        "restrita": (etapa or {}).get("modalityCodes") is not None,
        "opcoes": opcoes,
        "sem_alcancado": alcance_da_etapa.enumerar(sem_alcancado)
        if marcados and alcancados
        else "",
    }


@register.simple_tag
def previa_do_barema(etapa, documentos):
    """A prévia da seção Barema como o servidor a desenha (146, UX-421).

    A mesma leitura da tabela do PDF (`pdf.linhas_do_barema`), sobre o barema como o cartão o tem —
    gravado ou digitado —, para que a primeira prévia diga o que o documento dirá. O `barema.js` a
    refaz a cada tecla; sem o script, ela continua certa até a próxima gravação.
    """
    from processo_seletivo.publicacoes.infrastructure import pdf

    lido = pdf.linhas_do_barema(
        etapa or {},
        {"documentRequirements": [{"id": d["id"], "name": d["name"]} for d in documentos or []]},
    )
    if lido is None:
        return {"linhas": [], "total": "0"}
    linhas, total = lido
    return {"linhas": linhas, "total": total}


@register.simple_tag
def chave_do_video():
    """A chave da verificação por vídeo (166, FR-7100): a composição desabilita o campo sem ela."""
    from django.conf import settings

    return bool(getattr(settings, "VERIFICACAO_POR_VIDEO", False))


@register.filter
def papeis_da_linha(campos):
    """A linha "Publicações próprias da etapa" da Retificação, na forma do cartão (185, D-013).

    A Retificação monta as linhas a acrescentar como lista plana de campos — Etapa, e três por
    papel —, e o parcial do papel é o da composição, que lê um papel por vez. Este filtro só
    reagrupa: as opções, o valor e a conferência continuam sendo os da Retificação.
    """
    from processo_seletivo.interface.forms import ROTULO_NA_TELA

    por_chave = {campo["chave"]: campo for campo in campos or []}
    papeis = []
    for papel, rotulo in ROTULO_NA_TELA.items():
        evento = por_chave.get(f"{papel}/eventId") or {}
        papeis.append(
            {
                "papel": papel,
                "rotuloNaTela": rotulo,
                "evento": evento.get("valor") or "",
                "inicio": (por_chave.get(f"{papel}/startAt") or {}).get("valor") or "",
                "fim": (por_chave.get(f"{papel}/endAt") or {}).get("valor") or "",
                "opcoes": [
                    {"id": valor, "rotulo": rotulo_da_opcao, "descricao": ""}
                    for valor, rotulo_da_opcao in evento.get("opcoes") or ()
                    if valor != "novo"
                ],
                "avisos": [],
            }
        )
    return {"etapa": por_chave.get("stageId") or {}, "papeis": papeis}


#: As marcas de estado do cartão de modelo (199, FR-10110, UX-1800): a classe e o texto, para que a
#: cor nunca seja o único sinal.
ESTADOS_DO_MODELO = {
    "sugerido": ("sugerido-pelo-modelo", "sugestão"),
    "completar": ("a-completar-do-modelo", "a completar"),
    "confirmar": ("a-confirmar-do-modelo", "a confirmar"),
}


def _estado_do_campo(estado, campo):
    if not estado:
        return None
    if campo in (estado.get("pendentes") or []):
        return "confirmar"
    if campo in (estado.get("a_completar") or []):
        return "completar"
    if campo in (estado.get("sugeridos") or []):
        return "sugerido"
    return None


@register.filter
def classe_do_modelo(estado, campo):
    """A classe de estado do campo no cartão de modelo; vazio fora dele."""
    chave = _estado_do_campo(estado, campo)
    return f" {ESTADOS_DO_MODELO[chave][0]}" if chave else ""


@register.filter
def marca_do_modelo(estado, campo):
    """O texto da marca de estado ("sugestão", "a completar", "a confirmar"); vazio fora dele."""
    chave = _estado_do_campo(estado, campo)
    return ESTADOS_DO_MODELO[chave][1] if chave else ""


@register.filter
def sem_resposta(estado, campo):
    """A decisão crítica que o cartão de modelo desenha sem opção marcada (199, R-005)."""
    return bool(estado) and campo in (estado.get("sem_resposta") or [])


@register.filter
def contexto_confirmado(estado, campo):
    """O oculto de contexto da decisão: o contexto confirmado, ou vazio (199, R-005)."""
    return ((estado or {}).get("contextos") or {}).get(campo, "")


@register.filter
def contar_impedimentos(pendencias):
    """Quantas pendências impedem a submissão: o resumo no alto da Revisão (199)."""
    return sum(1 for item in pendencias or [] if item.get("severidade") == "erro")


@register.inclusion_tag("interface/_passo_a_passo.html", takes_context=True)
def passo_a_passo(context, rota="", **parametros):
    """O link aos tutoriais do Guia que citam esta tela (203, FR-10730), dentro do bloco de ajuda.

    A tela é a rota da requisição **com os parâmetros dela**: as seis etapas da composição são uma
    rota só, e a `etapa` as separa. O parcial que um fragmento do htmx também desenha diz a rota da
    página (`rota=` e os parâmetros), porque a requisição do fragmento é outra (achado 2 do code
    review do #671). Sem tutorial que a cite, nada se desenha; com o catálogo da release vazio,
    nenhuma tela muda.
    """
    from processo_seletivo.guia import catalogo
    from processo_seletivo.interface.guia_do_gps import endereco

    if not rota:
        resolvido = getattr(context.get("request"), "resolver_match", None)
        rota = getattr(resolvido, "view_name", "")
        parametros = getattr(resolvido, "kwargs", {})
    return {
        "tutoriais": [
            {"titulo": t.titulo, "endereco": endereco(t.id)}
            for t in catalogo.da_tela(rota, parametros)
        ]
        if rota
        else []
    }


@register.filter
def menos(valor, outro):
    """A diferença entre dois números, para a frase que conta só uma parte."""
    return (valor or 0) - (outro or 0)


@register.filter
def com_codigo(texto):
    """O trecho entre crases vira código; o resto é escapado como qualquer texto (224, UX-3904).

    Os textos de "o que fazer" do catálogo do diagnóstico citam comando de servidor entre crases
    (`timedatectl`). Na tela ele precisa se distinguir da prosa, e o template não pode confiar no
    texto: cada pedaço é escapado aqui, e só a marca de código é nossa. Crase sem par devolve o
    texto como veio, escapado pelo template.
    """
    pedacos = str(texto or "").split("`")
    if len(pedacos) % 2 == 0:
        return texto
    return mark_safe(  # noqa: S308 — todo pedaço passa por `conditional_escape` ou `format_html`
        "".join(
            format_html("<code>{}</code>", pedaco) if indice % 2 else conditional_escape(pedaco)
            for indice, pedaco in enumerate(pedacos)
        )
    )
