"""A leitura do arquivo de configuração: a camada que recusa antes de interpretar (183, T-004).

Seis passos, nesta ordem, e a ordem é a defesa:

1. **tamanho**, antes de decodificar — um arquivo de 50 MB não chega a virar texto;
2. **UTF-8 estrito**, recusando a marca de ordem de bytes;
3. **profundidade**, medida por varredura dos colchetes fora das strings, **antes** do parser: o
   `json` da biblioteca padrão aceitou 5000 níveis na prova de conceito e estoura a pilha bem antes
   de 100 mil;
4. **JSON sem ambiguidade**: chave repetida no mesmo objeto e `NaN`/`Infinity` são recusados — a
   biblioteca padrão aceita os dois, ficando com a última chave e com um número que JSON não tem;
5. **JSON Schema**, o mesmo arquivo que vai na skill;
6. **referências locais**, que o esquema não expressa: `ref` única, alvo existente e do tipo certo,
   uma ampla concorrência por Perfil e fora das listas reservadas.

Toda recusa diz o quê e onde, em português de quem compõe o Edital (FR-8560). O caminho no arquivo
sai com "›" entre os passos, e o índice conta a partir de 1, como a pessoa conta.
"""

import json
from dataclasses import dataclass, field
from functools import lru_cache

from jsonschema import Draft202012Validator

from processo_seletivo.editais.importacao import CONTRATO, ESQUEMA, PREFIXO_DO_CONTRATO

LEITURA = "leitura"


@dataclass(frozen=True)
class Problema:
    mensagem: str
    onde: str = ""


@dataclass
class Recusa(Exception):
    """A importação não pode seguir; `camada` diz por quê: leitura, tradução, decisões, domínio."""

    camada: str
    problemas: list[Problema] = field(default_factory=list)

    def __str__(self):
        return f"{self.camada}: " + "; ".join(p.mensagem for p in self.problemas[:3])


@lru_cache(maxsize=1)
def esquema() -> dict:
    return json.loads(ESQUEMA.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _validador() -> Draft202012Validator:
    return Draft202012Validator(esquema())


def _mib(limite: int) -> str:
    valor = limite / (1024 * 1024)
    return f"{valor:g} MiB".replace(".", ",")


class _ChaveRepetida(ValueError):
    pass


def _sem_repetidas(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise _ChaveRepetida(chave)
        objeto[chave] = valor
    return objeto


def _sem_constante(nome):
    raise ValueError(f"constante {nome}")


def profundidade_maxima(texto: str) -> int:
    """A profundidade de aninhamento, sem interpretar o JSON e sem recursão."""
    maxima = atual = 0
    em_texto = escapado = False
    for caractere in texto:
        if em_texto:
            if escapado:
                escapado = False
            elif caractere == "\\":
                escapado = True
            elif caractere == '"':
                em_texto = False
            continue
        if caractere == '"':
            em_texto = True
        elif caractere in "[{":
            atual += 1
            maxima = max(maxima, atual)
        elif caractere in "]}":
            atual -= 1
    return maxima


def caminho_legivel(partes) -> str:
    passos = []
    for parte in partes:
        passos.append(str(parte + 1) if isinstance(parte, int) else str(parte))
    return " › ".join(passos)


def _mensagem_do_esquema(erro) -> str:
    """O erro do validador em frase de quem compõe, sem o vocabulário do JSON Schema."""
    tipo = erro.validator
    if tipo == "additionalProperties":
        extras = sorted(
            set(erro.instance) - set((erro.schema.get("properties") or {}).keys())
            if isinstance(erro.instance, dict)
            else []
        )
        nomes = ", ".join(f"«{nome}»" for nome in extras)
        return (
            f"o campo {nomes} não faz parte do formato"
            if len(extras) == 1
            else (f"os campos {nomes} não fazem parte do formato")
        )
    if tipo == "required":
        faltando = erro.message.split("'")[1] if "'" in erro.message else ""
        return f"falta o campo obrigatório «{faltando}»"
    if tipo == "enum":
        opcoes = ", ".join(f"«{opcao}»" for opcao in erro.validator_value)
        return f"o valor «{erro.instance}» não é um dos aceitos ({opcoes})"
    if tipo == "const":
        return f"o valor precisa ser «{erro.validator_value}»"
    if tipo == "type":
        return "o tipo do valor não é o esperado"
    if tipo == "pattern" and erro.validator_value == esquema()["$defs"]["decimal"]["pattern"]:
        # O teto é o do domínio (sete dígitos, quatro casas), e não do contrato: dizer só
        # "formato" deixava «1000» parecer erro de escrita (revisão do PR 593).
        return (
            f"o número «{erro.instance}» precisa ser escrito com ponto, até quatro casas, e não "
            "pode passar de 999.9999, o maior valor que o GPS guarda"
        )
    if tipo == "pattern":
        return f"o valor «{erro.instance}» não está no formato esperado"
    if tipo in ("maxItems", "maxProperties"):
        return f"há mais itens do que o limite de {erro.validator_value}"
    if tipo == "minItems":
        return "a lista precisa de ao menos um item"
    if tipo == "maxLength":
        return f"o texto passa do limite de {erro.validator_value} caracteres"
    if tipo == "minLength":
        return "o texto não pode ficar vazio"
    if tipo in ("minimum", "maximum"):
        return f"o número {erro.instance} está fora do intervalo aceito"
    if tipo == "oneOf":
        return "o valor não corresponde a nenhuma das formas aceitas para este campo"
    return "o valor não segue o formato"


def _recusar(*problemas):
    raise Recusa(LEITURA, list(problemas))


def ler(conteudo: bytes, *, limite_bytes: int, profundidade: int) -> dict:
    """O documento validado, ou `Recusa` da camada de leitura."""
    if len(conteudo) > limite_bytes:
        _recusar(
            Problema(
                f"O arquivo passa de {_mib(limite_bytes)}. Confira se é o arquivo de configuração, "
                "e não o PDF do edital."
            )
        )
    if not conteudo.strip():
        _recusar(Problema("O arquivo está vazio."))
    if conteudo.startswith(b"\xef\xbb\xbf"):
        _recusar(
            Problema(
                "O arquivo começa com uma marca invisível (BOM). Salve-o como UTF-8 sem BOM e "
                "envie de novo."
            )
        )
    try:
        texto = conteudo.decode("utf-8")
    except UnicodeDecodeError:
        _recusar(Problema("O arquivo não está em UTF-8. Salve-o como texto UTF-8 e envie de novo."))
    if profundidade_maxima(texto) > profundidade:
        _recusar(
            Problema(
                f"O arquivo tem estruturas aninhadas demais (mais de {profundidade} níveis). O "
                "formato do GPS não passa de dez."
            )
        )
    try:
        documento = json.loads(
            texto, object_pairs_hook=_sem_repetidas, parse_constant=_sem_constante
        )
    except _ChaveRepetida as exc:
        _recusar(
            Problema(
                f"O campo «{exc.args[0]}» aparece duas vezes no mesmo objeto, e não há como saber "
                "qual vale."
            )
        )
    except ValueError as exc:
        linha = getattr(exc, "lineno", None)
        coluna = getattr(exc, "colno", None)
        onde = f"linha {linha}, coluna {coluna}" if linha else ""
        _recusar(Problema("O arquivo não é um JSON válido.", onde))
    if not isinstance(documento, dict):
        _recusar(Problema("O arquivo não é um arquivo de configuração do Edital do GPS."))

    versao = documento.get("contrato")
    if isinstance(versao, str) and versao.startswith(PREFIXO_DO_CONTRATO) and versao != CONTRATO:
        _recusar(
            Problema(
                f"O arquivo usa a versão {versao} do formato; este GPS lê a versão {CONTRATO}."
            )
        )
    if versao is None or not isinstance(versao, str) or not versao.startswith(PREFIXO_DO_CONTRATO):
        _recusar(
            Problema(
                "O arquivo não é um arquivo de configuração do Edital do GPS: falta o campo "
                f"«contrato» com o valor «{CONTRATO}»."
            )
        )

    erros = sorted(_validador().iter_errors(documento), key=lambda e: list(e.absolute_path))
    if erros:
        raise Recusa(
            LEITURA,
            [
                Problema(_mensagem_do_esquema(erro), caminho_legivel(erro.absolute_path))
                for erro in erros[:50]
            ],
        )
    problemas = conferir_referencias(documento)
    if problemas:
        raise Recusa(LEITURA, problemas)
    return documento


def objetos_referenciaveis(documento):
    """(tipo, objeto, caminho) de todo objeto que tem `ref`, na ordem do arquivo."""
    for i, perfil in enumerate(documento.get("perfis") or []):
        yield "perfil", perfil, ("perfis", i)
        for j, modalidade in enumerate(perfil.get("modalidades") or []):
            yield "modalidade", modalidade, ("perfis", i, "modalidades", j)
    for i, evento in enumerate(documento.get("cronograma") or []):
        yield "evento", evento, ("cronograma", i)
    for i, etapa in enumerate(documento.get("etapas") or []):
        yield "etapa", etapa, ("etapas", i)
        for j, criterio in enumerate(etapa.get("criterios") or []):
            yield "criterio", criterio, ("etapas", i, "criterios", j)
    for i, documento_exigido in enumerate(documento.get("documentos") or []):
        yield "documento", documento_exigido, ("documentos", i)


NOME_DO_TIPO = {
    "perfil": "um Perfil",
    "modalidade": "uma Modalidade",
    "evento": "um Evento do cronograma",
    "etapa": "uma Etapa",
    "criterio": "um critério",
    "documento": "um documento",
}


def conferir_referencias(documento) -> list[Problema]:
    problemas = []
    tipos = {}
    for tipo, objeto, caminho in objetos_referenciaveis(documento):
        ref = objeto["ref"]
        if ref in tipos:
            problemas.append(
                Problema(
                    f"a referência «{ref}» é usada por mais de um objeto", caminho_legivel(caminho)
                )
            )
            continue
        tipos[ref] = tipo

    def exigir(ref, tipo_esperado, caminho, permitidos=None):
        if ref not in tipos:
            problemas.append(
                Problema(f"a referência «{ref}» não existe neste arquivo", caminho_legivel(caminho))
            )
        elif tipos[ref] != tipo_esperado or (permitidos is not None and ref not in permitidos):
            alvo = NOME_DO_TIPO[tipo_esperado]
            problemas.append(
                Problema(
                    f"a referência «{ref}» deveria apontar {alvo}"
                    + (" deste Perfil" if permitidos is not None else ""),
                    caminho_legivel(caminho),
                )
            )

    for i, perfil in enumerate(documento.get("perfis") or []):
        modalidades = perfil.get("modalidades") or []
        do_perfil = {m["ref"] for m in modalidades}
        amplas = [m["ref"] for m in modalidades if m.get("ampla_concorrencia")]
        if len(amplas) > 1:
            problemas.append(
                Problema(
                    "mais de uma Modalidade está marcada como a ampla concorrência",
                    caminho_legivel(("perfis", i, "modalidades")),
                )
            )
        quadro = perfil.get("quadro_de_vagas")
        if quadro:
            for j, linha in enumerate(quadro.get("reservadas") or []):
                caminho = ("perfis", i, "quadro_de_vagas", "reservadas", j, "modalidade")
                exigir(linha["modalidade"], "modalidade", caminho, permitidos=do_perfil)
                if linha["modalidade"] in amplas:
                    problemas.append(
                        Problema(
                            "a Modalidade da ampla concorrência não é lista reservada: a "
                            "quantidade dela vai em «ampla»",
                            caminho_legivel(caminho),
                        )
                    )
    for i, etapa in enumerate(documento.get("etapas") or []):
        if etapa.get("evento"):
            exigir(etapa["evento"], "evento", ("etapas", i, "evento"))
        for j, criterio in enumerate(etapa.get("criterios") or []):
            if criterio.get("documento"):
                exigir(
                    criterio["documento"], "documento", ("etapas", i, "criterios", j, "documento")
                )
    for i, documento_exigido in enumerate(documento.get("documentos") or []):
        if documento_exigido.get("perfil"):
            exigir(documento_exigido["perfil"], "perfil", ("documentos", i, "perfil"))
    for i, pendencia in enumerate(documento.get("pendencias") or []):
        for j, ref in enumerate(pendencia.get("refs") or []):
            if ref not in tipos:
                problemas.append(
                    Problema(
                        f"a referência «{ref}» não existe neste arquivo",
                        caminho_legivel(("pendencias", i, "refs", j)),
                    )
                )
    return problemas
