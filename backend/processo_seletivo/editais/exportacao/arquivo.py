"""Empacotar e abrir o arquivo de Edital exportado (253, `contracts/arquivo.md`).

**A ordem da leitura é a defesa** (FR-15710), como na `183`: o tamanho antes de abrir, a lista
fechada de itens antes de extrair, o tamanho de cada item antes de interpretar, o resumo antes de
confiar. O arquivo é entrada não confiável — quem o envia pode tê-lo montado à mão.

**O tamanho declarado no zip não é confiado.** O cabeçalho de um item diz quanto ele ocupa
descomprimido, e é o remetente quem o escreve. Cada item é lido até o limite dele mais um byte: o
que passar disso é recusado sem nunca ter sido lido inteiro.

**Integridade não é procedência** (FR-15713). O resumo confere que o conteúdo e os anexos são os
que o manifesto declara; não diz quem montou o arquivo. Nada aqui, nem nas telas, afirma de onde
ele veio: a origem é sempre "declarada no arquivo".
"""

import hashlib
import io
import json
import zipfile
import zlib
from dataclasses import dataclass

from processo_seletivo.editais.exportacao import (
    ASSINATURA_DE_ZIP,
    CONTEUDO,
    CONTRATO,
    MANIFESTO,
    PASTA_DOS_ANEXOS,
    Limites,
    megabytes,
)
from processo_seletivo.editais.importacao.leitura import (
    _ChaveRepetida,
    _sem_constante,
    _sem_repetidas,
    profundidade_maxima,
)

ASSINATURA_DE_PDF = b"%PDF"
# Instante fixo dos itens do zip: o mesmo conteúdo dá os mesmos bytes, salvo o que o manifesto diz
# do instante da exportação.
DATA_DOS_ITENS = (2026, 12, 30, 0, 0, 0)

NAO_E_DO_GPS = "nao_e_do_gps"
GRANDE_DEMAIS = "grande_demais"
ALTERADO = "alterado"
VERSAO_MAIS_NOVA = "versao_mais_nova"
VERSAO_ANTIGA = "versao_antiga"
ANEXO_INVALIDO = "anexo_invalido"


class Recusa(Exception):
    """O arquivo não segue. `codigo` é para o teste e a trilha; `mensagem`, para quem compõe."""

    def __init__(self, codigo, mensagem, o_que_fazer=""):
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.o_que_fazer = o_que_fazer


@dataclass(frozen=True)
class Aberto:
    """O arquivo lido e conferido: nada dele foi gravado ainda."""

    manifesto: dict
    conteudo: dict
    anexos: dict  # resumo dos bytes → bytes
    sha256: str
    bytes: int

    @property
    def versao(self):
        return self.conteudo.get("schemaVersion")

    def dados_do_anexo(self, anexo_id):
        """O nome original do anexo, pelo `id` que o conteúdo cita."""
        for declarado in self.manifesto.get("anexos") or []:
            if str(declarado.get("id")) == str(anexo_id):
                return declarado
        return {}


def e_arquivo_exportado(primeiros_bytes: bytes) -> bool:
    """O zip se reconhece pelo começo, e não pela extensão (FR-15720)."""
    return bytes(primeiros_bytes[:2]) == ASSINATURA_DE_ZIP


def _json(valor) -> bytes:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")


def empacotar(
    *, conteudo, resumo_do_conteudo, origem, instalacao, depois_de_publicar, anexos
) -> bytes:
    """`anexos` é `[(dados, bytes)]`, com `id`, `rotulo` e `nome` nos dados."""
    declarados = [
        {**dados, "sha256": hashlib.sha256(corpo).hexdigest(), "tamanho": len(corpo)}
        for dados, corpo in anexos
    ]
    manifesto = {
        "contrato": CONTRATO,
        "versao_do_conteudo": conteudo.get("schemaVersion"),
        "resumo_do_conteudo": resumo_do_conteudo,
        "origem": origem,
        "instalacao": instalacao,
        "depois_de_publicar": depois_de_publicar,
        "anexos": declarados,
    }
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as zip_:

        def escrever(nome, dados, compressao=zipfile.ZIP_DEFLATED):
            info = zipfile.ZipInfo(nome, date_time=DATA_DOS_ITENS)
            info.compress_type = compressao
            info.external_attr = 0o644 << 16
            zip_.writestr(info, dados)

        escrever(MANIFESTO, _json(manifesto))
        escrever(CONTEUDO, _json(conteudo))
        gravados = set()
        for declarado, (_, corpo) in zip(declarados, anexos, strict=True):
            # Dois anexos com os mesmos bytes são um item só: o nome é o resumo.
            if declarado["sha256"] in gravados:
                continue
            gravados.add(declarado["sha256"])
            # PDF quase não comprime, e guardar sem comprimir poupa tempo nas duas pontas.
            escrever(f"{PASTA_DOS_ANEXOS}{declarado['sha256']}", corpo, zipfile.ZIP_STORED)
    return memoria.getvalue()


def _e_nome_de_anexo(nome):
    resumo = nome[len(PASTA_DOS_ANEXOS) :]
    return (
        nome.startswith(PASTA_DOS_ANEXOS)
        and len(resumo) == 64
        and all(c in "0123456789abcdef" for c in resumo)
    )


def _ler_item(zip_, info, limite, quanto_falta):
    """Os bytes do item, lidos até o limite. O tamanho declarado só serve para recusar mais cedo."""
    teto = min(limite, quanto_falta)
    if info.file_size > teto:
        raise Recusa(
            GRANDE_DEMAIS,
            "O arquivo traz um item maior do que o GPS aceita.",
            f"Cada anexo pode ter até {megabytes(limite)}.",
        )
    try:
        with zip_.open(info) as aberto:
            dados = aberto.read(teto + 1)
    # `zlib.error` é o dado comprimido corrompido: o `zipfile` o deixa passar cru, e ele não é
    # `OSError`. Achado pelo teste que troca um byte por vez do arquivo.
    except (
        zipfile.BadZipFile,
        zlib.error,
        OSError,
        RuntimeError,
        NotImplementedError,
        EOFError,
    ) as exc:
        raise Recusa(
            NAO_E_DO_GPS, "O GPS não conseguiu ler o arquivo: ele está danificado."
        ) from exc
    if len(dados) > teto:
        raise Recusa(GRANDE_DEMAIS, "O arquivo traz um item maior do que o GPS aceita.")
    return dados


def _objeto(dados, nome, profundidade):
    try:
        texto = dados.decode("utf-8")
        # **Antes do parser**, como na `183`: o parser aceita milhares de níveis, o resumo também, e
        # quem percorre o valor depois, em Python, não. Achado da revisão de código.
        if profundidade_maxima(texto) > profundidade:
            raise Recusa(
                NAO_E_DO_GPS,
                f"O GPS não conseguiu ler o arquivo ({nome}): ele tem mais de {profundidade} "
                "níveis, uns dentro dos outros.",
            )
        valor = json.loads(texto, object_pairs_hook=_sem_repetidas, parse_constant=_sem_constante)
    except (UnicodeDecodeError, ValueError, _ChaveRepetida, RecursionError) as exc:
        raise Recusa(NAO_E_DO_GPS, f"O GPS não conseguiu ler o arquivo ({nome}).") from exc
    if not isinstance(valor, dict):
        raise Recusa(NAO_E_DO_GPS, f"O GPS não conseguiu ler o arquivo ({nome}).")
    return valor


def abrir(
    dados: bytes, *, limites: Limites, versao_vigente, versoes_convertidas, resumir
) -> Aberto:
    """Lê e confere o arquivo, sem tocar o banco, ou levanta `Recusa`.

    `resumir` é o `canonical_sha256` do produto; `versao_vigente` e `versoes_convertidas`, a
    versão do conteúdo desta instalação e as que ela converte. Entram por parâmetro para este
    módulo se testar sem Django.
    """
    # 1 — o arquivo cabe.
    if len(dados) > limites.arquivo:
        raise Recusa(
            GRANDE_DEMAIS,
            f"O arquivo tem {megabytes(len(dados))}, e o GPS aceita até "
            f"{megabytes(limites.arquivo)}.",
        )
    # 2 — é um zip, com os dois itens e nada fora da lista.
    try:
        zip_ = zipfile.ZipFile(io.BytesIO(dados))
        itens = zip_.infolist()
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        raise Recusa(
            NAO_E_DO_GPS,
            "O arquivo não é um Edital exportado do GPS.",
            "Confira se é o arquivo baixado em “Exportar a configuração”.",
        ) from exc
    nomes = [info.filename for info in itens]
    if len(set(nomes)) != len(nomes) or MANIFESTO not in nomes or CONTEUDO not in nomes:
        raise Recusa(NAO_E_DO_GPS, "O arquivo não é um Edital exportado do GPS.")
    for info in itens:
        cifrado = info.flag_bits & 0x1
        if cifrado or not (
            info.filename in (MANIFESTO, CONTEUDO) or _e_nome_de_anexo(info.filename)
        ):
            raise Recusa(
                NAO_E_DO_GPS,
                "O arquivo traz um item que o GPS não espera. Ele não é um Edital exportado do "
                "GPS, ou foi alterado.",
            )
    # 4 (antes do 3, porque é mais barato) — quantos anexos.
    if len(itens) - 2 > limites.anexos:
        raise Recusa(
            GRANDE_DEMAIS, f"O arquivo traz mais de {limites.anexos} anexos, e o GPS não aceita."
        )
    # 3 e 4 — cada item e o total, pelo que foi lido de fato.
    falta = limites.descomprimido
    corpos = {}
    for info in itens:
        if info.filename == MANIFESTO:
            teto = limites.manifesto
        elif info.filename == CONTEUDO:
            teto = limites.conteudo
        else:
            teto = limites.anexo
        if falta <= 0:
            raise Recusa(GRANDE_DEMAIS, "O conteúdo do arquivo passa do que o GPS aceita.")
        corpos[info.filename] = _ler_item(zip_, info, teto, falta)
        falta -= len(corpos[info.filename])
    # 5 e 6 — legível, e do contrato.
    manifesto = _objeto(corpos.pop(MANIFESTO), MANIFESTO, limites.profundidade)
    conteudo = _objeto(corpos.pop(CONTEUDO), CONTEUDO, limites.profundidade)
    if manifesto.get("contrato") != CONTRATO:
        raise Recusa(
            NAO_E_DO_GPS,
            "O arquivo é de um tipo que esta versão do GPS não lê.",
            "Se ele foi exportado por um GPS mais novo, atualize esta instalação.",
        )
    # 7 — a versão. Mais nova que a instalação é o caso de todo dia: homologação atualizada antes
    # da produção. `elevar` deixaria passar intacto, e o Edital entraria sem o que a versão nova
    # acrescentou (D-012).
    versao = conteudo.get("schemaVersion")
    if not isinstance(versao, int) or isinstance(versao, bool):
        raise Recusa(NAO_E_DO_GPS, "O arquivo não diz de que versão do GPS é.")
    if versao != manifesto.get("versao_do_conteudo"):
        raise Recusa(ALTERADO, "O arquivo foi alterado depois de exportado.")
    if versao > versao_vigente:
        raise Recusa(
            VERSAO_MAIS_NOVA,
            "O arquivo foi exportado por uma versão do GPS mais nova que a desta instalação.",
            "Peça a atualização desta instalação e envie o mesmo arquivo de novo. Ele continua "
            "válido.",
        )
    if versao not in versoes_convertidas:
        raise Recusa(
            VERSAO_ANTIGA,
            "O arquivo foi exportado por uma versão do GPS antiga demais para esta instalação "
            "converter.",
            "Exporte o Edital de novo, numa instalação atualizada.",
        )
    # 8 — o conteúdo é o que o manifesto declara.
    if resumir(conteudo) != manifesto.get("resumo_do_conteudo"):
        raise Recusa(
            ALTERADO,
            "O arquivo foi alterado depois de exportado: o conteúdo não confere.",
            "Exporte o Edital de novo na origem.",
        )
    # 9 — cada anexo é o que o nome diz, e é PDF.
    anexos = {}
    for nome, corpo in corpos.items():
        resumo = nome[len(PASTA_DOS_ANEXOS) :]
        if hashlib.sha256(corpo).hexdigest() != resumo:
            raise Recusa(
                ALTERADO,
                "O arquivo foi alterado depois de exportado: um anexo não confere.",
                "Exporte o Edital de novo na origem.",
            )
        if not corpo.startswith(ASSINATURA_DE_PDF):
            raise Recusa(ANEXO_INVALIDO, "Um anexo do arquivo não é PDF.")
        anexos[resumo] = corpo
    # 10 — os anexos presentes são os declarados, e todo anexo citado está presente.
    declarados = manifesto.get("anexos")
    if not isinstance(declarados, list) or any(not isinstance(a, dict) for a in declarados):
        raise Recusa(NAO_E_DO_GPS, "O arquivo não descreve os anexos que traz.")
    if {str(a.get("sha256")) for a in declarados} != set(anexos):
        raise Recusa(ALTERADO, "O arquivo foi alterado depois de exportado: os anexos mudaram.")
    citados = conteudo.get("attachments") or []
    if not isinstance(citados, list) or any(not isinstance(a, dict) for a in citados):
        raise Recusa(NAO_E_DO_GPS, "O arquivo não descreve os anexos que traz.")
    if not {str(a.get("artifactHash")) for a in citados} <= set(anexos):
        raise Recusa(
            ALTERADO, "O arquivo foi alterado depois de exportado: falta um anexo que ele cita."
        )
    return Aberto(
        manifesto=manifesto,
        conteudo=conteudo,
        anexos=anexos,
        sha256=hashlib.sha256(dados).hexdigest(),
        bytes=len(dados),
    )
