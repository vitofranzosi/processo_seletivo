"""A desistência no curso inteiro, na conta pura (208, D-003, SC-5008).

**A pergunta que este arquivo responde é uma só: alguém além de quem desistiu se moveu?** Entrar é
a promoção silenciosa que a `019` eliminou; sair é tirar a vaga de um terceiro. A primeira redação
da regra fazia as duas coisas, e só um ensaio sorteado mostrou.

Sem banco: as listas, as vagas, as habilitações, os empates e os efeitos são sorteados com semente
fixa, e a conta é a de `ocupacao/domain/apuracao.py`, a mesma que a apuração usa.
"""

import random

from processo_seletivo.ocupacao.domain import apuracao, nomes

INCLUI, EXCLUI = nomes.EFEITO_INCLUSAO, nomes.EFEITO_EXCLUSAO
SO_A_LISTA, O_CURSO = nomes.ALCANCE_RECORTE, nomes.ALCANCE_PERFIL
AMPLA = "ampla"


class Certame:
    """Uma ampla e as reservas dela, com os efeitos na ordem em que foram registrados."""

    def __init__(self, *, ordens, vagas, habilitadas=None, empates=None):
        self.ordens, self.vagas = ordens, vagas
        self.habilitadas = habilitadas
        self.empates = empates or {}
        # `(lista em que nasceu, espécie, pessoa, alcance)`, como a tabela guarda.
        self.efeitos = []

    def registrar(self, lista, especie, pessoa, alcance=SO_A_LISTA):
        self.efeitos.append((lista, especie, pessoa, alcance))

    def desistir(self, pessoa, *listas):
        for lista in listas:
            self.registrar(lista, EXCLUI, pessoa, O_CURSO)

    def _lidos(self, lista):
        """O que `efeitos_do_recorte` devolve: os da lista e os que alcançam o curso."""
        return [(e, p) for onde, e, p, a in self.efeitos if onde == lista or a == O_CURSO]

    def _pela_ampla(self):
        """O que `ocupantes_da_ampla` lê: os da ampla, sem os que alcançam o curso (D-003)."""
        return apuracao.ocupantes_pela_ampla(
            progrediram_em_ordem=self.ordens[AMPLA],
            publicadas=self.vagas[AMPLA],
            efeitos_lidos=[
                (e, p) for onde, e, p, a in self.efeitos if onde == AMPLA and a == SO_A_LISTA
            ],
            habilitadas=self.habilitadas,
            empates_residuais=self.empates.get(AMPLA),
        )

    def ocupando(self, lista):
        titulares = apuracao.titulares_iniciais(
            progrediram_em_ordem=self.ordens[lista],
            efetivas=self.vagas[lista],
            ocupantes_da_ampla=() if lista == AMPLA else self._pela_ampla(),
            empates_residuais=self.empates.get(lista),
            habilitadas=self.habilitadas,
        )
        return apuracao.ocupantes(
            titulares=titulares,
            habilitadas=self.habilitadas,
            efeitos_lidos=self._lidos(lista),
        )

    def retrato(self):
        """Quem ocupa em cada lista; `None` onde a conta recusa por empate na fronteira."""
        lido = {}
        for lista in self.ordens:
            try:
                lido[lista] = self.ocupando(lista)
            except apuracao.EmpateNaFronteiraDoAlvo:
                lido[lista] = None
        return lido


def so_ela_saiu(antes, depois, pessoa):
    return all(
        depois[lista] == (None if antes[lista] is None else antes[lista] - {pessoa})
        for lista in antes
    )


class TestACotistaQueOcupavaPelaAmpla:
    def _certame(self):
        """Bia ocupa pela ampla, e por isso Caio e Davi ocupam as duas vagas da reserva."""
        return Certame(
            ordens={AMPLA: ["ana", "bia", "edu"], "ppi": ["bia", "caio", "davi", "eva"]},
            vagas={AMPLA: 2, "ppi": 2},
        )

    def test_a_desistencia_nao_a_devolve_a_reserva_nem_tira_a_vaga_de_quem_ocupa(self):
        certame = self._certame()
        antes = certame.retrato()
        assert antes == {AMPLA: {"ana", "bia"}, "ppi": {"caio", "davi"}}

        certame.desistir("bia", AMPLA)

        assert certame.retrato() == {AMPLA: {"ana"}, "ppi": {"caio", "davi"}}

    def test_a_exclusao_de_antes_continua_devolvendo_porque_o_acervo_nao_e_relido(self):
        """FR-11207: a linha antiga é só da ampla, e a conta dela é a do dia em que foi gravada."""
        certame = self._certame()

        certame.registrar(AMPLA, EXCLUI, "bia", SO_A_LISTA)

        assert certame.retrato() == {AMPLA: {"ana"}, "ppi": {"bia", "caio"}}


def test_quem_desiste_pela_reserva_sai_tambem_da_ampla_e_ninguem_sobe():
    certame = Certame(
        ordens={AMPLA: ["ana", "edu", "bia"], "ppi": ["bia", "caio"]}, vagas={AMPLA: 3, "ppi": 1}
    )
    # Na ampla de três vagas Bia é titular, e a reserva é de Caio.
    assert certame.retrato() == {AMPLA: {"ana", "edu", "bia"}, "ppi": {"caio"}}

    certame.desistir("bia", "ppi")

    assert certame.retrato() == {AMPLA: {"ana", "edu"}, "ppi": {"caio"}}


def test_com_convocacao_nas_duas_listas_ela_sai_das_duas_uma_vez_so():
    certame = Certame(
        ordens={AMPLA: ["ana", "edu", "bia"], "ppi": ["bia", "caio"]}, vagas={AMPLA: 1, "ppi": 1}
    )
    assert certame.retrato() == {AMPLA: {"ana"}, "ppi": {"bia"}}

    certame.desistir("bia", AMPLA, "ppi")

    assert certame.retrato() == {AMPLA: {"ana"}, "ppi": set()}, "a vaga falta; Caio não sobe só"


def test_duas_reservas_a_saida_alcanca_as_duas():
    certame = Certame(
        ordens={AMPLA: ["ana"], "ppi": ["bia", "caio"], "pcd": ["bia", "davi"]},
        vagas={AMPLA: 1, "ppi": 1, "pcd": 1},
    )
    assert certame.retrato() == {AMPLA: {"ana"}, "ppi": {"bia"}, "pcd": {"bia"}}

    certame.desistir("bia", "ppi")

    assert certame.retrato() == {AMPLA: {"ana"}, "ppi": set(), "pcd": set()}


def test_a_titular_eliminada_na_etapa_continua_sem_ocupar_e_a_vaga_dela_nao_passa_adiante():
    certame = Certame(
        ordens={AMPLA: ["ana", "bia", "edu"], "ppi": ["bia", "caio", "davi"]},
        vagas={AMPLA: 2, "ppi": 1},
        habilitadas={"ana", "caio", "davi", "edu"},
    )
    antes = certame.retrato()
    assert "bia" not in antes[AMPLA] | antes["ppi"]

    certame.desistir("bia", AMPLA)

    assert certame.retrato() == antes


def test_o_empate_na_fronteira_recusa_antes_e_depois_e_a_desistencia_nao_o_resolve():
    """Desistir não desempata: a pessoa continua na janela, e o julgamento continua devido."""
    certame = Certame(
        ordens={AMPLA: ["ana", "bia", "edu"], "ppi": ["bia"]},
        vagas={AMPLA: 2, "ppi": 1},
        empates={AMPLA: {"bia": 2, "edu": 2}},
    )
    assert certame.retrato()[AMPLA] is None

    certame.desistir("bia", AMPLA)

    assert certame.retrato()[AMPLA] is None


def _sortear(sorte):
    """Um certame com uma ou duas reservas, eliminações, empates e um passado possível."""
    pessoas = [f"p{n}" for n in range(sorte.randint(4, 12))]
    ampla = sorte.sample(pessoas, len(pessoas))
    ordens = {AMPLA: ampla}
    for reserva in ["ppi", "pcd"][: sorte.randint(1, 2)]:
        ordens[reserva] = [p for p in ampla if sorte.random() < 0.5]
    vagas = {lista: sorte.randint(1, max(1, len(o) // 2)) for lista, o in ordens.items()}
    habilitadas = {p for p in pessoas if sorte.random() < 0.85} if sorte.random() < 0.5 else None
    empates = {}
    if sorte.random() < 0.3:
        lista = sorte.choice(list(ordens))
        if len(ordens[lista]) > 1:
            inicio = sorte.randrange(len(ordens[lista]) - 1)
            empates[lista] = dict.fromkeys(ordens[lista][inicio : inicio + 2], inicio + 1)
    certame = Certame(ordens=ordens, vagas=vagas, habilitadas=habilitadas, empates=empates)
    for _ in range(sorte.randint(0, 5)):
        lista = sorte.choice(list(ordens))
        ocupando = certame.retrato()[lista]
        if ocupando is None:
            continue
        excluidas = {p for onde, e, p, _a in certame.efeitos if onde == lista and e == EXCLUI}
        livres = [p for p in ordens[lista] if p not in ocupando | excluidas]
        if ocupando and sorte.random() < 0.5:
            certame.registrar(lista, EXCLUI, sorte.choice(sorted(ocupando)))
        elif livres and len(ocupando) < vagas[lista]:
            certame.registrar(lista, INCLUI, livres[0])
    return certame


def test_em_nenhuma_situacao_sorteada_outra_pessoa_entra_ou_sai():
    """SC-5008. Semente fixa: a falha se reproduz, e o caso impresso basta para estudá-la."""
    sorte = random.Random(208)
    casos = duas_reservas = com_empate = com_eliminada = encerrou_duas = 0
    for _ in range(12_000):
        certame = _sortear(sorte)
        listas = list(certame.ordens)
        pessoa = sorte.choice(certame.ordens[AMPLA])
        onde = [lista for lista in listas if pessoa in certame.ordens[lista]]
        alcancadas = sorte.sample(onde, sorte.randint(1, len(onde)))
        antes = certame.retrato()

        certame.desistir(pessoa, *alcancadas)

        depois = certame.retrato()
        assert so_ela_saiu(antes, depois, pessoa), (vars(certame), pessoa, antes, depois)
        casos += 1
        duas_reservas += len(listas) == 3
        com_empate += bool(certame.empates)
        com_eliminada += certame.habilitadas is not None
        encerrou_duas += len(alcancadas) > 1
    # O ensaio só prova o que sorteou: cada situação pedida apareceu de verdade.
    assert min(duas_reservas, com_empate, com_eliminada, encerrou_duas) > casos // 10
