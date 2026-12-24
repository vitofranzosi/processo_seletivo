"""Os nomes dentro do pacote e as células dos índices, seguros por construção (117, D-023; 220).

O ZIP é aberto no computador do setor, e a relação numa planilha. Os dois recebem texto que veio,
em algum ponto, de uma pessoa: o nome do candidato, e os nomes do Perfil e do documento que a
elaboração digitou. Por isso:

- **só valores do sistema** entram no caminho — Perfil, nome, protocolo e documento —, e nunca o
  nome do arquivo que o candidato enviou (FR-3712);
- **cada componente é normalizado** para que nenhum caminho saia da pasta da pessoa, nenhum nome
  seja reservado no Windows e nenhum passe de 80 caracteres;
- **o caminho inteiro tem orçamento**, porque o Windows conta o caminho, e não o nome (FR-12292);
- **as colisões recebem sufixo determinístico**, na ordem do identificador do requisito, para que
  duas exportações iguais deem os mesmos nomes (SC-1108);
- **nenhuma célula começa com caractere de fórmula** (FR-3713).

Puro, sem banco e sem Django: é testado com nomes hostis em `tests/unit/formalizacao/`.
"""

import re
import unicodedata

LIMITE = 80
#: **259 do Windows** = `C:\Users\` (9) + usuário (até 20) + `\Downloads\` (11) + a pasta do pacote
#: (58) + `\` (1) + o caminho interno (160). Mexer num destes é refazer a conta (220, D-003).
LIMITE_DO_CAMINHO = 160
LIMITE_DO_PERFIL = 50
LIMITE_DA_PESSOA = 60
#: O que deixa o nome do pacote em 58: o resto dele, com `-parcial`, soma 42.
LIMITE_DO_EDITAL = 16
#: O que o nome do documento conserva antes de o nome da pessoa começar a ceder.
MINIMO_DO_DOCUMENTO = 20
SEM_NOME = "sem-nome"
EXTENSAO = ".pdf"
CORTE = "…"

#: Os nomes que o Windows recusa como arquivo ou pasta, com ou sem extensão.
RESERVADOS = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{numero}" for numero in range(1, 10)}
    | {f"LPT{numero}" for numero in range(1, 10)}
)

#: Os separadores e curingas, e o que fica fora do plano básico: o Windows conta este em dobro, e o
#: limite do caminho deixaria de valer (FR-12290).
_PROIBIDOS = re.compile(r'[/\\:*?"<>|\U00010000-\U0010ffff]')
_ESPACOS = re.compile(r"\s+")
#: O que uma planilha lê como fórmula quando abre a célula (FR-3713).
_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _sem_controle(texto):
    # `Cc` são os de controle e `Cf` os de formatação invisível — o "zero-width" e a marca de
    # direção, que fariam dois nomes iguais na tela serem diferentes no disco.
    return "".join(c for c in texto if unicodedata.category(c) not in ("Cc", "Cf"))


def _aparar(texto):
    return texto.strip(" .")


def _limpar(texto):
    texto = unicodedata.normalize("NFC", str(texto or ""))
    texto = _sem_controle(texto)
    texto = _PROIBIDOS.sub("-", texto)
    texto = _aparar(_ESPACOS.sub(" ", texto))
    if texto.split(".", 1)[0].strip().upper() in RESERVADOS:
        texto = f"_{texto}"
    return texto or SEM_NOME


def _cortar(texto, limite, *, no_meio=False):
    """O texto dentro do limite, com `…` onde ele foi cortado."""
    if len(texto) <= limite:
        return texto
    if not no_meio:
        return _aparar(texto[: limite - len(CORTE)]) + CORTE
    inicio = limite // 2
    fim = limite - len(CORTE) - inicio
    return _aparar(texto[:inicio]) + CORTE + _aparar(texto[-fim:])


def componente(texto, *, limite=LIMITE, no_meio=False):
    """Um nome de pasta ou de arquivo, sem separador, sem controle e sem nome reservado."""
    return _cortar(_limpar(texto), limite, no_meio=no_meio)


def _sem_repetir(base, usados, limite):
    """`base`, ou `base-2`, `base-3`… dentro do limite, e o acrescenta a `usados`.

    A comparação ignora caixa, porque o Windows e o macOS a ignoram: `CPF.pdf` e `cpf.pdf` seriam o
    mesmo arquivo.
    """
    candidato = base
    numero = 1
    while candidato.casefold() in usados:
        numero += 1
        sufixo = f"-{numero}"
        candidato = _cortar(base, limite - len(sufixo)) + sufixo
    usados.add(candidato.casefold())
    return candidato


def pastas_dos_perfis(perfis, *, da_raiz=()):
    """`{perfil_id: pasta}` dos Perfis do Edital, dados na ordem dele, com as colisões resolvidas.

    **Com um Perfil só, a pasta é vazia** (FR-12281): todos estariam nela, e seria um clique a mais.
    Quem conta é o Edital, e não o pacote: a mesma pessoa sai no mesmo caminho em toda exportação.

    O corte é no meio porque é no fim que os Perfis se distinguem — "— Noturno", "— Vespertino".
    `da_raiz` são os arquivos que dividem a raiz com as pastas, e cujo nome nenhuma pode ter.
    """
    perfis = list(perfis)
    if len(perfis) < 2:
        return {str(perfil_id): "" for perfil_id, _ in perfis}
    usados = {nome.casefold() for nome in da_raiz}
    return {
        str(perfil_id): _sem_repetir(
            componente(nome, limite=LIMITE_DO_PERFIL, no_meio=True), usados, LIMITE_DO_PERFIL
        )
        for perfil_id, nome in perfis
    }


def pasta_da_pessoa(nome, protocolo):
    """`‹nome› (‹protocolo›)`: o protocolo nunca é cortado, e por isso a pasta é única."""
    final = f" ({_limpar(protocolo)})"
    return componente(nome, limite=LIMITE_DA_PESSOA - len(final)) + final


def _nome_do_arquivo(pessoa, documento, limite):
    """`‹pessoa› - ‹documento›`, sem a extensão: o documento cede antes, e só até o mínimo dele."""
    ligacao = " - "
    espaco = limite - len(ligacao)
    pessoa, documento = _limpar(pessoa), _limpar(documento)
    documento = _cortar(documento, max(MINIMO_DO_DOCUMENTO, espaco - len(pessoa)))
    return _cortar(pessoa, espaco - len(documento)) + ligacao + documento


def arquivos_da_pessoa(pessoa, documentos, *, pasta=""):
    """`{identificador: nome do arquivo}` de uma pessoa, com as colisões resolvidas.

    `documentos` é uma lista de `(identificador, nome do documento)`. A ordem dos sufixos é a do
    identificador, e não a da lista, para que o mesmo conjunto dê sempre os mesmos nomes.
    `pasta` é onde os arquivos ficam: o que ela ocupa sai do que o nome pode ter (FR-12292).
    """
    limite = LIMITE - len(EXTENSAO)
    if pasta:
        limite = min(limite, LIMITE_DO_CAMINHO - len(pasta) - len("/") - len(EXTENSAO))
    nomes = {}
    usados = set()
    for identificador, documento in sorted(documentos, key=lambda par: str(par[0])):
        base = _nome_do_arquivo(pessoa, documento, limite)
        nomes[str(identificador)] = _sem_repetir(base, usados, limite) + EXTENSAO
    return nomes


def caminho(*partes):
    """As partes num caminho relativo, com `/` como único separador; a vazia não vira nível."""
    return "/".join(parte for parte in partes if parte)


def nome_do_download_individual(pessoa, documento):
    """`‹Nome› - ‹documento›.pdf`, nunca o nome enviado (FR-3677; FR-12284)."""
    return _nome_do_arquivo(pessoa, documento, LIMITE - len(EXTENSAO)) + EXTENSAO


def nome_do_pacote(numero_do_edital, instante, exportacao, *, parcial):
    """`formalizacao-‹edital›-‹AAAAMMDD-HHMM›-‹exportação›[-parcial].zip`, sem dado pessoal.

    O começo do identificador da exportação separa dois pacotes do mesmo minuto, e leva do arquivo à
    conferência técnica, que o traz inteiro (FR-12300).
    """
    edital = componente(numero_do_edital or "edital", limite=LIMITE_DO_EDITAL, no_meio=True)
    final = "-parcial" if parcial else ""
    return (
        f"formalizacao-{edital.replace(' ', '-')}-{instante:%Y%m%d-%H%M}-{str(exportacao)[:6]}"
        f"{final}.zip"
    )


def neutralizar(celula):
    """A célula com apóstrofo à frente quando ela começaria uma fórmula (FR-3713)."""
    texto = "" if celula is None else str(celula)
    return f"'{texto}" if texto.startswith(_FORMULA) else texto
