"""Em que situação está cada pessoa para o setor: o que falta sair, o que já saiu e quem saiu (218).

**Uma leitura só, para quatro telas** (R-001 da `218`). A página do setor, a lista de Editais, a
atividade da pessoa designada e a passagem da `153` respondem a mesma pergunta — *o que ainda falta
exportar?* — e antes a respondiam em dois lugares. A contagem da atividade é a do grupo que ela
abre porque as duas saem daqui (SC-5925).

**Nada é gravado** (FR-12200). Tudo se lê do registro da exportação, que já diz quem esteve em cada
pacote e quais objetos saíram, e do desfecho vigente.

**O que falta se mede por documento, e não por versão da definição** (D-002 da `218`). A `153`
contava como disponibilizada quem esteve em qualquer pacote, porque comparar versões reabriria todo
mundo a cada definição nova. Comparar o que saiu com o que há a sair não reabre ninguém à toa: só
volta quem tem um documento que o setor ainda não tem.

**Pelo identificador, e não pelo hash** (R-002): muita gente envia o mesmo PDF como identidade e
como CPF, e pelo hash o CPF acrescentado depois passaria por já exportado.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from processo_seletivo.convocacao.application.selectors import desfecho_de
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.formalizacao.application import conjunto
from processo_seletivo.formalizacao.application.definir import perfis_do_edital

A_EXPORTAR = "a_exportar"
JA_EXPORTADAS = "ja_exportadas"
SEM_DOCUMENTO = "sem_documento"
DEIXARAM = "deixaram"
#: As das pessoas aptas, na ordem em que a página as oferece (FR-12210).
DAS_APTAS = (A_EXPORTAR, JA_EXPORTADAS, SEM_DOCUMENTO)
SITUACOES = (*DAS_APTAS, DEIXARAM)

#: Por quanto tempo quem deixou de ser apto continua nas atividades do setor (FR-12242, D-003). Não
#: é regra do certame: nada se grava, e sem prazo a linha não sairia nunca. A página não tem prazo.
DIAS_NAS_ATIVIDADES = 60

RENUNCIA = "renúncia à vaga, ainda sem registro da comissão"
NOVA_CONVOCACAO = "nova convocação, ainda sem resultado"


@dataclass(frozen=True)
class DocumentoQueFalta:
    """Um documento disponível que não saiu em pacote nenhum da pessoa (FR-12205)."""

    nome: str
    #: Quando a definição passou a trazê-lo, se foi depois do último pacote dela; `None` quando ele
    #: já estava definido e só depois ficou disponível.
    entrou_em: object = None
    #: O Requerimento que a pessoa enviou de novo depois de o anterior ter saído (221, FR-12335).
    atualizado: bool = False


@dataclass(frozen=True)
class Saida:
    """Quem esteve num pacote e não está apta agora (FR-12204).

    A `razao` é o rótulo do desfecho, e nunca o fundamento, que é da comissão e pode trazer dado
    pessoal.
    """

    inscricao_id: str
    protocolo: str
    nome: str
    perfil_id: str
    perfil_nome: str
    perfil_ordem: int
    razao: str
    em: object
    pacote_em: object
    #: O nome de quem o gerou, já legível, e não o identificador.
    autor_do_pacote: str
    outros_pacotes: int
    #: Só de quem tem nome social: o setor pode tê-la matriculado pelo civil (243, FR-14507).
    nome_civil: str = ""

    @property
    def em_aberto(self):
        """Chamada de novo e à espera de resultado: nada a desfazer ainda (218, FR-12208)."""
        return self.razao == NOVA_CONVOCACAO

    def recente(self, agora):
        return agora - self.em <= timedelta(days=DIAS_NAS_ATIVIDADES)


@dataclass
class Leitura:
    """As pessoas de um alcance, cada uma numa situação (FR-12200)."""

    edital: object
    definicao: object
    exportacoes: list
    pessoas: list
    #: `{inscricao_id: situação}` das aptas.
    situacoes: dict = field(default_factory=dict)
    #: `{inscricao_id: [DocumentoQueFalta]}` de quem voltou depois de um pacote.
    faltas: dict = field(default_factory=dict)
    saidas: list = field(default_factory=list)
    #: `[(protocolo, nome)]` de quem renunciou e espera o registro (208, FR-11236).
    renunciaram: list = field(default_factory=list)

    @property
    def ha_vinculo_a_rever(self):
        return any(not saida.em_aberto for saida in self.saidas)

    def das(self, situacao):
        return [p for p in self.pessoas if self.situacoes[p.inscricao_id] == situacao]

    def quantas(self, situacao):
        if situacao == DEIXARAM:
            return len(self.saidas)
        return sum(1 for atual in self.situacoes.values() if atual == situacao)

    def no_alcance(self, designacao):
        """A mesma leitura só com o que a designação cobre (FR-12206), sem consulta nova."""
        pessoas = [p for p in self.pessoas if designacao.cobre(p.perfil_id)]
        ids = {p.inscricao_id for p in pessoas}
        return Leitura(
            edital=self.edital,
            definicao=self.definicao,
            exportacoes=self.exportacoes,
            pessoas=pessoas,
            situacoes={i: s for i, s in self.situacoes.items() if i in ids},
            faltas={i: f for i, f in self.faltas.items() if i in ids},
            saidas=[s for s in self.saidas if designacao.cobre(s.perfil_id)],
        )


def _pacotes_por_pessoa(exportacoes):
    """`{inscricao_id: [exportação, …]}` das que a incluíram, da mais recente à mais antiga."""
    pacotes = defaultdict(list)
    for exportacao in exportacoes:
        for pessoa in exportacao.incluidas:
            pacotes[str(pessoa["inscricao"])].append(exportacao)
    return pacotes


def _objetos_que_sairam(exportacoes):
    sairam = defaultdict(set)
    for exportacao in exportacoes:
        for documento in exportacao.documentos:
            sairam[str(documento["inscricao"])].add((documento["origem"], str(documento["id"])))
    return sairam


def _que_faltam(pessoa, sairam):
    return [
        documento
        for documento in pessoa.incluiveis
        if (documento.origem, documento.objeto_id) not in sairam.get(pessoa.inscricao_id, ())
    ]


def _entrada_na_definicao(definicoes, do_pacote, requisito_id):
    """Quando o requisito entrou na definição depois da versão que o pacote aplicou, ou `None`."""
    posicao = next((n for n, d in enumerate(definicoes) if d.id == do_pacote), -1)
    if posicao >= 0 and requisito_id in {str(r) for r in definicoes[posicao].requisitos}:
        return None
    for definicao in definicoes[posicao + 1 :]:
        if requisito_id in {str(r) for r in definicao.requisitos}:
            return definicao.definido_em
    return None


def ler(edital, *, definicao, perfis=None, exportacoes=None, com_autores=True, com_saidas=True):
    """A `Leitura` do Edital no alcance de `perfis`, vazio ou `None` para todos.

    `com_autores` traz os nomes de quem exportou, que a página mostra e a contagem não usa;
    `com_saidas=False` poupa as consultas de quem deixou de ser apto, para quem só conta aptas.
    """
    if exportacoes is None and com_autores:
        exportacoes = conjunto.exportacoes_do_edital(edital)
    renunciaram = []
    pessoas = conjunto.aptos(
        edital,
        definicao=definicao,
        perfis=perfis,
        exportacoes=exportacoes,
        com_exportacoes=com_autores,
        de_fora=renunciaram,
    )
    if exportacoes is None:
        # Sem ninguém apto e sem perguntar por quem saiu, os pacotes não respondem nada: é o Edital
        # que ainda não chegou à formalização, e o Centro o lê a cada abertura.
        exportacoes = conjunto.exportacoes_do_edital(edital) if pessoas or com_saidas else []
    pacotes = _pacotes_por_pessoa(exportacoes)
    sairam = _objetos_que_sairam(exportacoes)
    situacoes, voltaram = {}, {}
    for pessoa in pessoas:
        faltam = _que_faltam(pessoa, sairam)
        esteve = pacotes.get(pessoa.inscricao_id)
        if faltam:
            situacoes[pessoa.inscricao_id] = A_EXPORTAR
            if esteve:
                voltaram[pessoa.inscricao_id] = faltam
        else:
            situacoes[pessoa.inscricao_id] = JA_EXPORTADAS if esteve else SEM_DOCUMENTO
    faltas = {}
    if voltaram:
        definicoes = list(edital.definicoes_da_formalizacao.order_by("definido_em", "id"))
        for inscricao_id, documentos in voltaram.items():
            do_pacote = pacotes[inscricao_id][0].definicao_id
            faltas[inscricao_id] = [
                DocumentoQueFalta(
                    documento.nome,
                    _entrada_na_definicao(definicoes, do_pacote, documento.requisito_id),
                    atualizado=documento.gerado
                    and any(origem == documento.origem for origem, _ in sairam[inscricao_id]),
                )
                for documento in documentos
            ]
    saidas = (
        _saidas(edital, pacotes, set(situacoes), perfis, com_autores=com_autores)
        if com_saidas
        else []
    )
    quem_saiu = {saida.protocolo for saida in saidas}
    return Leitura(
        edital=edital,
        definicao=definicao,
        exportacoes=exportacoes,
        pessoas=pessoas,
        situacoes=situacoes,
        faltas=faltas,
        saidas=saidas,
        # Quem já foi exportado está no aviso, que diz mais; a nota fica para os demais.
        renunciaram=[par for par in renunciaram if par[0] not in quem_saiu],
    )


def _saidas(edital, pacotes, aptas, perfis, *, com_autores):
    """Quem esteve em pacote e não está entre as aptas do alcance (FR-12204, R-003)."""
    ids = [inscricao_id for inscricao_id in pacotes if inscricao_id not in aptas]
    if not ids:
        return []
    from processo_seletivo.convocacao.application.renuncia import a_espera
    from processo_seletivo.seguranca.application.acessos import nomes_dos_autores

    chamadas = conjunto._chamadas_que_valem(
        list(
            Convocacao.objects.filter(edital=edital, inscricao_id__in=ids)
            .select_related("inscricao")
            .prefetch_related("desfechos")
        )
    )
    cobertos = {str(perfil) for perfil in perfis} if perfis else None
    chamadas = {
        inscricao_id: par
        for inscricao_id, par in chamadas.items()
        if cobertos is None or str(par[1].perfil_id) in cobertos
    }
    if not chamadas:
        return []
    renuncias = {str(i): r for i, r in a_espera(list(chamadas)).items()}
    perfis_do = {perfil.id: perfil for perfil in perfis_do_edital(edital)}
    autores = (
        nomes_dos_autores({pacotes[str(i)][0].exportado_por for i in chamadas})
        if com_autores
        else {}
    )
    saidas = []
    for inscricao_id, (raiz, vigente) in chamadas.items():
        chave = str(inscricao_id)
        desfecho = desfecho_de(vigente)
        if chave in renuncias:
            razao, em = RENUNCIA, renuncias[chave].confirmada_em
        elif desfecho is not None:
            razao, em = desfecho.get_especie_display(), desfecho.registrado_em
        else:
            razao, em = NOVA_CONVOCACAO, raiz.criado_em
        perfil = perfis_do.get(str(vigente.perfil_id))
        ultimo, *outros = pacotes[chave]
        saidas.append(
            Saida(
                inscricao_id=chave,
                protocolo=vigente.inscricao.protocolo or chave,
                nome=vigente.inscricao.nome,
                perfil_id=str(vigente.perfil_id),
                perfil_nome=perfil.nome if perfil else "Perfil",
                perfil_ordem=perfil.ordem if perfil else 0,
                razao=razao[:1].lower() + razao[1:],
                em=em,
                pacote_em=ultimo.exportado_em,
                autor_do_pacote=autores.get(ultimo.exportado_por, ultimo.exportado_por),
                outros_pacotes=len(outros),
                nome_civil=vigente.inscricao.nome_civil if vigente.inscricao.nome_social else "",
            )
        )
    # A mais recente primeiro: é a que o setor ainda não sabe.
    return sorted(saidas, key=lambda s: (s.em, s.protocolo), reverse=True)


__all__ = [
    "A_EXPORTAR",
    "DAS_APTAS",
    "DEIXARAM",
    "DIAS_NAS_ATIVIDADES",
    "JA_EXPORTADAS",
    "SEM_DOCUMENTO",
    "SITUACOES",
    "DocumentoQueFalta",
    "Leitura",
    "Saida",
    "ler",
]
