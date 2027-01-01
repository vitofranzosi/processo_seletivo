"""A data de nascimento serve para conferir, e nunca para entrar (180, FR-8310, SC-2904).

**Por varredura, e não só caso a caso.** Um caso prova que a retomada de hoje não lê a data; não
prova nada sobre o caminho de acesso que alguém escrever amanhã — e "confirme sua data de nascimento
para recuperar o acesso" é exatamente a ideia que parece boa a quem a tem. O que se prende aqui é
**quem lê a coluna**: a lista é literal, e quem acrescentar um leitor tem de vir aqui dizer por quê.

A lista literal está certa para este risco, que é o leitor que **aparece**: um arquivo novo que cite
o campo reprova, e um da lista que deixe de citá-lo também, para que ela não envelheça.

É o mesmo que prende a FR-8311 para as publicações: nenhum módulo de publicação, de resultado ou de
divulgação está na lista, e o que entrar reprova aqui antes de publicar a data de alguém.
"""

import ast
from pathlib import Path

import pytest

from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.models import Inscricao

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"
CAMPO = "data_nascimento"

#: Quem cita o campo, e para quê. Migrations ficam fora: são história, e não leitura.
LEITORES = {
    # O dado e a regra do núcleo: pedir, validar, congelar.
    "identidade/models.py": "a coluna do cadastro",
    "identidade/application/credenciais.py": "o núcleo: falta, recusa, grava e congela",
    "portal/static/portal/nome-social.js": "mostra o responsável a quem é menor, na própria tela",
    # A tela em que a própria pessoa informa e relê o que informou.
    "portal/identidade.py": "o contrato que a sessão do titular carrega",
    "portal/views.py": "a tela Seus dados, e a inscrição que usa a data do cadastro (281)",
    "portal/templates/portal/meus_dados.html": "o campo de Seus dados",
    "portal/templates/portal/revisao.html": "a linha da revisão, para o titular, antes do envio",
    # O ato do envio, que congela na inscrição o que o cadastro tinha.
    "inscricoes/models.py": "a coluna da inscrição",
    "inscricoes/application/submissao.py": "a recusa do envio sem data e a gravação no ato",
    # O Apoio diz que a data **falta** no rascunho, e nunca qual é (247).
    "apoio/application/cartao.py": "o que falta para enviar, sem mostrar a data",
    # A única leitura da gestão: por ato, com motivo e trilha (D-002).
    "inscricoes/application/consulta.py": "a conferência de identidade",
    "interface/templates/interface/conferencia_de_identidade.html": "a página da conferência",
    "interface/templates/interface/coincidencias/detalhe.html": (
        "a comissão confere CPF e nascimento manualmente na Receita, sem usar o dado para acesso"
    ),
    # O nome do campo que a pessoa mudou no cadastro, e nunca a data (235, 236).
    "apoio/domain/frases.py": 'a frase "mudou: data de nascimento" na linha do tempo do apoio',
    # Só a idade no dia, e nunca quem é a pessoa: menor de 18 não renuncia pelo portal (208, D-019).
    "convocacao/application/renuncia.py": "a recusa da renúncia à vaga por menor de idade",
    # A mesma idade, para saber se o requerimento assinado pelo responsável é devido (242).
    "convocacao/application/documentos.py": "quem tem menos de 18 anos, antes do Requerimento",
    # O requerimento de matrícula nasce com ela (D-003).
    "requerimentos/application/preencher.py": "o preenchimento inicial do requerimento",
    # Dados de demonstração e de treinamento: gravam, e não leem para decidir nada.
    "processos/management/commands/seed_demo.py": "as identidades da demonstração",
    "treinamento/construcao.py": "as identidades dos cenários de treinamento",
}

#: Onde, dentro dos módulos que também abrigam caminhos de acesso, o campo pode aparecer. O resto
#: de cada módulo — entrar, provar o e-mail, reconciliar, retomar, acrescentar ou remover credencial
#: — fica obrigado a não citá-lo.
FUNCOES_QUE_PODEM_CITAR = {
    "identidade/application/credenciais.py": {
        "falta_o_nucleo",
        "data_editavel",
        "recusas",
        "gravar_nucleo",
    },
    # As duas últimas mostram a data à própria titular, na inscrição e na revisão, quando o Edital
    # declara que usa a do cadastro (281). Nenhuma decide quem entra.
    "portal/views.py": {"meus_dados", "_nascimento_do_cadastro", "_fatos_para_conferir"},
    "inscricoes/application/consulta.py": {"identidade_para_conferencia"},
}

#: Os métodos do ORM que **procuram** por um valor, pelo nome do argumento — e o `Q`, que é como a
#: mesma busca se escreve para ser composta. `update`, `values_list` e `get_or_create` com
#: `defaults` gravam ou leem a coluna, e não decidem de quem é um cadastro.
BUSCAS_POR_NOME = {"filter", "exclude", "get", "Q"}
#: E os que recebem o nome da coluna como texto. `get` fica fora desta:
#: `dados.get("data_nascimento")` é leitura de dicionário, e é assim que a tela "Seus dados" lê o
#: que a pessoa digitou.
BUSCAS_POR_TEXTO = {"order_by", "latest", "earliest", "distinct"}


def _arquivos():
    for caminho in sorted(RAIZ.rglob("*")):
        if caminho.suffix not in {".py", ".html", ".txt", ".js"}:
            continue
        if "migrations" in caminho.parts or "__pycache__" in caminho.parts:
            continue
        yield caminho


def _quem_cita():
    return {
        str(caminho.relative_to(RAIZ))
        for caminho in _arquivos()
        if CAMPO in caminho.read_text(encoding="utf-8")
    }


def test_so_os_leitores_declarados_citam_a_data():
    """Nenhum caminho de acesso, nenhuma publicação e nenhum relatório está na lista."""
    citam = _quem_cita()

    novos = sorted(citam - set(LEITORES))
    assert novos == [], (
        "estes arquivos passaram a citar a data de nascimento:\n  "
        + "\n  ".join(novos)
        + "\n\nA data é declarada, serve para a equipe conferir o CPF na Receita, e não pode "
        "provar identidade nem aparecer em área pública (FR-8310, FR-8311 da 180). Se a leitura "
        "nova respeita isso, declare-a em LEITORES com a razão."
    )
    sumidos = sorted(set(LEITORES) - citam)
    assert sumidos == [], f"a lista envelheceu — estes não citam mais o campo: {sumidos}"


def test_a_varredura_enxerga_os_modulos_de_acesso():
    """Sem isto, um caminho errado faria a lista passar sobre uma pasta vazia."""
    assert (RAIZ / "identidade/application/desafio.py").exists()
    assert (RAIZ / "identidade/application/associacao.py").exists()
    assert len(list(_arquivos())) > 300


def _funcoes_que_citam(caminho):
    fonte = caminho.read_text(encoding="utf-8")
    arvore = ast.parse(fonte)
    # Só as de primeiro nível: a função interna é corpo da que a contém.
    return {
        no.name
        for no in arvore.body
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and CAMPO in (ast.get_source_segment(fonte, no) or "")
    }


def test_nos_modulos_de_acesso_so_o_nucleo_e_a_conferencia_citam_a_data():
    """FR-8310: entrar, reconciliar, retomar e trocar de e-mail não conhecem a data.

    `credenciais.py` e `portal/views.py` abrigam as duas coisas — o núcleo, que pede a data, e os
    caminhos de acesso, que não podem lê-la. A fronteira é por função.
    """
    for relativo, permitidas in FUNCOES_QUE_PODEM_CITAR.items():
        citam = _funcoes_que_citam(RAIZ / relativo)
        assert citam == permitidas, (
            f"{relativo}: a data de nascimento aparece em {sorted(citam - permitidas)} e deixou de "
            f"aparecer em {sorted(permitidas - citam)}"
        )


def test_os_demais_modulos_da_identidade_nao_citam_a_data():
    """O desafio, a associação de credencial, o endereço e a mensagem: nenhum a conhece."""
    for caminho in sorted((RAIZ / "identidade").rglob("*.py")):
        relativo = str(caminho.relative_to(RAIZ))
        if "migrations" in caminho.parts or relativo in LEITORES:
            continue
        assert CAMPO not in caminho.read_text(encoding="utf-8"), relativo


def _alvo(chamada):
    funcao = chamada.func
    return funcao.id if isinstance(funcao, ast.Name) else getattr(funcao, "attr", "")


def _busca_pela_data(chamada):
    """A chamada procura pela data? Pelo nome do argumento, inclusive através de relação
    (`identidade__data_nascimento`, `data_nascimento__year`), ou pelo nome em texto."""
    alvo = _alvo(chamada)
    if alvo in BUSCAS_POR_NOME and any(
        chave.arg and CAMPO in chave.arg.split("__") for chave in chamada.keywords
    ):
        return True
    return alvo in BUSCAS_POR_TEXTO and any(
        isinstance(valor, ast.Constant) and isinstance(valor.value, str) and CAMPO in valor.value
        for valor in chamada.args
    )


def _buscas_pela_data(caminho):
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    return [
        f"{caminho.relative_to(RAIZ)}:{no.lineno} {_alvo(no)}(…)"
        for no in ast.walk(arvore)
        if isinstance(no, ast.Call) and _busca_pela_data(no)
    ]


def test_ninguem_procura_cadastro_ou_inscricao_pela_data():
    """A data não é chave de nada: não se filtra, não se ordena e não se localiza ninguém por ela.

    É a forma que "decidir a quem pertence um cadastro" teria no código: uma consulta que recebe
    CPF e data e devolve uma identidade.
    """
    achadas = [
        busca
        for caminho in _arquivos()
        if caminho.suffix == ".py"
        for busca in _buscas_pela_data(caminho)
    ]

    assert achadas == [], "consulta que procura pela data de nascimento:\n  " + "\n  ".join(achadas)


def test_a_coluna_nao_e_chave_nem_indice():
    """Sem unicidade e sem índice: nada no banco convida a procurar por ela (data-model da 180)."""
    for modelo in (CandidateIdentity, Inscricao):
        campo = modelo._meta.get_field(CAMPO)
        assert not campo.unique and not campo.db_index and campo.null
        em_indices = [indice.name for indice in modelo._meta.indexes if CAMPO in indice.fields]
        em_restricoes = [
            restricao.name
            for restricao in modelo._meta.constraints
            if CAMPO in (getattr(restricao, "fields", None) or ())
            or CAMPO in str(getattr(restricao, "condition", "") or "")
        ]
        assert em_indices == [] and em_restricoes == [], modelo.__name__


@pytest.mark.parametrize(
    "codigo",
    [
        "Inscricao.objects.filter(cpf_normalizado=c, data_nascimento=d)",
        "Inscricao.objects.filter(identidade__data_nascimento=d)",
        "CandidateIdentity.objects.get(data_nascimento__year=1990)",
        "CandidateIdentity.objects.filter(Q(data_nascimento=d) | Q(nome=n))",
        "Inscricao.objects.order_by('data_nascimento')",
    ],
)
def test_a_varredura_reconhece_as_formas_de_procurar_pela_data(codigo):
    """Quem verifica que o detector ainda enxerga — inclusive a busca através de relação e o `Q`,
    que a primeira versão deixava passar."""
    chamadas = [no for no in ast.walk(ast.parse(codigo)) if isinstance(no, ast.Call)]

    assert any(_busca_pela_data(no) for no in chamadas)


@pytest.mark.parametrize(
    "codigo",
    [
        "dados.get('data_nascimento', '')",
        "CandidateIdentity.objects.filter(pk=p).update(data_nascimento=d)",
        "Inscricao.objects.values_list('data_nascimento', flat=True)",
    ],
)
def test_a_varredura_nao_confunde_gravar_ou_ler_com_procurar(codigo):
    chamadas = [no for no in ast.walk(ast.parse(codigo)) if isinstance(no, ast.Call)]

    assert not any(_busca_pela_data(no) for no in chamadas)
