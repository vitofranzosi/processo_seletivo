"""A condução da classificação, do começo: a situação, o que fazer agora e o que vem depois (267).

**Apresentação, e não motor.** O estado de cada operação é a célula da derivação da `127`, a mesma
do Centro e de Minhas atividades, e a ação é a primeira providência dela que a pessoa pratica: este
módulo não decide precedência, não autoriza, não recusa e não grava (FR-17101). Ele escolhe **onde**
cada gesto da `049` aparece: o da vez no alto, o que também cabe ao lado, e o que se recomenda
esperar, recolhido.

**Refazer e praticar são ações separadas**, ainda que da mesma operação: refazer se faz numa lista,
com motivo, e o gesto pratica nas que ainda não têm o ato. Com uma só das duas, a outra sumia.
"""

import re
from collections import namedtuple
from dataclasses import dataclass, field

from django.utils import timezone

from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import conceitos, quem_faz_o_que
from processo_seletivo.interface import conducao_do_marco as conducao

#: O ponto da derivação que dá a célula de cada operação. Na ordem, o do sorteio, quando há um.
PONTOS = {
    conducao.ORDENAR: (a.ORDEM, a.SORTEIO),
    conducao.CORTAR: (a.CORTE,),
    conducao.APURAR: (a.APURACAO,),
    conducao.PUBLICAR: (a.RESULTADO,),
}
#: Os passos do sorteio antes dele. Praticam-se na tela do sorteio, e a ação é o caminho até lá.
DO_SORTEIO = (a.RELACAO, a.SEMENTE, a.SORTEIO)

#: O que acontece ao praticar antes da hora: o comando aceita, e o preço é refazer (FR-17105).
SE_FOR_AGORA = {
    conducao.ORDENAR: "Sai só com quem já tem resultado. Quando os outros chegarem, será preciso "
    "classificar de novo, com motivo.",
    conducao.CORTAR: "Se um recurso mudar a classificação, será preciso definir de novo, com "
    "motivo.",
    conducao.APURAR: "O número sai com o que se sabe agora, e será preciso definir de novo quando "
    "isso mudar.",
    conducao.PUBLICAR: "Se a classificação mudar, será preciso publicar de novo.",
}

NINGUEM_CONCORRE = "O ato registra que ninguém concorre, e esse registro não se desfaz."

#: Por que o ato se refaz. A derivação diz o que o sistema comparou ("a regra ou o universo mudaram
#: depois da emissão"); aqui, o que isso quer dizer para quem conduz.
MUDOU = {
    conducao.ORDENAR: "Uma nota, uma regra do Edital ou quem concorre mudou depois dela.",
    conducao.CORTAR: "A classificação, as vagas ou a regra do Edital mudou depois dessa definição.",
    conducao.APURAR: "A classificação, um resultado ou uma desistência mudou a conta das vagas.",
    conducao.PUBLICAR: "O público ainda lê o resultado anterior.",
}

AMPLA = "Ampla concorrência"

REFAZER, PRATICAR = "refazer", "praticar"

#: O que se espera. `curta` é a expressão que esta tela redigiu, e que cabe em "Falta …"; a que veio
#: do comando ou da derivação já é uma frase, e não ganha prefixo.
Espera = namedtuple("Espera", ("texto", "curta"))
NADA_A_ESPERAR = Espera("", False)


@dataclass(frozen=True)
class Acao:
    """O que se faz agora: um gesto da condução, ou o caminho à tela em que o ato se pratica."""

    operacao: str
    titulo: str
    botao: str
    #: As listas em que age, quando não são todas.
    quais: str = ""
    #: Com endereço, é caminho: refazer se faz na tela da lista, com motivo (FR-17103).
    url: str = ""
    razao: str = ""
    #: Só nas outras ações disponíveis: o que acontece se for feita agora.
    se_for_agora: str = ""

    @property
    def titulo_no_meio(self):
        return self.titulo[:1].lower() + self.titulo[1:]


@dataclass
class Agora:
    frase: str
    complemento: str = ""
    acao: Acao | None = None
    tambem: list = field(default_factory=list)
    outras: list = field(default_factory=list)
    depois: str = ""
    #: Sem ação aqui, a primeira da pessoa noutro lugar deste Perfil, com o caminho (FR-17104).
    proximo: object = None
    com_outros: list = field(default_factory=list)
    colunas: list = field(default_factory=list)
    linhas: list = field(default_factory=list)
    #: `{lista: (situação, Espera)}` da definição das vagas, para a tela da ocupação (277).
    vagas: dict = field(default_factory=dict)
    #: Falso com o Processo encerrado ou cancelado: a frase o diz, e nada se pratica.
    ativo: bool = True


Lista = namedtuple("Lista", ("rotulo", "celulas", "indicador", "id"))


def ler(
    atual,
    perfil,
    marco,
    indicador,
    gestos,
    *,
    sorteia,
    nome_da_etapa="",
    aceitaria=lambda operacao: set(),
    estado_final="",
    com_quem=lambda responsavel, **onde: ("", ""),
):
    """O alto da tela e a tabela, ou `None` quando a derivação não trouxe este marco (FR-17112).

    `aceitaria(operacao)` devolve as listas em que a conferência praticaria o ato agora. É ela que
    responde o que dá para antecipar, e só quando alguma lista espera: adivinhar errou nos dois
    sentidos. `estado_final` é "encerrado" ou "cancelado", quando o Processo já terminou.
    `com_quem(responsavel)` devolve `(nomes, falta)` de quem pratica o ato (290, FR-19606).
    """
    pontos = {
        ponto.tipo: ponto
        for ponto in perfil.pontos
        if ponto.marco and str(ponto.marco.get("id")) == str(marco["id"])
    }
    if not any(tipo in pontos for tipo in PONTOS[conducao.ORDENAR]):
        return None
    return _Leitura(
        atual,
        perfil,
        marco,
        pontos,
        indicador,
        gestos,
        sorteia,
        nome_da_etapa,
        aceitaria,
        estado_final,
        com_quem,
    ).montar()


class _Leitura:
    def __init__(
        self,
        atual,
        perfil,
        marco,
        pontos,
        indicador,
        gestos,
        sorteia,
        nome_da_etapa,
        aceitaria,
        estado_final,
        com_quem,
    ):
        self.atual, self.perfil, self.marco, self.pontos = atual, perfil, marco, pontos
        self.sorteia, self.etapa = sorteia, nome_da_etapa
        self.aceitaria, self.estado_final = aceitaria, estado_final
        self.com_quem = com_quem
        self.avanca = conducao.avanca(marco)
        #: O que o corte define, como sujeito da frase, e como ele se chama na tabela.
        self.o_corte = "quem avança" if self.avanca else "o limite da chamada"
        self.a_ordem = "o sorteio" if sorteia else "a classificação"
        self.gestos = {gesto["operacao"] for gesto in gestos}
        #: Só as listas com gente contam nas frases.
        self.listas, self.sem_gente = [], []
        nomes = _nomes(perfil.perfil)
        das_operacoes = {
            operacao: next((pontos[tipo] for tipo in tipos if tipo in pontos), None)
            for operacao, tipos in PONTOS.items()
        }
        for linha in indicador["linhas"]:
            celulas = {
                operacao: ponto.celula(linha["lista_id"]) if ponto is not None else None
                for operacao, ponto in das_operacoes.items()
            }
            rotulo = nomes.get(str(linha["lista_id"] or ""), linha["rotulo"])
            destino = self.sem_gente if linha["sem_inscrito"] else self.listas
            destino.append(Lista(rotulo, celulas, linha["celulas"], linha["lista_id"]))

    def montar(self):
        ativo = self.atual.alcance.ativo
        self.da_vez = self._da_vez() if ativo else []
        agora = Agora(*self._situacao(), ativo=ativo)
        if self.da_vez:
            acoes = [acao for acao, _ in self.da_vez]
            agora.acao, agora.tambem = acoes[0], acoes[1:]
            agora.depois = self._depois(agora.acao.operacao)
        elif ativo:
            agora.proximo = self._noutro_lugar()
        if ativo:
            praticaveis = {acao.operacao for acao, tipo in self.da_vez if tipo == PRATICAR}
            agora.outras = [
                self._antecipada(operacao, listas)
                for operacao in conducao.OPERACOES
                if operacao in self.gestos
                and operacao not in praticaveis
                and (listas := self._que_antecipam(operacao))
            ]
            agora.com_outros = self._com_outros()
        elif publicar := self._publicar_depois_do_fim():
            agora.outras = [publicar]
        agora.vagas = {
            str(lista.id or ""): (celula.situacao, self._espera(conducao.APURAR, lista.celulas))
            for lista in [*self.listas, *self.sem_gente]
            if (celula := lista.celulas[conducao.APURAR]) is not None
        }
        agora.colunas = self._colunas()
        agora.linhas = [
            {
                "rotulo": lista.rotulo,
                "celulas": _sem_repetir_a_nota(
                    {"coluna": nome, **self._na_tabela(operacao, lista)}
                    for operacao, nome in agora.colunas
                ),
            }
            for lista in [*self.listas, *self.sem_gente]
        ]
        return agora

    # --- o que fazer agora ----------------------------------------------------------------------

    def _pode(self, celula):
        return celula is not None and self.atual.pode_praticar(celula, self.perfil.perfil)

    def _a_praticar(self, operacao):
        """As listas em que a pessoa pratica a operação agora.

        **O corte e as vagas da lista cuja classificação está por refazer ficam de fora**: o comando
        os recusa, e o que se faz agora é a classificação.
        """
        return [
            lista
            for lista in self.listas
            if self._pode(lista.celulas[operacao])
            and (operacao == conducao.ORDENAR or self._ordem_em_dia(lista))
        ]

    def _ordem_em_dia(self, lista):
        ordem = lista.celulas[conducao.ORDENAR]
        return ordem is not None and ordem.situacao == a.FEITO

    def _da_vez(self):
        """`[(ação, tipo)]` que cabem à pessoa, **na ordem das providências do Centro** (FR-17102).

        Primeiro as que são dela; depois as que ela só pode praticar (o Gestor, com presidência
        ativa).
        """
        possiveis = self._do_sorteio() if self.sorteia else {}
        for operacao in conducao.OPERACOES:
            if self.sorteia and operacao == conducao.ORDENAR:
                continue
            listas = self._a_praticar(operacao)
            # Republicar é o mesmo gesto de publicar: a conferência leva as duas.
            refazer = [
                lista
                for lista in listas
                if lista.celulas[operacao].situacao == a.OBSOLETO
                and not (operacao == conducao.PUBLICAR and operacao in self.gestos)
            ]
            praticar = [lista for lista in listas if lista not in refazer]
            if refazer:
                possiveis[(operacao, REFAZER)] = self._refazer(operacao, refazer)
            if praticar and operacao in self.gestos:
                possiveis[(operacao, PRATICAR)] = self._gesto(operacao, praticar)
        # As dela primeiro; as que só têm o caminho, depois. A ordem de cada grupo é a do Centro.
        daqui = [i for i in self.perfil.providencias if i.marco_id == str(self.marco["id"])]
        ordem = [self._chave(item) for item in sorted(daqui, key=lambda item: not item.sua)]
        chaves = [chave for chave in dict.fromkeys(ordem) if chave in possiveis]
        chaves += [chave for chave in possiveis if chave not in chaves]
        return [(possiveis[chave], chave[1]) for chave in chaves]

    def _chave(self, providencia):
        if self.sorteia and providencia.natureza in DO_SORTEIO:
            return (providencia.natureza, PRATICAR)
        operacao = next((o for o, t in PONTOS.items() if providencia.natureza in t), None)
        republica = operacao == conducao.PUBLICAR and operacao in self.gestos
        refaz = providencia.situacao == a.OBSOLETO and not republica
        return (operacao, REFAZER if refaz else PRATICAR)

    def _do_sorteio(self):
        """Os passos do sorteio que a pessoa pratica: congelar, obter a semente, sortear. A ação é o
        caminho à tela dele, que tem a situação e o formulário de cada um (264)."""
        possiveis = {}
        for tipo in DO_SORTEIO:
            ponto = self.pontos.get(tipo)
            listas = [
                lista
                for lista in self.listas
                if ponto is not None and self._pode(ponto.celula(lista.id))
            ]
            if not listas:
                continue
            celula = ponto.celula(listas[0].id)
            possiveis[(tipo, PRATICAR)] = Acao(
                conducao.ORDENAR,
                conceitos.ato_simples(celula.natureza, celula.ato),
                "Abrir o sorteio",
                quais="" if tipo == a.SEMENTE else self._quais(listas),
                url=celula.url,
            )
        return possiveis

    def _refazer(self, operacao, listas):
        return Acao(
            operacao,
            self._titulo_de_refazer(operacao, [lista.rotulo for lista in listas]),
            f"Abrir {listas[0].rotulo}",
            url=listas[0].celulas[operacao].url,
            razao=MUDOU[operacao],
        )

    def _gesto(self, operacao, listas):
        razoes = []
        if operacao == conducao.PUBLICAR:
            # O gesto publica numa natureza só. Com listas em momentos diferentes, conta as que não
            # têm resultado, e diz as que já podem ter o definitivo.
            nunca = [x for x in listas if x.celulas[operacao].divulgado == a.NADA]
            demais = [
                x for x in listas if x not in nunca and x.celulas[operacao].situacao != a.OBSOLETO
            ]
            if nunca and demais:
                listas = [x for x in listas if x not in demais]
                razoes.append(
                    f"O definitivo de {_juntos(x.rotulo for x in demais)} também já pode sair: "
                    "escolha a natureza."
                )
        vazias = [x for x in listas if x.celulas[operacao].lista_vazia]
        if vazias:
            razoes.append(f"{_maiuscula(_juntos(x.rotulo for x in vazias))} sairá sem ninguém.")
        return Acao(
            operacao,
            self._titulo(operacao, len(listas)),
            self._botao(operacao, len(listas)),
            quais=self._quais(listas),
            razao=" ".join(razoes),
        )

    def _quais(self, listas):
        todas = len(listas) == len(self.listas)
        return "" if todas else _juntos(lista.rotulo for lista in listas)

    def _que_antecipam(self, operacao):
        """As listas em que a conferência praticaria o ato agora, e a derivação manda esperar.
        Oferecer o que sempre falha é o que a `034` proibiu."""
        listas = [
            lista
            for lista in self.listas
            if lista.indicador[operacao]["estado"] == conducao.FALTA
            and lista.celulas[operacao] is not None
            and lista.celulas[operacao].situacao in (a.DEPOIS, a.AGUARDA)
        ]
        # Publicar não se antecipa: o que espera é a classificação, ou o prazo, e os dois recusam.
        if not listas or operacao == conducao.PUBLICAR:
            return []
        aceitas = self.aceitaria(operacao)
        return [lista for lista in listas if lista.id in aceitas]

    def _publicar_depois_do_fim(self):
        """Com o Processo terminado, o comando só aceita divulgar sem abrir prazo novo (256)."""
        if conducao.PUBLICAR not in self.gestos:
            return None
        cabe_recurso = (self.marco.get("appealWindow") or {}).get("admits")
        listas = [
            lista
            for lista in self.listas
            if self._ordem_em_dia(lista)
            and (celula := lista.celulas[conducao.PUBLICAR]) is not None
            and celula.situacao in a.A_PRATICAR
            # Divulgado, e este ato: o refeito depois do preliminar abriria prazo novo.
            and (not cabe_recurso or (celula.divulgado != a.NADA and celula.situacao != a.OBSOLETO))
        ]
        if not listas:
            return None
        return Acao(
            conducao.PUBLICAR,
            self._titulo(conducao.PUBLICAR, len(listas)),
            self._botao(conducao.PUBLICAR, 0),
            quais=self._quais(listas),
            razao=f"O Processo está {self.estado_final}. A divulgação que não abre prazo de "
            "recurso continua possível.",
            se_for_agora="O candidato passa a ler este resultado.",
        )

    def _antecipada(self, operacao, listas):
        razoes = dict.fromkeys(self._espera(operacao, lista.celulas) for lista in listas)
        vazias = all(lista.celulas[operacao].lista_vazia for lista in listas)
        return Acao(
            operacao,
            self._titulo(operacao, 0),
            self._botao(operacao, 0),
            quais=self._quais(listas),
            razao=" ".join(_por_que_esperar(razao) for razao in razoes if razao.texto),
            se_for_agora=NINGUEM_CONCORRE if vazias else SE_FOR_AGORA[operacao],
        )

    def _titulo(self, operacao, quantas):
        listas = _listas(quantas) if quantas else ""
        return {
            conducao.ORDENAR: f"Classificar {listas or 'as listas'}",
            conducao.CORTAR: conceitos.nome_do_corte(self.avanca)
            + (f" para {self.etapa}" if self.avanca and self.etapa else "")
            + (f", em {listas}" if listas else ""),
            conducao.APURAR: "Definir quem ocupa cada vaga" + (f", em {listas}" if listas else ""),
            conducao.PUBLICAR: f"Publicar o resultado{' de ' + listas if listas else ''}",
        }[operacao]

    def _botao(self, operacao, quantas):
        """O botão abre a conferência, e diz isso: nada é praticado neste clique (UX-5602)."""
        define = conceitos.nome_do_corte(self.avanca)
        return {
            conducao.ORDENAR: "Conferir e classificar"
            + (f" {_listas(quantas)}" if quantas else ""),
            conducao.CORTAR: f"Conferir e {define[:1].lower()}{define[1:]}",
            conducao.APURAR: "Conferir e definir quem ocupa cada vaga",
            conducao.PUBLICAR: "Conferir e publicar",
        }[operacao]

    def _titulo_de_refazer(self, operacao, rotulos):
        o_que = {
            conducao.ORDENAR: "Refazer a classificação",
            conducao.CORTAR: "Redefinir "
            + conceitos.nome_do_corte(self.avanca).removeprefix("Definir "),
            conducao.APURAR: "Atualizar quem ocupa cada vaga",
            conducao.PUBLICAR: "Publicar o resultado de novo",
        }[operacao]
        return f"{o_que}: {_juntos(rotulos)}"

    # --- o que vem depois, e com quem está -------------------------------------------------------

    def _depois(self, operacao):
        if operacao == conducao.ORDENAR:
            define = conceitos.nome_do_corte(self.avanca).removeprefix("Definir ")
            passo = f" e a comissão define {define}" if self._celulas(conducao.CORTAR) else ""
            return f"Depois, quem publica divulga o resultado{passo}."
        if operacao == conducao.CORTAR:
            if self.avanca:
                onde = f"em {self.etapa}" if self.etapa else "na Etapa seguinte"
                return f"Depois, a comissão avalia quem avançou, {onde}."
            return "Depois, a comissão define quem ocupa cada vaga."
        if operacao == conducao.APURAR:
            return "Depois, a comissão convoca quem ocupa as vagas."
        cabe_recurso = (self.marco.get("appealWindow") or {}).get("admits")
        primeiro = any(c.divulgado == a.NADA for _, c in self._celulas(conducao.PUBLICAR))
        prazo = ", e o prazo de recurso do preliminar começa a correr" if cabe_recurso else ""
        return f"Depois, o candidato lê o resultado{prazo if primeiro else ''}."

    def _noutro_lugar(self):
        """A primeira providência fora desta tela: avaliar quem avançou, convocar. A que é da pessoa
        vem antes da que ela só pode praticar, e a necessária, antes da condicional (290).

        **A Etapa que este corte governa entra**, e as outras não (FR-19604): as providências de
        Etapa são do Edital, e não do Perfil, e por isso a tela dizia "falta o resultado de quem
        avançou" sem caminho até lá.
        """
        daqui = {tipo for tipos in PONTOS.values() for tipo in tipos} | set(DO_SORTEIO)
        governada = str(faixa.etapa_governada(self.marco.get("cutRule")) or "")
        da_etapa = [
            item
            for item in self.atual.providencias
            if governada and quem_faz_o_que.etapa_da(item) == governada
        ]
        return next(
            (
                item
                for item in sorted(
                    [*da_etapa, *self.perfil.providencias],
                    key=lambda item: (not item.sua, item.condicional),
                )
                if item.url
                and item.situacao in a.A_PRATICAR
                and not (item.marco_id == str(self.marco["id"]) and item.natureza in daqui)
            ),
            None,
        )

    def _com_outros(self):
        """O que alguém pratica agora e não é desta pessoa, uma frase por ato (FR-17111)."""
        frases = []
        for tipo in (a.RELACAO, a.SEMENTE) if self.sorteia else ():
            ponto = self.pontos.get(tipo)
            celulas = [ponto.celula(lista.id) for lista in self.listas] if ponto else []
            abertas = [c for c in celulas if c is not None and c.situacao in a.A_PRATICAR]
            if abertas and not any(self._pode(c) for c in abertas):
                ato = conceitos.ato_simples(abertas[0].natureza, abertas[0].ato)
                frases.append(f"{ato} está com a comissão.")
        for operacao in conducao.OPERACOES:
            abertas = [
                lista
                for lista in self.listas
                if (celula := lista.celulas[operacao]) is not None
                and celula.situacao in a.A_PRATICAR
                and not self._pode(celula)
                and (operacao == conducao.ORDENAR or self._ordem_em_dia(lista))
            ]
            if not abertas:
                continue
            sorteio = self.sorteia and operacao == conducao.ORDENAR
            titulo = "Realizar o sorteio" if sorteio else self._titulo(operacao, 0)
            quais = self._quais(abertas)
            frases.append(
                self._com_quem_esta(
                    f"{titulo}{f' ({quais})' if quais else ''}",
                    abertas[0].celulas[operacao].responsavel,
                    "quem tem o papel Publicador"
                    if operacao == conducao.PUBLICAR
                    else "a comissão",
                )
            )
        return frases

    def _com_quem_esta(self, ato, responsavel, papel):
        """Quem pratica, pelo nome; a falta de quem pratique; ou o papel, para quem não vê os nomes
        (290, FR-19606)."""
        nomes, falta = self.com_quem(responsavel, perfil_id=self.perfil.perfil.get("id"))
        if falta:
            return f"{ato}: {falta}."
        return f"{ato} está com {nomes or papel}."

    # --- a situação ------------------------------------------------------------------------------

    def _situacao(self):
        """`(frase, complemento)`: em que pé a classificação está (FR-17100)."""
        if not self.atual.alcance.ativo:
            return (
                f"O Processo está {self.estado_final}.",
                "O que foi feito nesta classificação continua aqui, para consulta.",
            )
        ordem = self._celulas(conducao.ORDENAR)
        if not ordem:
            return "Ninguém concorre nesta classificação até agora.", ""
        por_refazer = self._por_refazer()
        if por_refazer:
            return por_refazer
        if any(celula.situacao != a.FEITO for _, celula in ordem):
            return self._por_classificar(ordem)
        return self._classificadas(len(ordem))

    def _por_refazer(self):
        """A lista que ficou para trás, dita a todos os papéis. **A frase acompanha a ação**: com
        mais de uma operação por refazer, a da ação vem primeiro."""
        da_vez = [acao.operacao for acao, tipo in self.da_vez if tipo == REFAZER]
        frases = []
        for operacao in dict.fromkeys(
            [*da_vez, conducao.ORDENAR, conducao.CORTAR, conducao.APURAR]
        ):
            listas = [
                lista.rotulo
                for lista in self.listas
                if (celula := lista.celulas[operacao]) is not None
                and (
                    celula.situacao == a.OBSOLETO
                    or celula.vigente_para_tras
                    # O sorteio por anular vem impedido, à espera da extração nova: já foi feito.
                    or operacao == conducao.ORDENAR
                    and lista.indicador[operacao]["estado"] == conducao.OBSOLETO
                )
                and (operacao == conducao.ORDENAR or self._ordem_em_dia(lista))
            ]
            if listas:
                frases.append(f"{_maiuscula(_juntos(listas))}: {self._precisa(operacao)}.")
        if not frases:
            return None
        esperas = {
            self._espera(conducao.ORDENAR, lista.celulas)
            for lista in self.listas
            if (ordem := lista.celulas[conducao.ORDENAR]) is not None
            and (ordem.vigente_para_tras or ordem.situacao == a.IMPEDIDO)
        }
        demais = [*frases[1:], *(_por_que_esperar(espera) for espera in esperas)]
        return frases[0], " ".join(demais)

    def _precisa(self, operacao):
        return {
            conducao.ORDENAR: f"{self.a_ordem} precisa ser "
            + ("refeito" if self.sorteia else "refeita"),
            conducao.CORTAR: f"{self.o_corte} precisa ser redefinido",
            conducao.APURAR: "a definição das vagas precisa ser atualizada",
            conducao.PUBLICAR: "o resultado precisa ser publicado de novo",
        }[operacao]

    def _por_classificar(self, ordem):
        """Parte das listas, ou todas, ainda sem a classificação."""
        verbo, feita = ("sortear", "sorteada") if self.sorteia else ("classificar", "classificada")
        total = len(ordem)
        feitas = [rotulo for rotulo, celula in ordem if celula.situacao == a.FEITO]
        faltam = [(rotulo, celula) for rotulo, celula in ordem if celula.situacao != a.FEITO]
        prontas = [rotulo for rotulo, celula in faltam if celula.situacao == a.PENDENTE]
        esperam = [
            (rotulo, self._espera(conducao.ORDENAR, {conducao.ORDENAR: celula}))
            for rotulo, celula in faltam
            if celula.situacao != a.PENDENTE
        ]
        razoes = dict.fromkeys(espera for _, espera in esperam if espera.texto)
        uma_razao = _por_que_esperar(next(iter(razoes))) if len(razoes) == 1 else ""
        if feitas:
            falta = f"Falta {verbo} {_juntos(rotulo for rotulo, _ in faltam)}."
            if self.da_vez and self.da_vez[0][0].operacao != conducao.ORDENAR:
                # A frase acompanha a ação: falar de uma lista e mandar agir noutra confunde.
                ja = f"já está {feita}" if len(feitas) == 1 else f"já estão {feita}s"
                return f"{_maiuscula(_juntos(feitas))} {ja}.", f"{falta} {uma_razao}".strip()
            return falta, uma_razao
        if not prontas:
            return f"Ainda não é hora de {verbo}.", uma_razao or self._cada_uma(esperam)
        if len(prontas) == total:
            quantas = "A lista está pronta" if total == 1 else f"As {total} listas estão prontas"
            return f"{quantas} para {verbo}.", ""
        estao = "está pronta" if len(prontas) == 1 else "estão prontas"
        return f"{len(prontas)} de {total} listas {estao} para {verbo}.", self._cada_uma(esperam)

    def _cada_uma(self, esperam):
        """O motivo de cada lista que espera, uma vez por motivo."""
        por_razao = {}
        for rotulo, espera in esperam:
            por_razao.setdefault(espera, []).append(rotulo)
        return " ".join(
            f"{_maiuscula(_juntos(rotulos))}: {_por_que_esperar(espera, no_meio=True)}"
            for espera, rotulos in por_razao.items()
            if espera.texto
        )

    def _classificadas(self, total):
        feita = "sorteada" if self.sorteia else "classificada"
        todas = f"A lista está {feita}." if total == 1 else f"As {total} listas estão {feita}s."
        cortes = [celula for _, celula in self._celulas(conducao.CORTAR)]
        resultados = [celula for _, celula in self._celulas(conducao.PUBLICAR)]
        nada_divulgado = bool(resultados) and all(c.divulgado == a.NADA for c in resultados)
        # O corte que só espera a divulgação não falta: dizer que falta apontaria o passo errado.
        if (
            nada_divulgado
            and cortes
            and all(c.situacao == a.AGUARDA and c.ate is None for c in cortes)
        ):
            return (
                f"{todas} Falta divulgar o resultado.",
                f"{_maiuscula(self.o_corte)} se define depois do prazo de recurso, que começa na "
                "divulgação.",
            )
        if nada_divulgado and self.da_vez and self.da_vez[0][0].operacao == conducao.PUBLICAR:
            return f"{todas} Falta divulgar o resultado.", ""
        pronta = todas
        for operacao, falta, feito in (
            (
                conducao.CORTAR,
                f"Falta definir {self.o_corte}.",
                f"{_maiuscula(self.o_corte)} está definido.",
            ),
            (conducao.APURAR, "Falta definir quem ocupa cada vaga.", "As vagas estão definidas."),
        ):
            abertas = [
                lista
                for lista in self.listas
                if (celula := lista.celulas[operacao]) is not None
                and celula.situacao not in (a.FEITO, a.NAO_SE_APLICA)
            ]
            if abertas:
                esperas = {
                    self._espera(operacao, lista.celulas)
                    for lista in abertas
                    if lista.celulas[operacao].situacao != a.PENDENTE
                }
                espera = _por_que_esperar(esperas.pop()) if len(esperas) == 1 else ""
                if any(x.indicador[operacao]["estado"] == conducao.OBSOLETO for x in abertas):
                    # O verbo é o do ato que a pessoa vai ler no botão (290, FR-19611).
                    de_novo = "atualizar" if operacao == conducao.APURAR else "redefinir"
                    falta = falta.replace("Falta definir", f"Falta {de_novo}")
                return f"{pronta} {falta}", espera or self._do_resultado()
            if self._celulas(operacao):
                pronta = feito
        return pronta, self._do_resultado()

    def _do_resultado(self):
        ditos = [celula.divulgado for _, celula in self._celulas(conducao.PUBLICAR)]
        if not ditos:
            return ""
        if all(dito == a.NADA for dito in ditos):
            return "O resultado ainda não foi divulgado."
        if all(dito == a.DEFINITIVO for dito in ditos):
            return "O resultado definitivo está divulgado."
        if all(dito == a.PRELIMINAR for dito in ditos):
            return "O resultado preliminar está divulgado."
        divulgadas = sum(1 for dito in ditos if dito != a.NADA)
        if divulgadas < len(ditos):
            return f"O resultado foi divulgado em {divulgadas} de {len(ditos)} listas."
        return "O resultado está divulgado, definitivo em parte das listas."

    # --- a tabela --------------------------------------------------------------------------------

    def _celulas(self, operacao):
        """`[(rótulo, célula)]` das listas em que a operação se aplica."""
        return [
            (lista.rotulo, celula)
            for lista in self.listas
            if (celula := lista.celulas[operacao]) is not None
            and celula.situacao != a.NAO_SE_APLICA
        ]

    def _colunas(self):
        nomes = {
            conducao.ORDENAR: "Sorteio" if self.sorteia else "Classificação",
            conducao.CORTAR: "Quem avança" if self.avanca else "Quem pode ser convocado",
            conducao.APURAR: "Vagas",
            conducao.PUBLICAR: "Resultado",
        }
        return [
            (operacao, nome)
            for operacao, nome in nomes.items()
            if operacao == conducao.ORDENAR or self._celulas(operacao)
        ]

    def _na_tabela(self, operacao, lista):
        """O texto da célula: feita, falta, espera o quê, ou precisa ser refeita (FR-17107)."""
        celula, indicador = lista.celulas[operacao], lista.indicador[operacao]
        situacao = celula.situacao if celula is not None else a.NAO_SE_APLICA
        detalhe = ""
        # O que o público já lê se diz em toda situação, menos quando é o ato anterior.
        divulgado = celula is not None and celula.divulgado in (a.PRELIMINAR, a.DEFINITIVO)
        if situacao == a.FEITO or (divulgado and situacao != a.OBSOLETO):
            texto = self._feita(operacao, indicador)
            detalhe = "" if operacao == conducao.PUBLICAR else indicador["nota"]
        elif situacao == a.OBSOLETO or (
            situacao == a.DEPOIS and indicador["estado"] == conducao.OBSOLETO
        ):
            texto = self._a_refazer(operacao)
            if situacao != a.OBSOLETO:
                detalhe = _por_que_esperar(self._espera(operacao, lista.celulas))
        elif situacao == a.PENDENTE:
            texto = "Falta"
            detalhe = celula.nota if celula.lista_vazia else ""
        elif situacao == a.IMPEDIDO:
            texto, detalhe = celula.rotulo, self._impedimento(operacao, lista)
        elif situacao == a.NAO_SE_APLICA:
            texto, detalhe = "Não se aplica", indicador["nota"]
        else:
            espera = self._espera(operacao, lista.celulas)
            texto, detalhe = (
                (f"Espera {espera.texto}", "") if espera.curta else ("Espera", _frase(espera.texto))
            )
        return {
            "operacao": operacao,
            "estado": indicador["estado"],
            "situacao": situacao,
            "texto": texto,
            "detalhe": detalhe,
            "url": indicador["url"],
            "sinal": a.SINAIS[situacao] if celula is None else celula.sinal,
            "classe": a.NAO_SE_APLICA if celula is None else celula.classe,
        }

    def _a_refazer(self, operacao):
        return {
            conducao.ORDENAR: "Precisa ser refeito" if self.sorteia else "Precisa ser refeita",
            conducao.CORTAR: "Precisa ser redefinido",
            conducao.APURAR: "Precisam ser atualizadas",
            conducao.PUBLICAR: "O público lê o anterior",
        }[operacao]

    def _feita(self, operacao, indicador):
        if operacao == conducao.PUBLICAR:
            return _maiuscula(indicador["nota"] or "divulgado")
        nome = {
            conducao.ORDENAR: "Feito" if self.sorteia else "Feita",
            conducao.CORTAR: "Definido",
            conducao.APURAR: "Definidas",
        }[operacao]
        quando = indicador.get("quando")
        return f"{nome} em {timezone.localtime(quando):%d/%m/%Y}" if quando else nome

    def _impedimento(self, operacao, lista):
        """A razão da derivação, menos a que fala de corte e de geração (UX-5601)."""
        corte = lista.celulas[conducao.CORTAR]
        if operacao == conducao.PUBLICAR and corte is not None and corte.situacao == a.OBSOLETO:
            return f"{_maiuscula(self.o_corte)} precisa ser redefinido antes."
        return _frase(lista.celulas[operacao].razao)

    def _espera(self, operacao, celulas):
        """O que a célula espera, na língua da tela: a razão da derivação fala de ordem, corte e
        faixa (UX-5601). O que ela não traduz fica como foi escrito, sem prefixo."""
        celula = celulas.get(operacao)
        if celula is None or not (celula.razao or celula.situacao in (a.DEPOIS, a.AGUARDA)):
            return NADA_A_ESPERAR
        if operacao == conducao.CORTAR and celula.situacao == a.AGUARDA:
            if celula.ate:
                dia = timezone.localtime(celula.ate)
                return Espera(f"o fim do prazo de recurso, em {dia:%d/%m/%Y}", True)
            resultado = celulas.get(conducao.PUBLICAR)
            if resultado is not None and resultado.divulgado == a.NADA:
                return Espera("a divulgação do resultado", True)
            return Espera("a decisão dos recursos", True)
        if operacao != conducao.ORDENAR and celula.situacao == a.DEPOIS:
            ordem, corte = celulas.get(conducao.ORDENAR), celulas.get(conducao.CORTAR)
            if ordem is not None and (ordem.situacao == a.OBSOLETO or ordem.vigente_para_tras):
                return Espera(f"refazer {self.a_ordem}", True)
            if ordem is None or ordem.situacao != a.FEITO:
                return Espera(self.a_ordem, True)
            if operacao == conducao.APURAR:
                if corte is not None and corte.situacao not in (a.FEITO, a.NAO_SE_APLICA):
                    quem = "a definição de quem avança" if self.avanca else self.o_corte
                    return Espera(quem, True)
                if "governada" in celula.razao:
                    onde = self.etapa or "a Etapa seguinte"
                    return Espera(f"o resultado de quem avançou, em {onde}", True)
        le = re.search(r"\blê (.+?), que ainda não est", celula.razao)
        if le:
            return Espera(f"os resultados de {le[1]}", True)
        if a.REINGRESSO_NO_CORTE in celula.razao:
            return Espera(f"o resultado de quem voltou por recurso, e {self.a_ordem} com ele", True)
        return Espera(celula.razao, False)


# --- texto ---------------------------------------------------------------------------------------


def _nomes(perfil):
    """`{lista: nome}` como a pessoa o diz, sem "(linha geral do quadro)" e sem o código. Com duas
    Modalidades de mesmo nome, nenhuma é encurtada: o código é o que as separa."""
    modalidades = [m for m in perfil.get("competitionModalities") or [] if m.get("id")]
    nomes = [m.get("name") or "" for m in modalidades] + [AMPLA]
    return {"": AMPLA} | {
        str(m["id"]): m["name"] for m in modalidades if nomes.count(m.get("name") or "") == 1
    }


def _sem_repetir_a_nota(celulas):
    """ "Ninguém concorre por esta lista" se diz uma vez por linha, e não em cada operação."""
    ditas, saida = set(), []
    for celula in celulas:
        if celula["detalhe"] in ditas:
            celula["detalhe"] = ""
        ditas.add(celula["detalhe"])
        saida.append(celula)
    return saida


def _listas(quantas):
    return "1 lista" if quantas == 1 else f"{quantas} listas"


def _juntos(rotulos):
    rotulos = list(rotulos)
    return rotulos[0] if len(rotulos) == 1 else ", ".join(rotulos[:-1]) + " e " + rotulos[-1]


def _maiuscula(texto):
    return texto[:1].upper() + texto[1:]


def _frase(texto):
    texto = _maiuscula((texto or "").strip())
    return texto if not texto or texto.endswith((".", "!", "?")) else f"{texto}."


def _por_que_esperar(espera, *, no_meio=False):
    """A espera curta vira "Falta …"; a que o comando ou a derivação escreveu já é uma frase."""
    if espera.curta:
        falta = "faltam" if espera.texto.startswith("os ") else "falta"
        frase = f"{falta} {espera.texto}."
        return frase if no_meio else _maiuscula(frase)
    frase = _frase(espera.texto)
    return frase[:1].lower() + frase[1:] if no_meio else frase


__all__ = ["Acao", "Agora", "ler"]
