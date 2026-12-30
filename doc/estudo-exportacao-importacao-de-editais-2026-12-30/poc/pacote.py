"""O arquivo `.gps` da prova de conceito: um zip com o conteúdo canônico e os bytes dos anexos.

**Código descartável do estudo de 30/12/2026, fora do produto.** Existe para medir o que falta ao
GPS para levar a configuração de um Edital de uma instalação a outra — e a resposta que ele dá é que
falta pouco: quase tudo aqui é embalagem em volta de funções que o produto já tem.

A forma:

    manifesto.json   contrato, versão de esquema, de onde veio, resumo do conteúdo, lista de anexos
    conteudo.json    o conteúdo canônico, byte a byte o que a origem publicou (ou o do rascunho)
    anexos/<sha256>  os bytes de cada anexo, pelo resumo

`conteudo.json` não é limpo de propósito: o resumo dele é o `content_hash` da versão publicada na
origem, e isso se confere nos dois ambientes. O que não deve chegar ao destino — identificação,
extração do sorteio, situação dos Eventos — é retirado pelo núcleo da cópia, como já é.

Sem Django: recebe e devolve bytes e dicionários. Os limites são os da leitura da `183`.
"""

import hashlib
import io
import json
import zipfile

CONTRATO = "gps.edital.exportacao/1"
LIMITE_DO_ARQUIVO = 32 * 1024 * 1024
LIMITE_DO_CONTEUDO = 2 * 1024 * 1024
LIMITE_DE_ANEXO = 5 * 1024 * 1024
MAXIMO_DE_ANEXOS = 40
DATA_FIXA = (2026, 12, 30, 0, 0, 0)


class Recusa(Exception):
    """O arquivo não pode seguir. `codigo` é o que a tela traduziria; `mensagem`, a frase."""

    def __init__(self, codigo, mensagem):
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem


def _json(valor) -> bytes:
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")


def empacotar(*, conteudo, resumo_do_conteudo, origem, anexos) -> bytes:
    """`anexos` é `[(dados_do_anexo, bytes)]`, com `id`, `rotulo`, `nome` e `tipo` nos dados."""
    lista = []
    for dados, corpo in anexos:
        lista.append(
            {
                **dados,
                "sha256": hashlib.sha256(corpo).hexdigest(),
                "tamanho": len(corpo),
            }
        )
    manifesto = {
        "contrato": CONTRATO,
        "esquema": conteudo.get("schemaVersion"),
        "resumo_do_conteudo": resumo_do_conteudo,
        "origem": origem,
        "anexos": lista,
    }
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as zip_:

        def escrever(nome, dados):
            info = zipfile.ZipInfo(nome, date_time=DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zip_.writestr(info, dados)

        escrever("manifesto.json", _json(manifesto))
        escrever("conteudo.json", _json(conteudo))
        for item, (_, corpo) in zip(lista, anexos, strict=True):
            escrever(f"anexos/{item['sha256']}", corpo)
    return memoria.getvalue()


def abrir(dados: bytes, *, esquema_vigente, esquemas_elevaveis, resumir):
    """Lê e confere o arquivo, sem tocar o banco. Devolve `(manifesto, conteudo, {sha256: bytes})`.

    A ordem é a defesa, como na leitura da `183`: tamanho antes de abrir, lista fechada de nomes
    antes de extrair, tamanho declarado antes de ler cada membro, resumo antes de confiar.
    `resumir` é o `canonical_sha256` do produto, recebido por parâmetro para este módulo não
    importar Django.
    """
    if len(dados) > LIMITE_DO_ARQUIVO:
        raise Recusa("arquivo_grande", "O arquivo passa do tamanho que o GPS aceita.")
    try:
        zip_ = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile as exc:
        raise Recusa("nao_e_gps", "O arquivo não é uma exportação do GPS.") from exc
    membros = {info.filename: info for info in zip_.infolist()}
    if "manifesto.json" not in membros or "conteudo.json" not in membros:
        raise Recusa("nao_e_gps", "O arquivo não é uma exportação do GPS.")
    for nome, info in membros.items():
        permitido = nome in ("manifesto.json", "conteudo.json") or (
            nome.startswith("anexos/")
            and len(nome) == len("anexos/") + 64
            and all(c in "0123456789abcdef" for c in nome[7:])
        )
        if not permitido:
            raise Recusa("membro_estranho", f"O arquivo traz um item que o GPS não espera: {nome}")
        teto = LIMITE_DE_ANEXO if nome.startswith("anexos/") else LIMITE_DO_CONTEUDO
        if info.file_size > teto:
            raise Recusa("membro_grande", f"Um item do arquivo passa do tamanho aceito: {nome}")
    if len(membros) - 2 > MAXIMO_DE_ANEXOS:
        raise Recusa("anexos_demais", "O arquivo traz mais anexos do que o GPS aceita.")

    def ler_json(nome):
        try:
            return json.loads(zip_.read(nome).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise Recusa("ilegivel", f"O GPS não conseguiu ler {nome}.") from exc

    manifesto = ler_json("manifesto.json")
    conteudo = ler_json("conteudo.json")
    if not isinstance(manifesto, dict) or manifesto.get("contrato") != CONTRATO:
        raise Recusa("contrato", "O arquivo é de um contrato que esta versão do GPS não lê.")
    esquema = conteudo.get("schemaVersion") if isinstance(conteudo, dict) else None
    if esquema != manifesto.get("esquema"):
        raise Recusa("adulterado", "O manifesto e o conteúdo dizem versões diferentes.")
    if not isinstance(esquema, int) or esquema > esquema_vigente:
        # O caso comum entre ambientes: homologação atualizada antes de produção. `elevar` só
        # sobe; conteúdo mais novo atravessaria intacto e só seria recusado na publicação.
        raise Recusa(
            "esquema_mais_novo",
            f"O arquivo foi exportado por uma versão mais nova do GPS (esquema {esquema}); esta "
            f"instalação está no esquema {esquema_vigente}. Atualize esta instalação e importe "
            "de novo.",
        )
    if esquema not in esquemas_elevaveis:
        raise Recusa("esquema_antigo", f"O esquema {esquema} é anterior ao que o GPS converte.")
    if resumir(conteudo) != manifesto.get("resumo_do_conteudo"):
        raise Recusa("adulterado", "O conteúdo não confere com o resumo do manifesto.")
    corpos = {}
    declarados = {str(a.get("sha256")) for a in manifesto.get("anexos") or []}
    presentes = {nome[7:] for nome in membros if nome.startswith("anexos/")}
    if declarados != presentes:
        raise Recusa("adulterado", "Os anexos do arquivo não são os que o manifesto declara.")
    for resumo in presentes:
        corpo = zip_.read(f"anexos/{resumo}")
        if hashlib.sha256(corpo).hexdigest() != resumo:
            raise Recusa("adulterado", "Um anexo não confere com o resumo dele.")
        if not corpo.startswith(b"%PDF"):
            raise Recusa("anexo_nao_pdf", "Um anexo do arquivo não é PDF.")
        corpos[resumo] = corpo
    usados = {str(a.get("artifactHash")) for a in conteudo.get("attachments") or []}
    if not usados <= presentes:
        raise Recusa("anexo_faltando", "O conteúdo cita um anexo que o arquivo não traz.")
    return manifesto, conteudo, corpos
