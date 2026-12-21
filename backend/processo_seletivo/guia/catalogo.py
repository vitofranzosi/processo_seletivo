"""Os tutoriais do Guia do GPS, lidos do arquivo versionado (203, FR-10700 a FR-10709).

**O tutorial viaja com o código** (`D-001`), como a nota das Novidades: o arquivo entra na release,
e o PR que muda uma tela é o mesmo que corrige o tutorial, porque a suíte não o deixa passar sem
isso.

O que se confere **aqui** é a forma, que basta para a página não quebrar. O que pede o resto do
sistema — a rota, o papel, o cenário, a âncora, a configuração de produção e o rótulo na tela — é
conferido pela suíte (`tests/guia/`), antes do merge.
"""

import re
import tomllib
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from django.conf import settings

ARQUIVO = Path(__file__).with_name("tutoriais.toml")

# `fullmatch`, e não `match` com `$`: o `$` aceita uma quebra de linha no fim (achado 9).
IDENTIFICADOR = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CENARIO = re.compile(r"C\d{2}")
# O rótulo que a tela mostra, marcado no próprio texto do passo (`D-002`, R-002). Uma lista à parte
# poderia concordar com a tela e discordar do texto.
MARCA = re.compile(r"«([^«»]*)»")

OBRIGATORIOS = ("id", "titulo", "resumo", "papeis", "cenario", "specs", "passo")
OPCIONAIS = ("antes", "depois", "palavras_de_busca", "documentacao", "requer_configuracao")
DO_PASSO = ("texto", "tela")
OPCIONAIS_DO_PASSO = ("papeis", "parametros")

# Os limites que a diretriz deixa verificar (FR-10741, R-013). Tarefa com mais de dez passos são
# duas.
TITULO, RESUMO, TEXTO_DO_PASSO = 80, 300, 400
PASSOS, PALAVRAS_DE_BUSCA, PALAVRA_DE_BUSCA = 10, 5, 40


class CatalogoInvalido(Exception):
    """O arquivo não se lê, ou um tutorial não tem a forma. A mensagem diz qual e qual campo."""


@dataclass(frozen=True)
class Passo:
    texto: str
    tela: str
    # Os papéis do tutorial que praticam este passo; vazio é "todos" (FR-10704).
    papeis: tuple
    rotulos: tuple
    # O que distingue a tela quando uma rota desenha várias: as seis etapas da composição são todas
    # `interface:compor-etapa`, e só a `etapa` as separa (achado 2 do code review do #671).
    parametros: dict = field(default_factory=dict)

    def e_a_tela(self, rota, parametros):
        """Se o passo acontece na tela desta rota, com estes parâmetros."""
        # `nome in parametros`: sem ele, `str(None)` casaria o valor "None" (nit 3).
        return self.tela == rota and all(
            nome in parametros and str(parametros[nome]) == valor
            for nome, valor in self.parametros.items()
        )


@dataclass(frozen=True)
class Tutorial:
    id: str
    titulo: str
    resumo: str
    papeis: tuple
    cenario: str
    passos: tuple
    # Rastreabilidade; nunca aparece na página.
    specs: tuple
    antes: str = ""
    depois: str = ""
    palavras_de_busca: tuple = ()
    documentacao: str = ""
    requer_configuracao: tuple = ()

    def papeis_do(self, passo):
        return passo.papeis or self.papeis


def _onde(numero, entrada, passo=None):
    nome = entrada.get("id") if isinstance(entrada, dict) else None
    return f"tutorial {numero} ({nome})" + (f", passo {passo}" if passo else "")


def _texto(onde, entrada, campo, limite=None, *, obrigatorio=True):
    valor = entrada.get(campo, "")
    if not isinstance(valor, str):
        raise CatalogoInvalido(f"{onde}: '{campo}' deve ser texto")
    valor = " ".join(valor.split())
    if obrigatorio and not valor:
        raise CatalogoInvalido(f"{onde}: '{campo}' está vazio")
    if limite and len(valor) > limite:
        raise CatalogoInvalido(f"{onde}: '{campo}' passa de {limite} caracteres")
    return valor


def _lista(onde, entrada, campo, *, obrigatorio=True):
    valor = entrada.get(campo, [])
    valores = [valor] if isinstance(valor, str) else valor
    if not isinstance(valores, list) or not all(isinstance(v, str) and v.strip() for v in valores):
        raise CatalogoInvalido(f"{onde}: '{campo}' deve ser texto ou lista de textos")
    if obrigatorio and not valores:
        raise CatalogoInvalido(f"{onde}: '{campo}' está vazio")
    return tuple(v.strip() for v in valores)


def _campos(onde, entrada, obrigatorios, opcionais):
    if not isinstance(entrada, dict):
        raise CatalogoInvalido(f"{onde}: não é uma tabela")
    for campo in obrigatorios:
        if campo not in entrada:
            raise CatalogoInvalido(f"{onde}: falta '{campo}'")
    # Campo desconhecido é recusado, e é assim que não há imagem no Guia (FR-10709, `Q-GUIA-4`):
    # uma captura é a parte que nenhum guardião confere, e envelhece calada.
    desconhecidos = set(entrada) - set(obrigatorios) - set(opcionais)
    if desconhecidos:
        raise CatalogoInvalido(f"{onde}: campo desconhecido {', '.join(sorted(desconhecidos))}")


def rotulos_de(texto):
    """Os rótulos marcados no texto, na ordem. Recusa a marca aberta, vazia ou com número."""
    if texto.count("«") != texto.count("»") or MARCA.sub("", texto).count("«"):
        raise ValueError("« sem » no texto")
    rotulos = tuple(" ".join(r.split()) for r in MARCA.findall(texto))
    for rotulo in rotulos:
        if not rotulo:
            raise ValueError("rótulo vazio entre « »")
        # Número e nome mudam de Edital para Edital; a marca cita só a parte fixa (*Edge Cases*).
        if any(c.isdigit() for c in rotulo):
            raise ValueError(f"o rótulo «{rotulo}» tem número; marque só a parte fixa")
    return rotulos


def _passo(numero, entrada, indice, item, papeis_do_tutorial):
    onde = _onde(numero, entrada, indice)
    _campos(onde, item, DO_PASSO, OPCIONAIS_DO_PASSO)
    texto = _texto(onde, item, "texto", TEXTO_DO_PASSO)
    try:
        rotulos = rotulos_de(texto)
    except ValueError as erro:
        raise CatalogoInvalido(f"{onde}: {erro}") from erro
    papeis = _lista(onde, item, "papeis", obrigatorio=False)
    fora = [p for p in papeis if p not in papeis_do_tutorial]
    if fora:
        raise CatalogoInvalido(f"{onde}: papel {', '.join(fora)} não está nos papéis do tutorial")
    parametros = item.get("parametros", {})
    if not isinstance(parametros, dict) or not all(
        isinstance(v, str) and v for v in parametros.values()
    ):
        raise CatalogoInvalido(f"{onde}: 'parametros' deve ser uma tabela de textos")
    return Passo(
        texto=texto,
        tela=_texto(onde, item, "tela"),
        papeis=papeis,
        rotulos=rotulos,
        parametros=dict(parametros),
    )


def _tutorial(numero, entrada):
    onde = _onde(numero, entrada)
    _campos(onde, entrada, OBRIGATORIOS, OPCIONAIS)
    nome = entrada["id"]
    if not isinstance(nome, str) or not IDENTIFICADOR.fullmatch(nome):
        raise CatalogoInvalido(f"{onde}: 'id' deve ser minúsculo, com hífens ({nome!r})")
    cenario = _texto(onde, entrada, "cenario")
    if not CENARIO.fullmatch(cenario):
        raise CatalogoInvalido(f"{onde}: 'cenario' deve ser um código como C08 ({cenario!r})")
    papeis = _lista(onde, entrada, "papeis")
    itens = entrada["passo"]
    if not isinstance(itens, list) or not itens:
        raise CatalogoInvalido(f"{onde}: os passos devem ser tabelas [[tutorial.passo]]")
    if len(itens) > PASSOS:
        raise CatalogoInvalido(f"{onde}: mais de {PASSOS} passos; divida a tarefa em duas")
    palavras = _lista(onde, entrada, "palavras_de_busca", obrigatorio=False)
    if len(palavras) > PALAVRAS_DE_BUSCA or any(len(p) > PALAVRA_DE_BUSCA for p in palavras):
        raise CatalogoInvalido(
            f"{onde}: até {PALAVRAS_DE_BUSCA} palavras de busca, "
            f"de até {PALAVRA_DE_BUSCA} caracteres"
        )
    return Tutorial(
        id=nome,
        titulo=_texto(onde, entrada, "titulo", TITULO),
        resumo=_texto(onde, entrada, "resumo", RESUMO),
        papeis=papeis,
        cenario=cenario,
        passos=tuple(
            _passo(numero, entrada, indice, item, papeis)
            for indice, item in enumerate(itens, start=1)
        ),
        specs=_lista(onde, entrada, "specs"),
        antes=_texto(onde, entrada, "antes", obrigatorio=False),
        depois=_texto(onde, entrada, "depois", obrigatorio=False),
        palavras_de_busca=palavras,
        documentacao=_texto(onde, entrada, "documentacao", obrigatorio=False),
        requer_configuracao=_lista(onde, entrada, "requer_configuracao", obrigatorio=False),
    )


def ler(conteudo):
    """Os tutoriais de um texto TOML, na ordem do arquivo, que é a da página (FR-10708)."""
    try:
        dados = tomllib.loads(conteudo)
    except tomllib.TOMLDecodeError as erro:
        raise CatalogoInvalido(f"o arquivo não é TOML válido: {erro}") from erro
    outras = set(dados) - {"tutorial"}
    if outras:
        raise CatalogoInvalido(
            f"o arquivo só tem tabelas [[tutorial]]; sobra {', '.join(sorted(outras))}"
        )
    entradas = dados.get("tutorial", [])
    if not isinstance(entradas, list):
        raise CatalogoInvalido("os tutoriais devem ser tabelas [[tutorial]]")
    tutoriais = [_tutorial(numero, entrada) for numero, entrada in enumerate(entradas, start=1)]
    vistos = set()
    for tutorial in tutoriais:
        if tutorial.id in vistos:
            raise CatalogoInvalido(f"o id {tutorial.id!r} se repete")
        vistos.add(tutorial.id)
    return tuple(tutoriais)


_LIDO = {}


def tutoriais():
    """Os tutoriais do arquivo da release. Relido só quando o arquivo muda — em produção, nunca.

    A falha também se guarda, como em `novidades.catalogo.notas`: a barra lê o catálogo em toda
    tela.
    """
    try:
        marca = (ARQUIVO, ARQUIVO.stat().st_mtime_ns)
    except OSError as erro:
        raise CatalogoInvalido(f"o arquivo do Guia não existe: {ARQUIVO}") from erro
    if marca not in _LIDO:
        try:
            lido = ler(ARQUIVO.read_text(encoding="utf-8"))
        except CatalogoInvalido as erro:
            lido = erro
        _LIDO.clear()
        _LIDO[marca] = lido
    resultado = _LIDO[marca]
    if isinstance(resultado, CatalogoInvalido):
        raise resultado
    return resultado


def disponivel(tutorial):
    """Ligado neste ambiente: nenhuma configuração declarada falsa ou vazia (FR-10714)."""
    return all(getattr(settings, nome, None) for nome in tutorial.requer_configuracao)


def disponiveis():
    """Os tutoriais disponíveis neste ambiente, sem consulta ao banco: a barra os lê sempre."""
    try:
        return tuple(t for t in tutoriais() if disponivel(t))
    except CatalogoInvalido:
        # Não acontece em release que passou no CI; se acontecer, o Guia some, e a gestão continua.
        return ()


def da_tela(rota, parametros=None, limite=3):
    """Os tutoriais disponíveis com um passo nesta tela, na ordem do arquivo (FR-10730).

    A tela é a rota **e** os parâmetros que a distinguem: sem eles, um tutorial do Cronograma
    ganharia link nas seis etapas da composição.
    """
    parametros = parametros or {}
    return tuple(t for t in disponiveis() if any(p.e_a_tela(rota, parametros) for p in t.passos))[
        :limite
    ]


# --- Os papéis: o vocabulário que o GPS já tem (`D-004`, R-003)
# -----------------------------------

#: As bases de vínculo que o resolvedor da `161` nomeia. A chave é do arquivo; o texto é o de
#: `interface/responsaveis.py`, lido de lá para acompanhar a renomeação.
BASES_DE_VINCULO = {
    "presidencia": "PRESIDENCIA",
    "alocacao-a-etapa": "ALOCACAO_A_ETAPA",
    "alocacao-a-conferencia": "ALOCACAO_A_CONFERENCIA",
    "designacao": "DESIGNACAO",
}


def _papeis_conhecidos():
    # Importados aqui: a interface importa este módulo para a barra, e o catálogo de papéis mora na
    # fronteira de identidade dela.
    from processo_seletivo.interface import responsaveis
    from processo_seletivo.seguranca.application.acessos import catalogo

    nomes = {chave: nome for chave, (nome, _) in catalogo().items()}
    for chave, constante in BASES_DE_VINCULO.items():
        texto = getattr(responsaveis, constante)
        nomes[chave] = texto[0].upper() + texto[1:]
    return nomes


def papel_existe(chave):
    return chave in _papeis_conhecidos()


def nome_do_papel(chave):
    return _papeis_conhecidos().get(chave, chave)


def normalizar(texto):
    """Sem acento e sem diferença de maiúscula, para a busca (R-009)."""
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()
