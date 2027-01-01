"""O concurso que o texto da derivação cita, lido da prosa (116, FR-13630, FR-13631).

**Reconhecer número em prosa não é entender a prosa** (D-010). O que se procura é o número colado em
"concurso" ou "extração", nas formas em que se escreve — "concurso 5900", "Concurso: 5.900",
"extração (nº 05900)", "5900ª extração" —, e o que se descarta é o número que ali quer dizer outra
coisa: ano, número do certame, quantidade.

**Nada aqui vira `int`.** O texto é livre e não tem limite de tamanho, e o `int()` recusa mais de
4300 algarismos: um número colado por engano derrubava a composição inteira, inclusive a etapa em
que ele se corrigiria. A comparação é de texto, sem o ponto de milhar e sem os zeros à esquerda.
Pela mesma razão os espaços se juntam antes da busca, e nenhum trecho dela disputa espaço com o
vizinho.
"""

import re

_PALAVRA = r"(?:concursos?|extra[cç](?:[aã]o|[oõ]es))"
_NUMERO = r"[0-9]{1,3}(?:\.[0-9]{3})+(?![0-9])|[0-9]+"

_DEPOIS_DA_PALAVRA = re.compile(
    rf"\b{_PALAVRA}"
    r"(?: (?:da )?(?:Loteria(?: Federal)?|Caixa))?"
    # A vírgula só separa quando vem o "nº": "na extração, 1200 candidatos" não cita concurso.
    r"(?P<sinal>[^\w.;!?]{0,4}(?:de )?n(?:[úu]mero|\.? ?[ºo°])?\.?)?"
    r"[^\w.,;!?]{0,4}"
    rf"(?P<numero>{_NUMERO})",
    re.IGNORECASE,
)
_ANTES_DA_PALAVRA = re.compile(
    rf"(?<![\w./])(?P<numero>{_NUMERO})[ªº°ao] {_PALAVRA}\b", re.IGNORECASE
)
_QUALQUER_NUMERO = re.compile(_NUMERO)

# O número é quantidade quando a coisa contada vem logo depois dele. **Só no plural**: em "concurso
# 5900 dia 12/02" o que vem depois é a data, e o número continua sendo o do concurso.
_QUANTIDADE = re.compile(
    r" ?(?:%|(?:mil|milhares|milhões|bilhetes|prêmios|números|candidatos|inscritos|inscrições"
    r"|participantes|pessoas|vagas|dias|horas|reais)\b)",
    re.IGNORECASE,
)
_ANO = re.compile(r"(?:19|20)[0-9]{2}")

# A Loteria Federal passou de mil concursos há décadas, e o número do certame ("concurso 123/2026")
# fica abaixo disso. Acima de doze não é concurso de fonte nenhuma; o treinamento usa nove.
_MENOR, _MAIOR = 4, 12


def _sem_grafia(numero):
    return numero.replace(".", "").lstrip("0")


def _cita(achado, texto):
    escrito = achado["numero"]
    if not _MENOR <= len(_sem_grafia(escrito)) <= _MAIOR:
        return False
    com_sinal = achado.re is _ANTES_DA_PALAVRA or achado["sinal"]
    if _ANO.fullmatch(escrito) and not com_sinal:
        return False
    return not (achado.re is _DEPOIS_DA_PALAVRA and _QUANTIDADE.match(texto, achado.end("numero")))


def outro_concurso(texto, declarado):
    """O primeiro concurso que o texto cita, quando ele não diz também o declarado; senão, `None`.

    **O declarado vale em qualquer lugar do texto**, e não só colado na palavra: é o que a mensagem
    manda escrever, e "a seguinte à do concurso 6114, ou seja, a de número 6115" está certo.
    """
    texto = " ".join(texto.split())
    # A fonte de demonstração e o acervo admitem prosa na referência: `Concurso 5900`.
    declarados = {_sem_grafia(n) for n in _QUALQUER_NUMERO.findall(declarado)} - {""}
    if not declarados:
        return None
    if declarados & {_sem_grafia(n) for n in _QUALQUER_NUMERO.findall(texto)}:
        return None
    citados = [
        achado
        for padrao in (_DEPOIS_DA_PALAVRA, _ANTES_DA_PALAVRA)
        for achado in padrao.finditer(texto)
        if _cita(achado, texto)
    ]
    if not citados:
        return None
    return _sem_grafia(min(citados, key=lambda achado: achado.start("numero"))["numero"])
