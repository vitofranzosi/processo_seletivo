"""Do arquivo lido ao rascunho do Edital: a tradução e as decisões da conferência (183).

Recebe o documento que `leitura.ler` aceitou e as decisões que a pessoa deu na conferência, e
devolve
o *payload* na forma que `replace_draft` recebe — chaves do rascunho, `datetime` com fuso,
`Decimal` —, com o relatório do que não entra, do que o GPS derivou, do que a pessoa decidiu e do
que a conferência precisa avisar. Não toca o banco.

**Ausente nunca vira negativa** (D-007). Onde o domínio exige um valor que o arquivo declara ausente
ou incerto, a tradução **pede uma decisão** e não completa nada: hora de Evento, tipo de cadastro de
reserva, caráter e forma da Etapa, data do fundamento da Regra Normativa. Onde o domínio não exige,
o objeto fica **não importado** e listado — nunca aproximado: o documento condicional não vira
obrigatório para todos, o percentual desconhecido não vira "sem reserva".

**O modo provisório** existe para a conferência mostrar, antes das decisões, o que o domínio diria
do resto. Ele preenche as decisões em aberto com valores neutros que **não** entram no relatório, e
a importação definitiva o recusa (`application/importacao.py`).

**As únicas derivações** são as de FR-8527: código de Perfil, tipo de Evento, chave de documento e a
retirada da numeração digitada no começo dos parágrafos (D-011).
"""

import hashlib
import json
import re
import unicodedata
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

# A numeração digitada é a que o domínio reconhece, e só ela: "6.1 ", "11.2. ", "7.1.3 - " no
# começo do parágrafo, que é Impede na publicação (`typed_numbering_conflict`). A primeira versão
# tinha regra própria, que aceitava número solto — e "10 vagas são reservadas" perdia o "10",
# "2027" virava "27". Retirar mais do que o domínio recusa é alterar o texto normativo.
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.editais.domain.numeracao_digitada import numero_de_subitem

# A zona institucional, a mesma de `shared/tempo.py`. Repetida aqui porque este módulo é puro e não
# importa Django; o teste `test_traducao.py` prende as duas iguais.
ZONA = ZoneInfo("America/Sao_Paulo")
# `editais/domain/documentos.py:108`: a condição de exigência tem até 300 caracteres.
LIMITE_DA_CONDICAO = 300

RESERVA = {"nenhum": "NONE", "limitado": "LIMITED", "ilimitado": "UNLIMITED"}
NOME_DA_RESERVA = {"nenhum": "Não há", "limitado": "Limitado", "ilimitado": "Ilimitado"}
MOMENTO = {"inscricao": "AT_ENROLLMENT", "convocacao": "AT_CALL"}
FORMA = {"pontuada": "PONTUADA", "decisoria": "DECISORIA"}
SIM_NAO = {"sim": True, "nao": False}

HORA = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
DATA = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")

# Os valores neutros do modo provisório. Nunca gravados: a importação definitiva o recusa.
PROVISORIO = {
    "hora": "00:00",
    "reserva": "nenhum",
    "eliminatoria": "nao",
    "classificatoria": "nao",
    "forma": "pontuada",
}


@dataclass(frozen=True)
class DecisaoPedida:
    """Um valor que o domínio exige, que o arquivo não traz, e que a pessoa decide."""

    chave: str
    tipo: str  # hora · omitir · reserva · eliminatoria · classificatoria · forma · fundamento
    ref: str
    rotulo: str
    pergunta: str
    contexto: str = ""
    origem: dict | None = None
    opcoes: tuple = ()
    obrigatoria: bool = True


@dataclass
class Traducao:
    payload: dict
    teto: int | None
    pedidas: list[DecisaoPedida]
    pendentes: list[DecisaoPedida]
    decisoes: list[dict]
    nao_importados: list[dict]
    derivados: list[dict]
    avisos: list[dict]
    bloqueios: list[dict]
    origens: dict
    mapa: dict
    resumo: dict
    provisoria: bool = False
    extensoes: list[str] = field(default_factory=list)
    # A regra de validade do processo seletivo (187, FR-8948): só a regra, no formato publicado.
    validade: dict | None = None


def resumo_das_decisoes(decisoes: dict) -> str:
    """O resumo canônico das decisões dadas — o que a assinatura da confirmação vincula."""
    canonico = json.dumps(
        {chave: valor for chave, valor in sorted(decisoes.items()) if valor not in (None, "")},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def _estado(valor):
    return valor.get("estado") if isinstance(valor, dict) else None


def _slug(texto, limite=100):
    base = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "-", base).strip("-").lower()
    return (base or "documento")[:limite]


def _comparavel(texto):
    """O título sem diferença de caixa, de espaço nem de composição Unicode."""
    return " ".join(unicodedata.normalize("NFC", texto).split()).casefold()


def _data_legivel(texto):
    return date.fromisoformat(texto).strftime("%d/%m/%Y")


def _origem(objeto):
    origem = objeto.get("origem")
    return dict(origem) if isinstance(origem, dict) else None


class _Tradutor:
    def __init__(self, documento, decisoes, *, provisorio, nova, destino):
        self.documento = documento
        self.decisoes = {k: v for k, v in (decisoes or {}).items() if v not in (None, "")}
        self.brutas = dict(decisoes or {})
        self.provisorio = provisorio
        self.nova = nova
        self.destino = destino or {}
        self.mapa = {}
        self.origens = {}
        self.pedidas = []
        self.pendentes = []
        self.aplicadas = []
        self.nao_importados = []
        self.derivados = []
        self.avisos = []
        self.bloqueios = []

    # ---- identidades e relatório ----------------------------------------------------------------

    def id_de(self, ref, tipo=None, rotulo="", origem=None):
        if ref not in self.mapa:
            self.mapa[ref] = str(self.nova())
        if tipo and origem:
            self.origens[self.mapa[ref]] = {"tipo": tipo, "ref": ref, "rotulo": rotulo, **origem}
        return self.mapa[ref]

    def nao_importar(self, tipo, ref, rotulo, motivo, texto, origem=None):
        self.nao_importados.append(
            {
                "tipo": tipo,
                "ref": ref,
                "rotulo": rotulo,
                "motivo": motivo,
                "texto": texto,
                **({"origem": origem} if origem else {}),
            }
        )

    def derivar(self, tipo, ref, campo, valor, motivo):
        self.derivados.append(
            {"tipo": tipo, "ref": ref, "campo": campo, "valor": valor, "motivo": motivo}
        )

    def avisar(self, codigo, texto):
        self.avisos.append({"codigo": codigo, "texto": texto})

    def bloquear(self, ref, rotulo, texto):
        self.bloqueios.append({"ref": ref, "rotulo": rotulo, "texto": texto})

    def decidir(self, pedida: DecisaoPedida):
        """A resposta dada, a provisória, ou None — e registra a pedida e a pendente."""
        self.pedidas.append(pedida)
        valor = self.decisoes.get(pedida.chave)
        if valor is not None and self._valido(pedida, valor):
            partes = pedida.chave.split(":")
            campo = partes[0] if len(partes) == 2 else f"{partes[0]}_{partes[2]}"
            self.aplicadas.append(
                {
                    "tipo": pedida.tipo,
                    "ref": pedida.ref,
                    "rotulo": pedida.rotulo,
                    "campo": campo,
                    "valor": valor,
                    **({"origem": pedida.origem} if pedida.origem else {}),
                }
            )
            return valor
        if pedida.obrigatoria:
            self.pendentes.append(pedida)
            if self.provisorio:
                return PROVISORIO.get(pedida.tipo)
        return None

    @staticmethod
    def _valido(pedida, valor):
        if pedida.tipo == "hora":
            return bool(HORA.match(valor))
        if pedida.tipo == "fundamento":
            if not DATA.match(valor):
                return False
            try:
                date.fromisoformat(valor)
            except ValueError:
                return False
            return True
        if pedida.opcoes:
            return valor in pedida.opcoes
        return True

    # ---- coleções --------------------------------------------------------------------------------

    def perfis(self):
        profiles = []
        # Os códigos que o arquivo escreve, todos, antes de derivar algum: derivar contra os já
        # vistos deixava "P01" derivado colidir com um "P01" escrito mais adiante, e a recusa
        # nomeava um código que ninguém escreveu (revisão do PR 593).
        codigos = {p["codigo"] for p in self.documento["perfis"] if p.get("codigo")}
        self.codigos_de_modalidade = set()
        for indice, perfil in enumerate(self.documento["perfis"], start=1):
            ref, nome = perfil["ref"], perfil["nome"]
            pid = self.id_de(ref, "perfil", nome, _origem(perfil))
            codigo = perfil.get("codigo")
            if not codigo:
                codigo = f"P{indice:02d}"
                while codigo in codigos:
                    codigo = f"{codigo}-{indice}"
                self.derivar(
                    "perfil",
                    ref,
                    "codigo",
                    codigo,
                    "o edital não dá código ao Perfil; derivado da posição",
                )
                codigos.add(codigo)

            vagas = perfil["vagas_imediatas"]
            if _estado(vagas) == "incerto":
                self.bloquear(
                    ref,
                    nome,
                    "as vagas imediatas estão incertas no arquivo: "
                    f"{vagas['motivo']} Corrija o arquivo e envie de novo.",
                )
                vagas = 0

            reserva = perfil["cadastro_de_reserva"]
            if _estado(reserva) in ("ausente", "incerto"):
                contexto = (
                    reserva["motivo"]
                    if _estado(reserva) == "incerto"
                    else "O edital não declara se há cadastro de reserva."
                )
                origem = (reserva.get("evidencias") or [None])[0] or _origem(perfil)
                tipo_reserva = self.decidir(
                    DecisaoPedida(
                        chave=f"reserva:{ref}",
                        tipo="reserva",
                        ref=ref,
                        rotulo=nome,
                        pergunta=f"Cadastro de reserva de «{nome}»",
                        contexto=contexto,
                        origem=origem,
                        opcoes=tuple(RESERVA),
                    )
                )
            else:
                tipo_reserva = reserva["tipo"]
                if reserva.get("limite_declarado_no_edital") is not None:
                    self.avisar(
                        "limite_do_cadastro_declarado",
                        f"O edital limita o cadastro de reserva de «{nome}» a "
                        f"{reserva['limite_declarado_no_edital']}; no GPS o número vem do corte do "
                        "marco que convoca, na Classificação.",
                    )

            modalidades, ampla_id = self.modalidades(perfil)
            payload = {
                "id": pid,
                "code": codigo,
                "name": nome,
                "description": perfil.get("descricao", ""),
                "requirements": list(perfil.get("requisitos") or []),
                "immediateVacancies": vagas,
                "reserveType": RESERVA.get(tipo_reserva or "", "NONE"),
                "reserveLimit": None,
                "locality": perfil.get("localidade", ""),
                "duties": perfil.get("atribuicoes", ""),
                "workload": perfil.get("carga_horaria", ""),
                "compensation": perfil.get("remuneracao", ""),
                "competitionModalities": modalidades,
                "classificationMilestones": [],
                "declaredFacts": [],
                "generalCompetitionModalityId": ampla_id,
            }
            quadro = perfil.get("quadro_de_vagas")
            if quadro:
                payload["vacancyTable"] = self.quadro(perfil, quadro, vagas)
            profiles.append(payload)
        return profiles

    def modalidades(self, perfil):
        itens, ampla_id = [], None
        for modalidade in perfil.get("modalidades") or []:
            ref = modalidade["ref"]
            rotulo = f"{modalidade['nome']} ({perfil['nome']})"
            mid = self.id_de(ref, "modalidade", rotulo, _origem(modalidade))
            self.codigos_de_modalidade.add(modalidade["codigo"])
            item = {"id": mid, "code": modalidade["codigo"], "name": modalidade["nome"]}
            if modalidade.get("ampla_concorrencia"):
                ampla_id = mid
            regra = modalidade.get("regra_normativa")
            if regra:
                regra_traduzida = self.regra(ref, rotulo, regra, modalidade)
                if regra_traduzida:
                    item["normativeRule"] = regra_traduzida
            itens.append(item)
        return itens, ampla_id

    def regra(self, ref, rotulo, regra, modalidade):
        percentual = regra["percentual"]
        estado = _estado(percentual)
        if estado in ("ausente", "incerto"):
            self.nao_importar(
                "regra_normativa",
                ref,
                rotulo,
                "percentual_nao_declarado",
                f"O percentual da reserva de «{rotulo}» não está declarado com segurança no "
                f"arquivo; fundamento «{regra['fundamento']}». Informe a Regra Normativa na etapa "
                "Perfis.",
                _origem(modalidade),
            )
            return None
        data = regra.get("data_do_fundamento")
        if not data:
            data = self.decidir(
                DecisaoPedida(
                    chave=f"fundamento:{ref}",
                    tipo="fundamento",
                    ref=ref,
                    rotulo=rotulo,
                    pergunta=f"Data do fundamento de «{rotulo}»",
                    contexto=(
                        f"«{regra['fundamento']}» — o GPS exige a data da norma, e o edital não "
                        "a diz."
                    ),
                    origem=_origem(modalidade),
                    obrigatoria=False,
                )
            )
            if not data:
                self.nao_importar(
                    "regra_normativa",
                    ref,
                    rotulo,
                    "data_do_fundamento_nao_informada",
                    f"A Regra Normativa de «{rotulo}» ({regra['fundamento']}) não entra sem a data "
                    "do fundamento. Informe-a aqui, nas decisões, ou depois, na etapa Perfis.",
                    _origem(modalidade),
                )
                return None
        traduzida = {
            "id": self.id_de(f"{ref}#regra"),
            "foundation": regra["fundamento"],
            "version": data,
        }
        if estado is None:
            traduzida["percentage"] = Decimal(percentual)
        return traduzida

    def quadro(self, perfil, quadro, vagas):
        ref, nome = perfil["ref"], perfil["nome"]
        ampla = quadro["ampla"]
        incertas = _estado(ampla) == "incerto" or any(
            _estado(linha["vagas"]) == "incerto" for linha in quadro["reservadas"]
        )
        if incertas:
            self.bloquear(
                ref,
                nome,
                "há quantidade incerta no quadro de vagas. Corrija o arquivo e envie de novo.",
            )
            return []
        linhas = [
            {"id": self.id_de(f"{ref}#geral"), "modalityId": None, "immediateVacancies": ampla}
        ]
        for linha in quadro["reservadas"]:
            linhas.append(
                {
                    "id": self.id_de(f"{ref}#{linha['modalidade']}"),
                    "modalityId": self.mapa[linha["modalidade"]],
                    "immediateVacancies": linha["vagas"],
                }
            )
        soma = sum(linha["immediateVacancies"] for linha in linhas)
        if isinstance(vagas, int) and soma != vagas:
            self.avisar(
                "quadro_nao_fecha",
                f"O quadro de «{nome}» soma {soma} e o Perfil declara {vagas} vagas imediatas.",
            )
        return linhas

    def instante(self, evento, papel):
        """`datetime`, `"incerto"` ou `"omitido"`."""
        valor = evento.get(papel)
        if valor is None:
            return None
        if _estado(valor) == "incerto":
            return "incerto"
        hora = valor["hora"]
        if not isinstance(hora, str):
            nome = "início" if papel == "inicio" else "término"
            hora = self.decidir(
                DecisaoPedida(
                    chave=f"hora:{evento['ref']}:{papel}",
                    tipo="hora",
                    ref=evento["ref"],
                    rotulo=evento["descricao"],
                    pergunta=f"Hora do {nome} de «{evento['descricao']}»",
                    contexto=_data_legivel(valor["data"]),
                    origem=_origem(evento),
                )
            )
            if hora is None:
                return "pendente"
        h, m = (int(parte) for parte in hora.split(":"))
        return datetime.combine(date.fromisoformat(valor["data"]), time(h, m), tzinfo=ZONA)

    def cronograma(self):
        schedule = []
        for evento in self.documento.get("cronograma") or []:
            ref, descricao = evento["ref"], evento["descricao"]
            sem_hora = any(
                isinstance(evento.get(papel), dict)
                and "hora" in evento[papel]
                and not isinstance(evento[papel]["hora"], str)
                for papel in ("inicio", "fim")
            )
            if sem_hora:
                omitir = self.decisoes.get(f"omitir:{ref}") == "sim"
                self.pedidas.append(
                    DecisaoPedida(
                        chave=f"omitir:{ref}",
                        tipo="omitir",
                        ref=ref,
                        rotulo=descricao,
                        pergunta=f"Não importar «{descricao}»",
                        origem=_origem(evento),
                        opcoes=("sim",),
                        obrigatoria=False,
                    )
                )
                if omitir:
                    self.aplicadas.append(
                        {
                            "tipo": "omitir",
                            "ref": ref,
                            "rotulo": descricao,
                            "campo": "omitir",
                            "valor": "sim",
                        }
                    )
                    self.nao_importar(
                        "evento",
                        ref,
                        descricao,
                        "evento_nao_importado_por_decisao",
                        f"«{descricao}» ficou de fora por decisão na conferência: "
                        "o edital não diz a hora.",
                        _origem(evento),
                    )
                    continue
            inicio = self.instante(evento, "inicio")
            fim = self.instante(evento, "fim")
            if "incerto" in (inicio, fim):
                self.nao_importar(
                    "evento",
                    ref,
                    descricao,
                    "instante_incerto",
                    f"A data de «{descricao}» está incerta no arquivo.",
                    _origem(evento),
                )
                continue
            if "pendente" in (inicio, fim):
                continue
            tipo = evento.get("tipo")
            if not tipo:
                tipo = "EVENTO"
                self.derivar("evento", ref, "tipo", tipo, "o arquivo não classifica o Evento")
            schedule.append(
                {
                    "id": self.id_de(ref, "evento", descricao, _origem(evento)),
                    "type": tipo[:100],
                    "description": descricao,
                    "startAt": inicio,
                    "endAt": fim,
                    "order": len(schedule) + 1,
                    "isRegistrationPeriod": bool(evento["periodo_de_inscricao"]),
                    "location": evento.get("local", ""),
                    "shownInPdf": True,
                }
            )
        self.eventos_importados = {item["id"] for item in schedule}
        return schedule

    def documentos(self):
        requisitos, chaves = [], set()
        for ordem, exigido in enumerate(self.documento.get("documentos") or [], start=1):
            ref, nome = exigido["ref"], exigido["nome"]
            origem = _origem(exigido)
            if _estado(exigido["obrigatorio"]) == "incerto":
                self.nao_importar(
                    "documento",
                    ref,
                    nome,
                    "obrigatoriedade_incerta",
                    f"Não se sabe se «{nome}» é obrigatório: {exigido['obrigatorio']['motivo']}",
                    origem,
                )
                continue
            momento = MOMENTO[exigido["momento"]]
            condicao = (exigido.get("condicao") or "").strip()
            if condicao and not (
                momento == "AT_CALL"
                and exigido["obrigatorio"]
                and len(condicao) <= LIMITE_DA_CONDICAO
            ):
                self.nao_importar(
                    "documento",
                    ref,
                    nome,
                    "condicao_nao_representavel",
                    f"«{nome}» é exigido só «{condicao}», e o GPS só admite condição no documento "
                    "obrigatório da convocação. Configure-o à mão na etapa Inscrição.",
                    origem,
                )
                continue
            codigo = exigido.get("codigo_da_modalidade")
            if codigo and codigo not in self.codigos_de_modalidade:
                self.nao_importar(
                    "documento",
                    ref,
                    nome,
                    "codigo_de_modalidade_inexistente",
                    f"«{nome}» vale para a Modalidade «{codigo}», que nenhum Perfil do arquivo "
                    "tem.",
                    origem,
                )
                continue
            chave = base = _slug(nome)
            contador = 2
            while chave in chaves:
                chave = f"{base[:96]}-{contador}"
                contador += 1
            chaves.add(chave)
            perfil = exigido.get("perfil")
            requisitos.append(
                {
                    "id": self.id_de(ref, "documento", nome, origem),
                    "key": chave,
                    "name": nome,
                    "instructions": exigido.get("instrucoes", ""),
                    "required": exigido["obrigatorio"],
                    "order": ordem,
                    "profileId": self.mapa.get(perfil) if perfil else None,
                    "modalityId": None,
                    "modalityCode": codigo or None,
                    "attachmentId": None,
                    "moment": momento,
                    "reusesRequirementId": None,
                    "requiredWhen": condicao,
                    "identityEvidenceKind": "",
                }
            )
        self.documentos_importados = {item["id"] for item in requisitos}
        return requisitos

    def etapas(self):
        stages = []
        for etapa in self.documento.get("etapas") or []:
            ref, nome = etapa["ref"], etapa["nome"]
            origem = _origem(etapa)
            forma = self.valor_da_etapa(etapa, "forma", "pontuada/decisória", tuple(FORMA))
            eliminatoria = self.valor_da_etapa(
                etapa, "eliminatoria", "eliminatória", tuple(SIM_NAO)
            )
            classificatoria = self.valor_da_etapa(
                etapa, "classificatoria", "classificatória", tuple(SIM_NAO)
            )
            evento = etapa.get("evento")
            evento_id = self.mapa.get(evento) if evento else None
            if evento and evento_id not in self.eventos_importados:
                self.nao_importar(
                    "etapa",
                    ref,
                    nome,
                    "referencia_a_nao_importado",
                    f"A Etapa «{nome}» entrou sem o Evento do cronograma, que não foi importado.",
                    origem,
                )
                evento_id = None
            criterios = self.criterios(etapa)
            rotulos = etapa.get("rotulos") or {}
            stages.append(
                {
                    "id": self.id_de(ref, "etapa", nome, origem),
                    "name": nome,
                    "order": etapa["ordem"],
                    "weight": Decimal(etapa["peso"]) if etapa.get("peso") else None,
                    "eliminatory": bool(SIM_NAO.get(eliminatoria, False)),
                    "classificatory": bool(SIM_NAO.get(classificatoria, False)),
                    "minimumScore": Decimal(etapa["nota_minima"])
                    if etapa.get("nota_minima")
                    else None,
                    "maximumScore": Decimal(etapa["nota_maxima"])
                    if etapa.get("nota_maxima")
                    else None,
                    "forma": FORMA.get(forma, "PONTUADA"),
                    "rotuloFavoravel": rotulos.get("favoravel", ""),
                    "rotuloDesfavoravel": rotulos.get("desfavoravel", ""),
                    "scheduleEventId": evento_id,
                    "evaluationsPerRegistration": None,
                    "modalityCodes": None,
                    "unfavorableOutcomeEffect": None,
                    "absenceEffect": None,
                    "deliberationRule": None,
                    "videoOption": False,
                    "criteria": criterios,
                }
            )
        return stages

    def valor_da_etapa(self, etapa, campo, nome_do_campo, opcoes):
        valor = etapa[campo]
        if isinstance(valor, bool):
            return "sim" if valor else "nao"
        if isinstance(valor, str):
            return valor
        contexto = (
            valor["motivo"]
            if _estado(valor) == "incerto"
            else f"O edital não diz se a Etapa é {nome_do_campo}."
        )
        tipo = "forma" if campo == "forma" else campo
        return self.decidir(
            DecisaoPedida(
                chave=f"{campo}:{etapa['ref']}",
                tipo=tipo,
                ref=etapa["ref"],
                rotulo=etapa["nome"],
                pergunta=(
                    f"Forma de «{etapa['nome']}»"
                    if campo == "forma"
                    else f"«{etapa['nome']}» é {nome_do_campo}?"
                ),
                contexto=contexto,
                origem=_origem(etapa),
                opcoes=opcoes,
            )
        )

    def criterios(self, etapa):
        itens = etapa.get("criterios") or []
        incertos = [c for c in itens if _estado(c["pontuacao_maxima"]) == "incerto"]
        if incertos:
            self.nao_importar(
                "etapa",
                etapa["ref"],
                etapa["nome"],
                "barema_com_pontuacao_incerta",
                f"O barema de «{etapa['nome']}» não entrou: a pontuação de «{incertos[0]['nome']}» "
                "está incerta no arquivo. Configure-o na etapa Etapas.",
                _origem(etapa),
            )
            return []
        criterios = []
        for criterio in itens:
            documento = criterio.get("documento")
            documento_id = self.mapa.get(documento) if documento else None
            if documento and documento_id not in self.documentos_importados:
                self.nao_importar(
                    "criterio",
                    criterio["ref"],
                    criterio["nome"],
                    "referencia_a_nao_importado",
                    f"O critério «{criterio['nome']}» entrou sem o documento "
                    "comprobatório, que não foi importado.",
                    _origem(criterio),
                )
                documento_id = None
            criterios.append(
                {
                    "id": self.id_de(
                        criterio["ref"], "criterio", criterio["nome"], _origem(criterio)
                    ),
                    "name": criterio["nome"],
                    "description": criterio.get("descricao", ""),
                    "maximumScore": Decimal(criterio["pontuacao_maxima"]),
                    "pointsPerUnit": (
                        Decimal(criterio["pontos_por_unidade"])
                        if criterio.get("pontos_por_unidade")
                        else None
                    ),
                    "unitLabel": criterio.get("unidade", ""),
                    "documentRequirementId": documento_id,
                }
            )
        return criterios

    def secoes(self):
        textos, retirados = {}, 0
        for secao in self.documento.get("secoes") or []:
            paragrafos = []
            for paragrafo in re.split(r"\n", secao["texto"].strip()):
                numero = numero_de_subitem(paragrafo)
                limpo = paragrafo if numero is None else numero.resto
                retirados += numero is not None
                if limpo.strip():
                    paragrafos.append(limpo.strip())
            textos.setdefault(secao["chave"], []).append("\n\n".join(paragrafos))
        if retirados:
            self.derivar(
                "secao",
                "",
                "texto",
                str(retirados),
                "numeração digitada retirada do começo dos parágrafos; o GPS numera as seções",
            )
        return [{"key": chave, "content": "\n\n".join(partes)} for chave, partes in textos.items()]

    def teto(self):
        limite = self.documento.get("limite_de_inscricoes_por_candidato")
        if isinstance(limite, dict) and "valor" in limite:
            return limite["valor"]
        if _estado(limite) == "incerto":
            self.nao_importar(
                "limite",
                "",
                "Limite de inscrições por candidato",
                "limite_incerto",
                f"O limite de inscrições está incerto no arquivo: {limite['motivo']}",
            )
        return None

    def validade(self):
        """A regra de validade (187, FR-8948). Nunca cria início nem prorrogação: são atos da
        execução, praticados depois da publicação."""
        declarada = self.documento.get("validade")
        if isinstance(declarada, dict) and "marco" in declarada:
            regra = regra_da_validade.montar(
                marco={
                    "resultado_final": regra_da_validade.RESULTADO_FINAL,
                    "homologacao_do_resultado_final": (
                        regra_da_validade.HOMOLOGACAO_DO_RESULTADO_FINAL
                    ),
                }[declarada["marco"]],
                quantidade=declarada["prazo"],
                unidade={"meses": regra_da_validade.MESES, "anos": regra_da_validade.ANOS}[
                    declarada["unidade"]
                ],
                prorrogacao={
                    "nao_prevista": regra_da_validade.NAO_PREVISTA,
                    "uma_unica_vez": regra_da_validade.UMA_UNICA_VEZ,
                    "vezes_nao_declaradas": regra_da_validade.VEZES_NAO_DECLARADAS,
                }[declarada["prorrogacao"]],
            )
            # **A regra da composição, e não só o esquema** (code review de 15/12). O esquema limita
            # o prazo a 120 sem olhar a unidade; a regra limita a 10 anos. Gravar o que a composição
            # recusaria deixaria no rascunho uma validade sem cláusula, acusada só na publicação.
            achados = regra_da_validade.problemas(regra)
            if achados:
                self.nao_importar(
                    "validade",
                    "",
                    "Validade do processo seletivo",
                    "validade_invalida",
                    f"A validade do arquivo não foi importada: {achados[0][1]} Declare-a na etapa "
                    "Conteúdo.",
                )
                return None
            return regra
        if _estado(declarada) == "incerto":
            self.nao_importar(
                "validade",
                "",
                "Validade do processo seletivo",
                "validade_incerta",
                f"A validade está incerta no arquivo: {declarada['motivo']}",
            )
        return None

    def conferir(self, profiles, schedule, requisitos):
        identificacao = self.documento["identificacao"]
        numero, ano = identificacao["numero"], identificacao["ano"]
        if self.destino:
            divergencias = []
            if isinstance(numero, str) and numero.strip() != str(self.destino.get("numero", "")):
                divergencias.append("número")
            if isinstance(ano, int) and ano != self.destino.get("ano"):
                divergencias.append("ano")
            if divergencias:
                arquivo = (
                    f"{numero if isinstance(numero, str) else '?'}/"
                    f"{ano if isinstance(ano, int) else '?'}"
                )
                self.avisar(
                    "identificacao_divergente",
                    f"O arquivo é do Edital {arquivo}; este é o "
                    f"{self.destino.get('numero')}/{self.destino.get('ano')}. A identificação "
                    "deste "
                    "Edital não muda.",
                )
            # O título também (FR-8525), que faltava: dois Editais do mesmo ano, de números
            # próximos, só se distinguem por ele, e o arquivo trocado passava calado. A comparação
            # ignora caixa e espaços, que o PDF e a tela de criação grafam cada um a seu modo — o
            # aviso é para o arquivo de outro Edital, e não para uma maiúscula.
            titulo, titulo_do_destino = identificacao.get("titulo"), self.destino.get("titulo")
            if (
                isinstance(titulo, str)
                and isinstance(titulo_do_destino, str)
                and _comparavel(titulo) != _comparavel(titulo_do_destino)
            ):
                self.avisar(
                    "identificacao_divergente",
                    f"O título no arquivo é «{titulo}»; o deste Edital é «{titulo_do_destino}». "
                    "O título deste Edital não muda.",
                )
        contagens = self.documento.get("contagens") or {}
        comparacoes = {
            "perfis": ("Perfis", len(profiles)),
            "vagas_imediatas_total": (
                "vagas imediatas",
                sum(
                    p["immediateVacancies"]
                    for p in profiles
                    if isinstance(p["immediateVacancies"], int)
                ),
            ),
            "eventos_do_cronograma": (
                "Eventos no cronograma",
                len(self.documento.get("cronograma") or []),
            ),
            "documentos": ("documentos", len(self.documento.get("documentos") or [])),
        }
        for chave, (nome, extraido) in comparacoes.items():
            if chave in contagens and contagens[chave]["valor"] != extraido:
                self.avisar(
                    "contagem_divergente",
                    f"O edital anuncia {contagens[chave]['valor']} {nome}, e o arquivo traz "
                    f"{extraido}.",
                )
        paginas = self.documento["fonte"]["paginas"]
        alem = sorted({o["pagina"] for o in self.origens.values() if o.get("pagina", 0) > paginas})
        if alem:
            self.avisar(
                "pagina_alem_do_total",
                f"Há origem apontando página além das {paginas} do edital: "
                + ", ".join(str(p) for p in alem)
                + ".",
            )
        if self.documento.get("extensoes"):
            self.avisar(
                "extensoes_ignoradas",
                "O arquivo traz informações próprias do produtor, que o GPS ignora: "
                + ", ".join(sorted(self.documento["extensoes"]))
                + ".",
            )


def traduzir(documento, decisoes=None, *, provisorio=False, destino=None, nova=uuid.uuid4):
    """O *payload* do rascunho e o relatório. `destino` é `{numero, ano, titulo}` do Edital."""
    t = _Tradutor(documento, decisoes, provisorio=provisorio, nova=nova, destino=destino)
    profiles = t.perfis()
    schedule = t.cronograma()
    requisitos = t.documentos()
    stages = t.etapas()
    sections = t.secoes()
    teto = t.teto()
    validade = t.validade()
    t.conferir(profiles, schedule, requisitos)
    payload = {
        "profiles": profiles,
        "schedule": schedule,
        "stages": stages,
        "sections": sections,
        "documentRequirements": requisitos,
        # Fora do escopo: `None` diz "este envio não fala do método comum", e o rascunho vazio
        # continua sem método.
        "drawMethod": None,
    }
    resumo = {
        "perfis": len(profiles),
        "vagas": sum(
            p["immediateVacancies"] for p in profiles if isinstance(p["immediateVacancies"], int)
        ),
        "modalidades": sum(len(p["competitionModalities"]) for p in profiles),
        "linhas_do_quadro": sum(len(p.get("vacancyTable") or []) for p in profiles),
        "eventos": len(schedule),
        "etapas": len(stages),
        "criterios": sum(len(s["criteria"]) for s in stages),
        "documentos": len(requisitos),
        "secoes": len(sections),
        "teto": teto,
    }
    return Traducao(
        payload=payload,
        teto=teto,
        validade=validade,
        pedidas=t.pedidas,
        pendentes=t.pendentes,
        decisoes=t.aplicadas,
        nao_importados=t.nao_importados,
        derivados=t.derivados,
        avisos=t.avisos,
        bloqueios=t.bloqueios,
        origens=t.origens,
        mapa=t.mapa,
        resumo=resumo,
        provisoria=provisorio and bool(t.pendentes),
        extensoes=sorted((documento.get("extensoes") or {}).keys()),
    )
