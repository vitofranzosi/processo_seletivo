"""A condução da classificação, do começo: a situação, o que fazer agora e o que vem depois (267).

**Apresentação, e não motor.** O estado de cada operação é a célula da derivação da `127`, a mesma
do Centro e de Minhas atividades, e a ação é a primeira providência dela que a pessoa pratica: este
módulo não decide precedência, não autoriza, não recusa e não grava (FR-17101). Ele escolhe **onde**
cada gesto da `049` aparece: o da vez no alto, o que também cabe ao lado, e o que se recomenda
esperar, recolhido. Nenhum some.
"""

from dataclasses import dataclass, field

from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import conceitos
from processo_seletivo.interface import conducao_do_marco as conducao

#: O ponto da derivação de cada operação da condução. Na ordem, vale o do sorteio quando há um.
PONTOS = {
    conducao.ORDENAR: (a.ORDEM, a.SORTEIO),
    conducao.CORTAR: (a.CORTE,),
    conducao.APURAR: (a.APURACAO,),
    conducao.PUBLICAR: (a.RESULTADO,),
}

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


#: Por que o ato se refaz. A derivação diz o que o sistema comparou ("a regra ou o universo mudaram
#: depois da emissão"); aqui, o que isso quer dizer para quem conduz.
MUDOU = {
    conducao.ORDENAR: "Uma nota, uma regra do Edital ou quem concorre mudou depois dela.",
    conducao.CORTAR: "A classificação, as vagas ou a regra do Edital mudou depois dessa definição.",
    conducao.APURAR: "A classificação, um resultado ou uma desistência mudou a conta das vagas.",
    conducao.PUBLICAR: "O público ainda lê o resultado anterior.",
}


AMPLA = "Ampla concorrência"


@dataclass(frozen=True)
class Acao:
    """O que se faz agora: um gesto da condução, ou o caminho à lista que se refaz nela."""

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
    com_outros: list = field(default_factory=list)
    colunas: list = field(default_factory=list)
    linhas: list = field(default_factory=list)


def ler(atual, perfil, marco, indicador, gestos, *, sorteia, nome_da_etapa=""):
    """O alto da tela e a tabela, ou `None` quando a derivação não trouxe este marco (FR-17112)."""
    pontos = {
        ponto.tipo: ponto
        for ponto in perfil.pontos
        if ponto.marco and str(ponto.marco.get("id")) == str(marco["id"])
    }
    por_operacao = {
        operacao: next((pontos[tipo] for tipo in tipos if tipo in pontos), None)
        for operacao, tipos in PONTOS.items()
    }
    if por_operacao[conducao.ORDENAR] is None:
        return None
    leitura = _Leitura(atual, perfil, marco, por_operacao, indicador, gestos, nome_da_etapa)
    return leitura.montar(sorteia)


class _Leitura:
    def __init__(self, atual, perfil, marco, pontos, indicador, gestos, nome_da_etapa):
        self.atual, self.perfil, self.marco = atual, perfil, marco
        self.avanca = conducao.avanca(marco)
        #: O que o corte define, como sujeito da frase: "quem avança", "o limite da chamada".
        self.o_corte = "quem avança" if self.avanca else "o limite da chamada"
        self.etapa = nome_da_etapa
        self.gestos = {gesto["operacao"] for gesto in gestos}
        #: `[(rótulo, {operação: célula}, {operação: célula do indicador})]`, das listas com gente.
        self.listas = []
        self.sem_gente = []
        nomes = _nomes(perfil.perfil)
        for linha in indicador["linhas"]:
            celulas = {
                operacao: ponto.celula(linha["lista_id"]) if ponto is not None else None
                for operacao, ponto in pontos.items()
            }
            destino = self.sem_gente if linha["sem_inscrito"] else self.listas
            rotulo = nomes.get(str(linha["lista_id"] or ""), linha["rotulo"])
            destino.append((rotulo, celulas, linha["celulas"]))

    def montar(self, sorteia):
        self.a_ordem = "o sorteio" if sorteia else "a classificação"
        da_vez = self._operacoes_da_vez()
        frase, complemento = self._situacao(sorteia, da_vez)
        agora = Agora(frase, complemento)
        if da_vez:
            agora.acao = self._acao(da_vez[0])
            agora.tambem = [self._acao(operacao) for operacao in da_vez[1:]]
            agora.depois = self._depois(da_vez[0])
        agora.outras = [
            self._antecipada(operacao)
            for operacao in conducao.OPERACOES
            if operacao in self.gestos and operacao not in da_vez and self._aceitaria(operacao)
        ]
        agora.com_outros = self._com_outros()
        agora.colunas = self._colunas(sorteia)
        agora.linhas = [
            {
                "rotulo": rotulo,
                "celulas": _sem_repetir_a_nota(
                    {"coluna": nome, **self._na_tabela(operacao, celulas, indicador[operacao])}
                    for operacao, nome in agora.colunas
                ),
            }
            for rotulo, celulas, indicador in [*self.listas, *self.sem_gente]
        ]
        return agora

    # --- o que fazer agora ----------------------------------------------------------------------

    def _a_praticar(self, operacao):
        """`[(rótulo, célula)]` das listas em que a pessoa pratica a operação agora."""
        return [
            (rotulo, celulas[operacao])
            for rotulo, celulas, _ in self.listas
            if celulas[operacao] is not None
            and self.atual.pode_praticar(celulas[operacao], self.perfil.perfil)
        ]

    def _operacoes_da_vez(self):
        """As operações que cabem à pessoa agora, **na ordem das providências do Centro**.

        Primeiro as que são dela; depois as que ela só pode praticar (o Gestor, com presidência
        ativa). A ordem entre elas é a da derivação, e não a da condução (FR-17102).
        """
        ordem = [
            operacao
            for item in self.perfil.providencias
            if item.marco_id == str(self.marco["id"]) and item.sua
            for operacao, tipos in PONTOS.items()
            if item.natureza in tipos
        ]
        cabem = [o for o in dict.fromkeys([*ordem, *conducao.OPERACOES]) if self._a_praticar(o)]
        # O sorteio tem tela própria, e a divulgação sem gesto também: o que não é gesto daqui só
        # entra com endereço.
        return [o for o in cabem if o in self.gestos or self._refazer(o) or self._fora_daqui(o)]

    def _refazer(self, operacao):
        return [(r, c) for r, c in self._a_praticar(operacao) if c.situacao == a.OBSOLETO]

    def _fora_daqui(self, operacao):
        return [(r, c) for r, c in self._a_praticar(operacao) if c.url]

    def _acao(self, operacao):
        refazer = self._refazer(operacao)
        todas = self._a_praticar(operacao)
        if refazer or operacao not in self.gestos:
            listas = refazer or todas
            rotulo, celula = listas[0]
            nome = conceitos.ato_simples(celula.natureza, celula.ato, celula.avanca)
            return Acao(
                operacao,
                self._titulo_de_refazer(operacao, [r for r, _ in listas]) if refazer else nome,
                f"Abrir {rotulo}" if refazer else f"Abrir: {nome[:1].lower()}{nome[1:]}",
                url=celula.url,
                razao=MUDOU[operacao] if refazer else "",
            )
        rotulos = [rotulo for rotulo, _ in todas]
        return Acao(
            operacao,
            self._titulo(operacao, len(rotulos)),
            self._botao(operacao, len(rotulos)),
            quais="" if len(rotulos) == len(self.listas) else _juntos(rotulos),
        )

    def _aceitaria(self, operacao):
        """Se o comando aceitaria antecipar: os outros três leem a classificação da lista, e sem ela
        recusam. Oferecer o que sempre falha é o que a `034` proibiu."""
        return operacao == conducao.ORDENAR or any(
            indicador[operacao]["estado"] == conducao.FALTA
            and indicador[conducao.ORDENAR]["estado"] != conducao.FALTA
            for _, _, indicador in self.listas
        )

    def _antecipada(self, operacao):
        """O gesto que o comando aceita e a derivação manda esperar: a razão e a consequência."""
        razoes = dict.fromkeys(
            self._espera(operacao, celulas)
            for _, celulas, indicador in self.listas
            if indicador[operacao]["estado"] == conducao.FALTA
            and (
                operacao == conducao.ORDENAR
                or indicador[conducao.ORDENAR]["estado"] != conducao.FALTA
            )
        )
        return Acao(
            operacao,
            self._titulo(operacao, 0),
            self._botao(operacao, 0),
            razao=" ".join(_por_que_esperar(razao) for razao in razoes if razao),
            se_for_agora=SE_FOR_AGORA[operacao],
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
            conducao.ORDENAR: "a classificação",
            conducao.CORTAR: conceitos.nome_do_corte(self.avanca).removeprefix("Definir "),
            conducao.APURAR: "quem ocupa cada vaga",
            conducao.PUBLICAR: "a publicação do resultado",
        }[operacao]
        verbo = "Refazer" if operacao in (conducao.ORDENAR, conducao.PUBLICAR) else "Redefinir"
        return f"{verbo} {o_que}: {_juntos(rotulos)}"

    # --- o que vem depois, e com quem está -------------------------------------------------------

    def _depois(self, operacao):
        corta = self._se_aplica(conducao.CORTAR)
        define = conceitos.nome_do_corte(self.avanca).removeprefix("Definir ")
        if operacao == conducao.ORDENAR:
            passo = f" e a comissão define {define}" if corta else ""
            return f"Depois, quem publica divulga o resultado{passo}."
        if operacao == conducao.CORTAR:
            if self.avanca:
                onde = f"em {self.etapa}" if self.etapa else "na Etapa seguinte"
                return f"Depois, a comissão avalia quem avançou, {onde}."
            return "Depois, a comissão define quem ocupa cada vaga."
        if operacao == conducao.APURAR:
            return "Depois, a comissão convoca quem ocupa as vagas."
        return "Depois, o candidato lê o resultado, e corre o prazo de recurso que o Edital prevê."

    def _com_outros(self):
        """O que alguém pratica agora e não é desta pessoa, uma frase por papel (FR-17111)."""
        frases = []
        for operacao in conducao.OPERACOES:
            abertas = [
                rotulo
                for rotulo, celulas, _ in self.listas
                if celulas[operacao] is not None
                and celulas[operacao].situacao in a.A_PRATICAR
                and not self.atual.pode_praticar(celulas[operacao], self.perfil.perfil)
            ]
            if not abertas:
                continue
            quem = "quem publica resultados" if operacao == conducao.PUBLICAR else "a comissão"
            titulo = self._titulo(operacao, 0)
            quais = "" if len(abertas) == len(self.listas) else f" ({_juntos(abertas)})"
            frases.append(f"{titulo}{quais} está com {quem}.")
        return frases

    # --- a situação ------------------------------------------------------------------------------

    def _situacao(self, sorteia, da_vez):
        """Em que pé a classificação está, na primeira operação que não terminou (FR-17100)."""
        total = len(self.listas)
        feitas_em = "sorteadas" if sorteia else "classificadas"
        feita_em = "sorteada" if sorteia else "classificada"
        ordem = self._celulas(conducao.ORDENAR)
        refazer = [r for r, c in ordem if c.situacao == a.OBSOLETO or c.vigente_para_tras]
        if refazer:
            frase = f"{_maiuscula(_juntos(refazer))}: a classificação precisa ser refeita."
            # A razão vem com a ação; sem ação, aqui. Em três lugares, ela afogava o que fazer.
            espera = _unica(c.razao for _, c in ordem if c.vigente_para_tras)
            return frase, espera if espera else ("" if da_vez else MUDOU[conducao.ORDENAR])
        if not ordem:
            return "Ninguém concorre nesta classificação até agora.", ""
        faltam = [(r, c) for r, c in ordem if c.situacao != a.FEITO]
        if faltam and len(faltam) < total:
            # Parte das listas já tem a sua: o que importa é quais faltam, e por quê.
            verbo = "sortear" if sorteia else "classificar"
            razao = _unica(
                self._espera(conducao.ORDENAR, {conducao.ORDENAR: c})
                for _, c in faltam
                if c.situacao != a.PENDENTE
            )
            falta = f"Falta {verbo} {_juntos([r for r, _ in faltam])}."
            if da_vez and da_vez[0] != conducao.ORDENAR:
                # A frase acompanha a ação: falar de uma lista e mandar agir noutra confunde.
                feitas = [r for r, c in ordem if c.situacao == a.FEITO]
                ja = f"já está {feita_em}" if len(feitas) == 1 else f"já estão {feitas_em}"
                return f"{_maiuscula(_juntos(feitas))} {ja}.", f"{falta} {razao}".strip()
            return falta, razao
        if faltam:
            prontas = [r for r, c in faltam if c.situacao == a.PENDENTE]
            esperam = [(r, c) for r, c in faltam if c.situacao != a.PENDENTE]
            quem_espera = " ".join(
                f"{_maiuscula(_juntos(rotulos))}: {razao}."
                for razao, rotulos in _por_razao(
                    (r, self._espera(conducao.ORDENAR, {conducao.ORDENAR: c})) for r, c in esperam
                )
            )
            if not prontas:
                if len({c.razao for _, c in esperam}) == 1:
                    quem_espera = _por_que_esperar(
                        self._espera(conducao.ORDENAR, {conducao.ORDENAR: esperam[0][1]})
                    )
                acao = "sortear" if sorteia else "classificar"
                return f"Ainda não é hora de {acao}.", quem_espera
            if len(prontas) == total:
                frase = "A lista está pronta" if total == 1 else f"As {total} listas estão prontas"
                return f"{frase} para classificar.", ""
            verbo = "está pronta" if len(prontas) == 1 else "estão prontas"
            return f"{len(prontas)} de {total} listas {verbo} para classificar.", quem_espera
        todas = f"A lista está {feita_em}" if total == 1 else f"As {total} listas estão {feitas_em}"
        if self._falta_divulgar_antes():
            return (
                f"{todas}. Falta divulgar o resultado.",
                f"{_maiuscula(self.o_corte)} se define depois do prazo de recurso, que começa na "
                "divulgação.",
            )
        if da_vez[:1] == [conducao.PUBLICAR] and all(
            c.divulgado == a.NADA for _, c in self._celulas(conducao.PUBLICAR)
        ):
            return f"{todas}. Falta divulgar o resultado.", ""
        pronta = f"{todas}."
        cortadas = "Quem avança está definido." if self.avanca else "O limite da chamada está dito."
        for operacao, falta, feito in (
            (
                conducao.CORTAR,
                f"Falta definir {conceitos.nome_do_corte(self.avanca).removeprefix('Definir ')}.",
                cortadas,
            ),
            (conducao.APURAR, "Falta definir quem ocupa cada vaga.", "As vagas estão definidas."),
        ):
            celulas = self._celulas(operacao)
            if not celulas:
                continue
            abertas = [(r, c) for r, c in celulas if c.situacao != a.FEITO]
            if abertas:
                espera = _unica(
                    self._espera(operacao, celulas_)
                    for _, celulas_, _ in self.listas
                    if celulas_[operacao] is not None
                    and celulas_[operacao].situacao not in (a.FEITO, a.NAO_SE_APLICA)
                )
                return f"{pronta} {falta}", espera or self._do_resultado()
            pronta = feito
        return pronta, self._do_resultado()

    def _falta_divulgar_antes(self):
        """O corte só espera a divulgação: dizer que ele falta apontaria o passo errado."""
        cortes = self._celulas(conducao.CORTAR)
        return (
            bool(cortes)
            and all(corte.situacao == a.AGUARDA and corte.ate is None for _, corte in cortes)
            and any(c.divulgado == a.NADA for _, c in self._celulas(conducao.PUBLICAR))
        )

    def _do_resultado(self):
        celulas = self._celulas(conducao.PUBLICAR)
        ditos = [c.divulgado for _, c in celulas]
        if not ditos or all(d == a.NADA for d in ditos):
            return "O resultado ainda não foi divulgado." if ditos else ""
        if all(d == a.DEFINITIVO for d in ditos):
            return "O resultado definitivo está divulgado."
        if all(d == a.PRELIMINAR for d in ditos):
            return "O resultado preliminar está divulgado."
        divulgadas = sum(1 for d in ditos if d != a.NADA)
        if divulgadas < len(ditos):
            return f"O resultado foi divulgado em {divulgadas} de {len(ditos)} listas."
        return "O resultado está divulgado, definitivo em parte das listas."

    # --- a tabela --------------------------------------------------------------------------------

    def _celulas(self, operacao):
        return [
            (rotulo, celulas[operacao])
            for rotulo, celulas, _ in self.listas
            if celulas[operacao] is not None and celulas[operacao].situacao != a.NAO_SE_APLICA
        ]

    def _se_aplica(self, operacao):
        return bool(self._celulas(operacao))

    def _colunas(self, sorteia):
        nomes = {
            conducao.ORDENAR: "Sorteio" if sorteia else "Classificação",
            conducao.CORTAR: "Quem avança" if self.avanca else "Até onde se chama",
            conducao.APURAR: "Vagas",
            conducao.PUBLICAR: "Resultado",
        }
        return [
            (operacao, nome)
            for operacao, nome in nomes.items()
            if operacao == conducao.ORDENAR or self._se_aplica(operacao)
        ]

    def _na_tabela(self, operacao, celulas, indicador):
        """O texto da célula: feita, falta, espera o quê, ou precisa ser refeita (FR-17107)."""
        celula = celulas[operacao]
        situacao = celula.situacao if celula is not None else a.NAO_SE_APLICA
        detalhe = ""
        preliminar = celula is not None and celula.divulgado == a.PRELIMINAR
        if situacao == a.FEITO or (preliminar and situacao != a.OBSOLETO):
            texto = self._feita(operacao, indicador)
            if operacao != conducao.PUBLICAR:
                detalhe = indicador["nota"]
        elif situacao == a.OBSOLETO:
            texto = "Precisa ser refeita"
            if operacao == conducao.CORTAR:
                texto = "Precisa ser redefinido"
            elif operacao == conducao.APURAR:
                texto = "Precisam ser redefinidas"
        elif situacao == a.PENDENTE:
            texto = "Falta"
        elif situacao == a.IMPEDIDO:
            texto, detalhe = celula.rotulo, celula.razao
        elif situacao == a.NAO_SE_APLICA:
            texto, detalhe = "Não se aplica", indicador["nota"]
        elif celula.vigente_para_tras:
            texto, detalhe = (
                "Precisa ser refeita",
                _por_que_esperar(self._espera(operacao, celulas)),
            )
        else:
            # A espera curta vem junto da palavra; a frase do comando, embaixo.
            espera = self._espera(operacao, celulas)
            curta = espera[:1].islower() and len(espera) <= 60
            texto, detalhe = (f"Espera {espera}", "") if curta else ("Espera", espera)
            if espera.startswith("falta "):
                texto, detalhe = _maiuscula(espera), ""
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

    def _feita(self, operacao, indicador):
        if operacao == conducao.PUBLICAR:
            return _maiuscula(indicador["nota"] or "divulgado")
        quando = indicador.get("quando")
        nome = {conducao.CORTAR: "Definido", conducao.APURAR: "Definidas"}.get(operacao, "Feita")
        if operacao == conducao.ORDENAR and self.a_ordem == "o sorteio":
            nome = "Feito"
        return f"{nome} em {timezone.localtime(quando):%d/%m/%Y}" if quando else nome

    def _espera(self, operacao, celulas):
        """O que a célula espera, na língua da tela: a razão da derivação fala de ordem, corte e
        faixa (UX-5601). O que ela não traduz fica como o comando escreveu."""
        celula = celulas.get(operacao)
        if celula is None:
            return ""
        if operacao == conducao.CORTAR and celula.situacao == a.AGUARDA:
            if celula.ate:
                return f"o fim do prazo de recurso, em {timezone.localtime(celula.ate):%d/%m/%Y}"
            resultado = celulas.get(conducao.PUBLICAR)
            if resultado is not None and resultado.divulgado == a.NADA:
                return "a divulgação do resultado"
            return "a decisão dos recursos"
        if operacao == conducao.PUBLICAR and celula.situacao == a.DEPOIS and not celula.divulgado:
            return self.a_ordem
        if operacao != conducao.ORDENAR and celula.situacao == a.DEPOIS:
            ordem = celulas.get(conducao.ORDENAR)
            if ordem is not None and ordem.situacao != a.FEITO:
                return self.a_ordem
            corte = celulas.get(conducao.CORTAR)
            if (
                operacao == conducao.APURAR
                and corte is not None
                and corte.situacao not in (a.FEITO, a.NAO_SE_APLICA)
            ):
                return "a definição de quem avança" if self.avanca else self.o_corte
            if operacao == conducao.APURAR and "governada" in celula.razao:
                return f"o resultado de quem avançou, em {self.etapa or 'a Etapa seguinte'}"
        if celula.razao.startswith("a ordem lê "):
            return celula.razao.replace("a ordem lê ", "os resultados de ", 1).split(", que ")[0]
        if celula.razao == a.REINGRESSO_NO_CORTE:
            return "o resultado de quem voltou por recurso, e a classificação refeita"
        return celula.razao


# --- texto ---------------------------------------------------------------------------------------


def _nomes(perfil):
    """`{lista: nome}` como a pessoa o diz, sem "(linha geral do quadro)" e sem o código. Com duas
    Modalidades de mesmo nome, ninguém é encurtado: o código é o que as separa."""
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


def _por_que_esperar(razao):
    """A espera curta vira frase; a que o comando escreveu já é uma."""
    if not razao[:1].islower() or razao.startswith("falta ") or len(razao) > 90:
        return _frase(razao)
    return f"{'Faltam' if razao.startswith('os ') else 'Falta'} {razao}."


def _por_razao(pares):
    grupos = {}
    for rotulo, razao in pares:
        grupos.setdefault(razao, []).append(rotulo)
    return grupos.items()


def _unica(razoes):
    """A razão, quando é uma só: com várias, a tabela diz a de cada lista."""
    razoes = {razao for razao in razoes if razao}
    if len(razoes) != 1:
        return ""
    return _por_que_esperar(razoes.pop())


__all__ = ["Acao", "Agora", "ler"]
