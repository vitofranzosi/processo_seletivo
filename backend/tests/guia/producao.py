"""O que produção liga, e a tela renderizada como em produção (203, FR-10715, FR-10716, R-005).

**O valor de produção é o do ambiente mínimo**: o que `config.settings.production` dá quando quem
implanta define só o obrigatório. O ambiente é o mesmo com que a suíte prova que produção não sobe
insegura (`tests/test_configuracao_producao.py`), importado de lá como `test_settings_do_kit` já
faz.

**A carga roda num subprocesso.** O teste de produção recarrega `config.settings.base` e o devolve
no fim; fazê-lo no meio de uma sessão da suíte, com o Django configurado, arriscaria outro caso ler
o módulo recarregado. O subprocesso custa uma carga por worker.
"""

import functools
import json
import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings

from tests.test_configuracao_producao import AMBIENTE_MINIMO

RAIZ_DO_BACKEND = Path(__file__).resolve().parents[2]

_LER = """
import json, importlib
producao = importlib.import_module("config.settings.production")
valores = {}
for nome in dir(producao):
    if nome.isupper():
        valor = getattr(producao, nome)
        if isinstance(valor, (bool, str, int, list, tuple)) or valor is None:
            valores[nome] = list(valor) if isinstance(valor, tuple) else valor
print(json.dumps(valores, default=str))
"""


#: As configurações que a conferência **não** põe no valor de produção, cada uma com o motivo.
#: Uma exceção é uma configuração que a conferência deixa de exercer: por isso a lista é escrita, e
#: o guardião recusa exceção que não seja configuração.
EXCECOES = {
    "SECURE_SSL_REDIRECT": (
        "o cliente de teste fala HTTP; o redirecionamento a HTTPS responderia 301"
    ),
    "SECURE_HSTS_INCLUDE_SUBDOMAINS": "cabeçalho de transporte, sem efeito no que a tela mostra",
    "SECURE_HSTS_PRELOAD": "cabeçalho de transporte, sem efeito no que a tela mostra",
    "SECURE_CONTENT_TYPE_NOSNIFF": "cabeçalho de transporte, sem efeito no que a tela mostra",
    "SESSION_COOKIE_SECURE": "o cookie seguro não volta por HTTP, e a sessão cairia antes da tela",
    "SESSION_COOKIE_HTTPONLY": "atributo do cookie, sem efeito no que a tela mostra",
    "CSRF_COOKIE_SECURE": "o cookie seguro não volta por HTTP",
    "CSRF_COOKIE_HTTPONLY": "atributo do cookie, sem efeito no que a tela mostra",
    "PORTAL_ATRAS_DE_PROXY": "a topologia da rede, sem efeito no que a tela da gestão mostra",
    "INTERFACE_SELETOR_IDENTIDADE": (
        "é por ele que a suíte entra como o papel; em produção, a entrada é o diretório "
        "institucional, e o que a tela mostra depois dela é o mesmo"
    ),
    "CENARIOS_DE_TREINAMENTO": "o cenário já está montado quando a tela renderiza",
}


@functools.cache
def valores_de_producao():
    """`{configuração: valor}` de produção, com o ambiente mínimo. Uma carga por processo."""
    ambiente = {
        **AMBIENTE_MINIMO,
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
    }
    saida = subprocess.run(  # noqa: S603 — o interpretador da própria suíte, sem entrada externa
        [sys.executable, "-c", _LER],
        cwd=RAIZ_DO_BACKEND,
        env=ambiente,
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(saida.stdout)


def desligada_em_producao(nome):
    """Falsa, vazia ou inexistente em produção (FR-10715)."""
    return not valores_de_producao().get(nome)


def diferencas():
    """O que a conferência troca: booleana que difere, e texto ou lista vazio só em produção."""
    trocas = {}
    for nome, valor in valores_de_producao().items():
        if nome in EXCECOES or not hasattr(settings, nome):
            continue
        atual = getattr(settings, nome)
        if isinstance(valor, bool) and isinstance(atual, bool) and valor != atual:
            trocas[nome] = valor
        elif isinstance(valor, str | list) and not valor and atual:
            trocas[nome] = type(atual)() if isinstance(atual, list | tuple | str) else valor
    return trocas


def _seletor_so_para_a_entrada():
    """Verdadeiro para a entrada da suíte, e falso para quem desenha a página.

    O seletor é lido em dois lugares que importam aqui: na aceitação da sessão e da identificação,
    que a suíte precisa, e no contexto das páginas (`contexto_identidade`), que decide o aviso
    "Ambiente de demonstração" e o link do seletor. Em produção os dois últimos não aparecem, e a
    conferência os desenha como em produção (achado 5 do code review do #671): o aviso fica dentro
    do conteúdo da lista de Processos, e um rótulo poderia passar por causa dele.
    """
    # Pelo nome de quem chama: o processador de contexto é resolvido pelo motor de templates e fica
    # guardado nele, e trocar a função no módulo não alcançaria o motor. Se `contexto_identidade`
    # mudar de nome, ou deixar de chamar `seletor_disponivel` diretamente, o aviso volta, e quem
    # acusa é `test_demonstrativo.test_os_guardioes_no_c08`, que exige a lista de Processos sem ele
    # (nit 8 da segunda revisão do #671).
    return sys._getframe(1).f_code.co_name != "contexto_identidade"


def como_em_producao(settings_do_pytest, monkeypatch):
    """Põe as configurações de funcionalidade no valor de produção (FR-10716).

    **`AMBIENTE_DE_PRODUCAO` entra verdadeira**: ela decide conteúdo da gestão (o assistente). Mas
    ela também fecha o seletor de demonstração (`FR-3003` da `106`), e a sessão da suíte cairia
    antes da tela. A suíte substitui **só a entrada** (achado C1 do analyze, R-005): o seletor vale
    para aceitar a sessão, e não para a página, que continua sem o aviso de demonstração.
    """
    from processo_seletivo.interface import identidade

    for nome, valor in diferencas().items():
        setattr(settings_do_pytest, nome, valor)
    monkeypatch.setattr(identidade, "seletor_disponivel", _seletor_so_para_a_entrada)
