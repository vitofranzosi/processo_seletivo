"""As providências do Edital, na ordem em que o nível 1 as mostra (127, FR-4080 a FR-4087).

**Puro.** Recebe as providências que `andamento.py` derivou das células em aberto e decide só duas
coisas de apresentação: quais viram uma linha só (D-016) e em que ordem aparecem (FR-4082). A
derivação não escolhe nada; a apresentação ordena, sempre do mesmo jeito (contrato §4).

**A forma é a do objeto de trabalho da `104`** (`trabalho.ObjetoDeTrabalho`), com os campos que o
contrato de derivação acrescenta: a situação, o responsável, se é da pessoa, a razão e o prazo.
"""

import re
from dataclasses import dataclass, field, replace
from datetime import datetime

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import conceitos

#: Quantas providências o nível 1 mostra antes de "Mais N" (o `MOSTRADOS` da `104`).
MOSTRADAS = 5

SUA, DE_OUTRO, EM_ESPERA = "sua", "de_outro", "em_espera"


@dataclass(frozen=True)
class Providencia:
    natureza: str
    chave: tuple
    onde: str
    ato: str
    situacao: str
    responsavel: str = ""
    sua: bool = False
    url: str = ""
    razao: str = ""
    nota: str = ""
    condicional: bool = False
    ate: datetime | None = None
    #: De onde vem `ate` (196, R-008): a da célula, uma de `andamento.FRASES_DA_ORIGEM`.
    origem: str = ""
    desde: datetime | None = None
    contagem: int | None = None
    #: O texto do papel quando ele não é um dos de `andamento.PAPEIS` (a Retificação diz o dela).
    papel: str = ""
    quem_resolve: str = ""
    pode_resolver: bool = False
    url_da_saida: str = ""
    marco_id: str = ""
    perfil_id: str = ""
    listas: tuple = ()
    lugar: str = ""
    #: A condução do marco, para onde vai a providência que junta listas de telas diferentes.
    url_do_marco: str = ""
    #: A espera é recomendação: o ato é aceito, e a tela diz por que esperar (133, FR-4542).
    recomendacao: bool = False
    #: O ato é aceito, e daria errado agora: *Atenção*, e não *Impedida* (`Celula.advertencia`).
    advertencia: bool = False
    #: A ordem de lista em que ninguém concorre (135, FR-4673): o dado, para a apresentação tratá-la
    #: sem ler a frase do ato.
    lista_vazia: bool = False
    #: O corte que alimenta uma Etapa: o ato é "Definir quem avança" (267).
    avanca: bool = False
    #: Os nomes de cada ato de uma espera juntada (U2): `ato` vira "ato; ato", e só a natureza da
    #: primeira fica. Sem eles, `nome` trocaria a linha inteira pelo nome do primeiro ato.
    nomes: tuple = ()
    #: `((aviso do resultado preliminar, (lista,)), …)`, quando o ato depende dele (291). **Só
    #: texto**: não entra na chave de nada, para que avisos diferentes não virem ações diferentes.
    ressalvas: tuple = ()

    @classmethod
    def da_celula(
        cls,
        celula,
        *,
        onde,
        sua,
        chave,
        pode=None,
        marco_id="",
        perfil_id="",
        lista=None,
        pode_resolver=False,
        url_da_saida="",
        url_do_marco="",
        lugar=None,
    ):
        rotulo = lista[1] if lista else ""
        # **O lugar vem dito, e não recortado de `onde`** (item 1 do code review): o nome do Perfil
        # pode ter " · " ("Oferta de Vagas … · Polo Vitória"), e o recorte o trocava pelo de outro.
        lugar = onde if lugar is None else lugar
        return cls(
            natureza=celula.natureza,
            chave=chave,
            onde=onde,
            ato=celula.ato or a.ROTULOS[celula.situacao],
            situacao=celula.situacao,
            responsavel=celula.responsavel,
            sua=sua,
            # **O link é de quem a tela aceita, e a marca, de quem responde** (196, R-002): o
            # Gestor num Processo com presidência ativa pode agir, e o ato não é dele.
            url=celula.url if (sua if pode is None else pode) else "",
            razao=celula.razao,
            nota=celula.nota,
            condicional=celula.condicional,
            ate=celula.ate,
            origem=celula.origem,
            contagem=celula.contagem,
            quem_resolve=celula.quem_resolve,
            pode_resolver=pode_resolver,
            url_da_saida=url_da_saida,
            marco_id=marco_id,
            perfil_id=perfil_id,
            listas=(rotulo,) if rotulo else (),
            lugar=lugar,
            url_do_marco=url_do_marco if sua else "",
            recomendacao=celula.recomendacao,
            advertencia=celula.advertencia,
            lista_vazia=celula.lista_vazia,
            avanca=celula.avanca,
            ressalvas=((celula.ressalva, (rotulo or lugar,)),),
        )

    @classmethod
    def do_objeto(cls, objeto, *, natureza, responsavel):
        """Um objeto de trabalho da `104`, que é sempre da pessoa: a `104` só emite os dela."""
        return cls(
            natureza=natureza,
            chave=objeto.chave,
            onde=objeto.titulo,
            ato=objeto.ato,
            situacao=a.PENDENTE,
            responsavel=responsavel,
            sua=True,
            url=objeto.url,
            desde=objeto.desde,
            lugar=objeto.titulo,
        )

    @property
    def avisos(self):
        """`[(aviso, [listas])]`, com as listas só quando o aviso não vale para todas (291)."""
        from processo_seletivo.interface import resultado_preliminar

        return resultado_preliminar.juntar(self.ressalvas)

    @property
    def grupo(self):
        if self.situacao in (a.AGUARDA, a.IMPEDIDO):
            return EM_ESPERA
        return SUA if self.sua else DE_OUTRO

    @property
    def texto_do_papel(self):
        if self.papel:
            return self.papel[:1].upper() + self.papel[1:]
        return a.PAPEIS.get(self.responsavel, "")

    @property
    def texto_de_quem_resolve(self):
        return a.PAPEIS.get(self.quem_resolve, "")

    @property
    def onde_por_extenso(self):
        """ "Cefor · Ampla concorrência e PPI" — o lugar e as listas que a providência cobre."""
        if not self.listas:
            return self.onde
        return f"{self.lugar} · {a._lista_de_nomes(self.listas)}"

    @property
    def nome(self):
        """O ato como a pessoa o lê: "Classificar a lista", e não "Emitir a ordem" (U2, B7).

        `ato` continua a frase da derivação — é com ela que `agrupar` junta e que o Centro escreve
        o "no GPS: …" —, e a tela mostra este. Um nome só, de `conceitos.ato_simples`, o mesmo do
        Centro: Minhas atividades dizia o termo do GPS onde o Centro dizia o nome simples.
        """
        if self.nomes:
            return "; ".join(self.nomes)
        return conceitos.ato_simples(self.natureza, self.ato, self.avanca)

    @property
    def ato_no_meio_da_frase(self):
        """O ato depois de "Quem publica resultado:", com a inicial minúscula."""
        return self.nome[:1].lower() + self.nome[1:]

    @property
    def rotulo(self):
        return a.ATENCAO if self.advertencia else a.ROTULOS[self.situacao]

    @property
    def classe(self):
        return "atencao" if self.advertencia else self.situacao

    @property
    def sinal(self):
        return a.SINAL_DA_ATENCAO if self.advertencia else a.SINAIS[self.situacao]


def agrupar(providencias):
    """Uma providência por ato, e não por célula (D-016, FR-4085).

    O mesmo ato, na mesma situação, do mesmo responsável e do mesmo marco, em várias listas, é uma
    coisa a fazer numa tela só. **Só junta o ato sem número**: "Emitir 1 comunicação" em duas listas
    não é "Emitir 1 comunicação" nas duas, e somar exigiria flexionar o texto de novo. As contagens
    ficam por lista.

    E o que **espera** pela mesma razão — o fim das inscrições, que segura a relação e a
    distribuição — vira uma linha só, com os atos juntos: a razão é uma, e repeti-la empurraria o
    resto para o "Mais N".

    **A lista vazia não se junta à lista com inscritos** (135, FR-4674): a chave a separa pelo
    dado, e não só pela frase do ato, que pode mudar. Duas vazias se juntam, no plural.
    """
    saida, por_chave = [], {}
    for item in providencias:
        if item.grupo == EM_ESPERA and item.razao:
            chave = ("espera", item.situacao, _primeira_frase(item.razao))
        elif not re.search(r"\d", item.ato):
            chave = (
                item.natureza,
                item.marco_id or item.chave,
                item.situacao,
                item.responsavel,
                item.ato,
                item.sua,
                item.lista_vazia,
            )
        else:
            chave = None
        if chave is None or chave not in por_chave:
            if chave is not None:
                por_chave[chave] = len(saida)
            saida.append(item)
            continue
        indice = por_chave[chave]
        saida[indice] = _juntar(saida[indice], item)
    return saida


#: O ato de duas ou mais listas vazias juntadas (135, FR-4674): a sucessora também, e não só a
#: primeira emissão — a revisão do PR #441 achou a sucessora no singular.
_PLURAL_DA_LISTA_VAZIA = {
    a.ATO_DA_ORDEM_VAZIA: a.ATO_DAS_ORDENS_VAZIAS,
    a.ATO_DA_SUCESSORA_VAZIA: a.ATO_DAS_SUCESSORAS_VAZIAS,
}


#: Os atos cuja tela mostra **uma lista por vez**, e que se praticam em todas na condução do marco.
#: Tirar a lista do endereço deles abria a ampla: com ela pronta e as cotas por fazer, o Centro
#: mandava à única lista sem nada a fazer, e de volta ao mesmo lugar (FR-4766, emendada). O sorteio
#: e a ocupação mostram todas as listas, e continuam indo à tela delas.
DE_TODAS_NA_CONDUCAO = (a.ORDEM, a.CORTE)


def _juntar(primeira, outra):
    if primeira.grupo == EM_ESPERA and (primeira.ato != outra.ato or primeira.lugar != outra.lugar):
        mais_cedo = min(
            (item for item in (primeira, outra) if item.ate),
            key=lambda item: item.ate,
            default=primeira,
        )
        atos = _unicos([*primeira.ato.split("; "), outra.ato])
        lugares = _unicos([*primeira.lugar.split("; "), outra.lugar])
        nomes = _unicos([*(primeira.nomes or (primeira.nome,)), outra.nome])
        return replace(
            primeira,
            ato="; ".join(atos),
            nomes=tuple(nomes),
            lugar="; ".join(lugares),
            onde="; ".join(lugares),
            listas=(),
            razao=_primeira_frase(primeira.razao),
            # A data mais cedo, **com a origem dela** (196, R-008): a junção não pode dar a uma data
            # a origem da outra.
            ate=mais_cedo.ate,
            origem=mais_cedo.origem,
        )
    # **Telas diferentes, um caminho comum** (item 15 da revisão): "Publicar o resultado — Ampla e
    # PPI" levava só à prévia da Ampla. Com destinos diferentes, vai para a condução do marco, onde
    # cada lista tem a sua célula; o sorteio e a convocação navegam entre listas pela mesma tela.
    # **A mesma tela é o caminho sem a lista e sem o fragmento** (139, FR-4766): cada lista leva ao
    # seu recorte, e comparar o endereço inteiro mandaria "Congelar — Ampla e PPP" para a condução
    # do marco. Juntadas, chegam à seção que reúne os recortes, e não ao primeiro deles.
    # **Pessoas convocadas de duas listas** (216, FR-12150): cada lista tem a sua tela, e a linha
    # leva à primeira, com a relação já aberta. Sem isso, "Registrar a renúncia à vaga" em duas
    # tinha dois endereços de pessoa, e caía na condução do marco.
    url = primeira.url
    if _de_convocadas(primeira.url) and _de_convocadas(outra.url):
        pass
    elif primeira.natureza in DE_TODAS_NA_CONDUCAO and outra.url != primeira.url:
        url = primeira.url_do_marco or primeira.url
    elif primeira.natureza == a.CONVOCACAO:
        # A convocação mostra uma lista por vez, e não tem tela de todas: vai à primeira que falta.
        pass
    elif outra.url and _sem_lista(outra.url) != _sem_lista(primeira.url):
        url = primeira.url_do_marco or primeira.url
    elif outra.url and outra.url != primeira.url:
        url = a.com_ancora(
            _sem_lista(primeira.url), a.ancora_comum(_ancora(primeira.url), _ancora(outra.url))
        )
    lugares = _unicos([*primeira.lugar.split("; "), outra.lugar])
    listas = tuple(_unicos([*primeira.listas, *outra.listas]))
    ressalvas = (*primeira.ressalvas, *outra.ressalvas)
    ato = primeira.ato
    if primeira.lista_vazia and len(listas) > 1:
        ato = _PLURAL_DA_LISTA_VAZIA.get(ato, ato)
    return replace(
        primeira,
        url=url,
        ato=ato,
        listas=listas,
        ressalvas=ressalvas,
        lugar="; ".join(lugares),
        onde=primeira.onde if len(lugares) == 1 else "; ".join(lugares),
    )


def _de_convocadas(url):
    """Se o endereço é o de uma relação do quadro, ou o da página de uma pessoa dela."""
    return re.search(r"/convocacao(/[0-9a-f-]{36})?\?(.*&)?(grupo|passo)=", url or "") is not None


def _sem_lista(url):
    return url.split("#", 1)[0].split("?", 1)[0]


def _ancora(url):
    return url.partition("#")[2]


def _primeira_frase(texto):
    """A razão até o primeiro ponto: "As inscrições ficam abertas até 10/11/2026 às 18:00"."""
    return (texto or "").split(". ", 1)[0]


def _unicos(itens):
    vistos, saida = set(), []
    for item in itens:
        if item and item not in vistos:
            vistos.add(item)
            saida.append(item)
    return saida


def ordenar(providencias):
    """A regra fixa do contrato §4 (FR-4082): as suas, as de outros papéis, as que esperam.

    As suas: primeiro as que têm prazo, pelo mais próximo; depois pela espera mais antiga; o resto,
    na ordem da derivação — a do Perfil e a da jornada, que é estável. As de outros papéis, por
    papel, para que a pessoa leia "quem publica resultado" uma vez. As que esperam, na ordem da
    derivação. Nada aqui sugere urgência que o sistema não sabe.

    **A condicional vem depois de toda necessária** (290, FR-19600): chamar o suplente da ampla
    aparecia antes dos titulares das reservadas, só porque a ampla é lida primeiro. É a separação
    que Minhas atividades já fazia ("Se for preciso").
    """
    indice = {id(item): n for n, item in enumerate(providencias)}
    suas = sorted(
        (p for p in providencias if p.grupo == SUA),
        key=lambda p: (
            p.condicional,
            p.ate is None,
            p.ate.timestamp() if p.ate else 0,
            p.desde is None,
            p.desde.timestamp() if p.desde else 0,
            indice[id(p)],
        ),
    )
    ordem_dos_papeis = {papel: n for n, papel in enumerate(a.ORDEM_DOS_PAPEIS)}
    outras = sorted(
        (p for p in providencias if p.grupo == DE_OUTRO),
        key=lambda p: (
            ordem_dos_papeis.get(p.responsavel, len(ordem_dos_papeis)),
            p.condicional,
            indice[id(p)],
        ),
    )
    espera = [p for p in providencias if p.grupo == EM_ESPERA]
    return suas + outras + espera


@dataclass
class Nivel1:
    """O que o cartão "O que fazer agora" desenha depois da publicação."""

    brutas: list
    itens: list = field(init=False)

    def __post_init__(self):
        self.itens = ordenar(agrupar(self.brutas))

    @property
    def total(self):
        return len(self.itens)

    @property
    def suas(self):
        return sum(1 for item in self.itens if item.grupo == SUA)

    @property
    def mostradas(self):
        return self.itens[:MOSTRADAS]

    @property
    def demais(self):
        return self.itens[MOSTRADAS:]

    def _do_grupo(self, itens, grupo):
        return [item for item in itens if item.grupo == grupo]

    @property
    def suas_mostradas(self):
        return self._do_grupo(self.mostradas, SUA)

    @property
    def de_outros_mostradas(self):
        return self._do_grupo(self.mostradas, DE_OUTRO)

    @property
    def em_espera_mostradas(self):
        return self._do_grupo(self.mostradas, EM_ESPERA)

    @property
    def suas_demais(self):
        return self._do_grupo(self.demais, SUA)

    @property
    def de_outros_demais(self):
        return self._do_grupo(self.demais, DE_OUTRO)

    @property
    def em_espera_demais(self):
        return self._do_grupo(self.demais, EM_ESPERA)

    def __bool__(self):
        return bool(self.itens)


def contagem(nivel):
    """ "2 providências em aberto · 1 é sua" — sem percentual e sem fase (FR-4080)."""
    total, suas = nivel.total, nivel.suas
    if not total:
        return ""
    em_aberto = f"{total} {'providência' if total == 1 else 'providências'} em aberto"
    if not suas:
        return f"{em_aberto} · nenhuma é sua"
    return f"{em_aberto} · {suas} {'é sua' if suas == 1 else 'são suas'}"


def porque_nada(andamento, edital):
    """O porquê de "Nada em aberto" (FR-4086): o que a derivação viu, e não uma frase genérica."""
    perfis = [p for p in andamento.perfis if not p.sem_inscricao]
    if not perfis:
        return "nenhum Perfil com marco recebeu inscrição"
    if edital.status == "ENCERRADO":
        return "o Edital está encerrado, e nenhum ato esperado ficou para trás"
    return "todo ato esperado das listas está feito, ou não se aplica a elas"


def frase_da_atencao(atencoes):
    """A "Atenção" das Etapas sem efeito, numa frase só (D-010, FR-4087)."""
    nomes = [atencao.etapa for atencao in atencoes]
    if not nomes:
        return ""
    if len(nomes) == 1:
        return f"{nomes[0]} {a.SEM_EFEITO_NO_GPS}."
    return (
        f"{a._lista_de_nomes(nomes)} estão declaradas no Edital, e nenhum ato do GPS depende do "
        "resultado delas."
    )
