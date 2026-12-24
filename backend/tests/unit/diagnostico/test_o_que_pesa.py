"""O que pesa no veredito sai da consolidação, e não de uma conta da tela (223, FR-12507, FR-12512).

A página nomeia as verificações que determinam o veredito e cada capacidade. A lista é devolvida
pela função da `222` (`Conclusao.pesam`), e a `223` acrescentou uma leitura a ela: as críticas sem
evidência que um veredito "comprometido" deixa de nomear (`encobertas`). Função pura, por tabela.
"""

from processo_seletivo.diagnostico.domain import consolidacao, nomes

C, IMP = nomes.CRITICA, nomes.IMPORTANTE
OK, FALHA, ATENCAO = nomes.OPERACIONAL, nomes.FALHA, nomes.ATENCAO
NV, NC, NSA = nomes.NAO_VERIFICADO, nomes.NAO_CONFIGURADO, nomes.NAO_SE_APLICA


def _trinta_operacionais():
    return [(f"ok-{n}", C if n % 2 else IMP, OK) for n in range(30)]


def test_uma_critica_em_falha_entre_trinta_operacionais_e_a_unica_que_pesa():
    """A quantidade do que está bom não entra: o que se nomeia é a falha."""
    itens = [*_trinta_operacionais(), ("despacho", C, FALHA)]
    conclusao = consolidacao.concluir(itens)

    assert conclusao.veredito == nomes.COMPROMETIDO
    assert conclusao.pesam == ("despacho",)
    assert consolidacao.encobertas(itens) == ()


def test_no_comprometido_as_criticas_sem_evidencia_vem_depois_das_falhas():
    """FR-12512: quem corrige a falha precisa saber o que vem depois dela."""
    itens = [
        ("restauracao", C, NV),
        ("despacho", C, FALHA),
        ("diretorio", C, NC),
        ("fila", IMP, ATENCAO),
        ("banco", C, OK),
    ]

    assert consolidacao.concluir(itens).pesam == ("despacho",)
    assert consolidacao.encobertas(itens) == ("restauracao", "diretorio")


def test_fora_do_comprometido_nada_fica_encoberto():
    """Em "não comprovado" as críticas sem evidência já são o que pesa: não se repetem."""
    sem_evidencia = [("restauracao", C, NV), ("fila", IMP, ATENCAO), ("banco", C, OK)]
    assert consolidacao.concluir(sem_evidencia).pesam == ("restauracao",)
    assert consolidacao.encobertas(sem_evidencia) == ()

    ressalvas = [("fila", IMP, ATENCAO), ("sorteio", IMP, NV), ("banco", C, OK)]
    assert consolidacao.concluir(ressalvas).veredito == nomes.PRONTO_COM_RESSALVAS
    assert consolidacao.concluir(ressalvas).pesam == ("fila", "sorteio")
    assert consolidacao.encobertas(ressalvas) == ()


def test_pronto_nao_nomeia_nada():
    itens = [*_trinta_operacionais(), ("eventos", IMP, NSA)]
    assert consolidacao.concluir(itens) == consolidacao.Conclusao(nomes.PRONTO, ())
    assert consolidacao.encobertas(itens) == ()


def test_o_que_nao_se_aplica_nao_fica_encoberto():
    """A verificação opcional com o recurso desligado não pesa nem como falta de evidência."""
    itens = [("despacho", C, FALHA), ("eventos", C, NSA)]
    assert consolidacao.encobertas(itens) == ()


def test_cada_capacidade_traz_as_verificacoes_que_a_determinam():
    """FR-12517: é desta lista que o cartão tira a ligação para a linha de cada verificação."""
    itens = [("banco", C, OK), ("correio", C, FALHA), ("fila", IMP, ATENCAO), ("volumes", C, OK)]
    dependencias = (
        ("inscricao", ("banco", "correio", "fila")),
        ("documentos", ("banco", "volumes")),
        ("avisos", ("banco", "fila")),
    )

    capacidades = {c["codigo"]: c for c in consolidacao.capacidades(itens, dependencias)}

    assert capacidades["inscricao"]["situacao"] == nomes.CAPACIDADE_COMPROMETIDA
    assert capacidades["inscricao"]["pesam"] == ["correio"]
    assert capacidades["documentos"] == {
        "codigo": "documentos",
        "situacao": nomes.CAPACIDADE_OPERACIONAL,
        "pesam": [],
    }
    assert capacidades["avisos"]["pesam"] == ["fila"]
