"""O diagnóstico do ambiente é **ponta**: prova de import, e não de texto (222, D-001, D-002).

**A app `diagnostico` lê as outras, e nenhum ato a lê de volta.** É a garantia de que uma
verificação que falhe, demore ou quebre não entra no caminho de uma inscrição, de um envio de
documento ou de uma publicação (`FR-12400`).

**A exceção é uma, e é de comando.** `diagnostico.rotinas` grava que uma rotina agendada rodou, e é
importado só por arquivos de `management/commands/`: um comando de rotina é ponta de entrada, como
uma view, e nada o importa. Qualquer outro import — de dentro de um caso de uso, de um modelo, de
uma view — reprova.

**E nenhuma verificação envia mensagem** (`FR-12402`): a única conversa com o correio é abrir e
fechar a conexão.

**A `223` acrescentou a segunda exceção, e ela também é de ponta de entrada** (`D-001` da 223). A
página "Diagnóstico do ambiente" mora em `interface`, em dois módulos — a view e a composição do
relatório —, e são eles, e só eles, que importam `diagnostico` de fora de um comando. Uma view é
ponta como um comando: nenhum ato do certame a importa. A lista continua fechada.

**E a `223` trouxe o único módulo da app que envia** (`D-005` da 223): a mensagem de teste, que é
gesto de pessoa, com confirmação, limite e trilha, e não verificação. O que este arquivo garante é
que o catálogo, as sondas, a execução e as rotinas **não o importam**: a `FR-12402` continua valendo
para tudo o que roda sozinho.
"""

import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
APP = "diagnostico"
ADMITIDO = f"processo_seletivo.{APP}.rotinas"
# O vocabulário das rotinas mora no domínio da app, e vem junto com `rotinas`.
ADMITIDOS = {ADMITIDO, f"processo_seletivo.{APP}", f"processo_seletivo.{APP}.domain.nomes"}

# As pontas de entrada da página (223): os dois módulos de `interface` que podem importar a app.
PAGINA_DO_DIAGNOSTICO = {
    "interface/diagnostico_do_ambiente.py",
    "interface/diagnostico_do_ambiente_pdf.py",
}
# O único módulo da app que envia mensagem (223, D-005), e quem pode importá-lo: a leitura da
# página, que mostra o estado do último teste, e mais ninguém dentro da app.
MODULO_QUE_ENVIA = "application/mensagem_de_teste.py"
PODEM_IMPORTAR_O_ENVIO = {"application/pagina.py"}

APPS = sorted(
    caminho.name
    for caminho in RAIZ.iterdir()
    if caminho.is_dir() and (caminho / "__init__.py").exists() and caminho.name != APP
)


def modulos(app):
    return [
        caminho
        for caminho in (RAIZ / app).rglob("*.py")
        if "migrations" not in caminho.parts and "__pycache__" not in caminho.parts
    ]


def importados(caminho):
    """Os módulos que este arquivo importa — inclusive os importados dentro de função."""
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    nomes = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            nomes.update(alias.name for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes.add(no.module)
            # `from processo_seletivo.diagnostico import rotinas` importa `…diagnostico.rotinas`.
            nomes.update(f"{no.module}.{alias.name}" for alias in no.names)
    return nomes


def _do_diagnostico(nomes):
    return sorted(nome for nome in nomes if f"processo_seletivo.{APP}" in nome)


@pytest.mark.parametrize("app", APPS)
def test_nenhum_ato_importa_o_diagnostico(app):
    culpados = {}
    for caminho in modulos(app):
        citados = _do_diagnostico(importados(caminho))
        if not citados or str(caminho.relative_to(RAIZ)) in PAGINA_DO_DIAGNOSTICO:
            continue
        de_comando = "management" in caminho.parts and "commands" in caminho.parts
        fora_do_admitido = [nome for nome in citados if not _admitido(nome)]
        if not de_comando or fora_do_admitido:
            culpados[str(caminho.relative_to(RAIZ))] = citados
    assert culpados == {}, (
        f"{app} passou a importar `{APP}` fora de um comando de rotina e da página do "
        f"diagnóstico: ele deixou de ser ponta e pode entrar no caminho de um ato (FR-12400) — "
        f"{culpados}"
    )


def test_as_pontas_da_pagina_existem_e_ninguem_as_importa():
    """A exceção da página só se sustenta se a página for ponta: nenhum módulo a importa (223).

    `urls.py` é a tabela de rotas, e a view importa a composição do relatório; fora isso, um
    módulo que importasse a página traria o diagnóstico para dentro do que ele faz.
    """
    for relativo in PAGINA_DO_DIAGNOSTICO:
        assert (RAIZ / relativo).exists(), relativo
    admitidos = {"interface/urls.py", *PAGINA_DO_DIAGNOSTICO}
    culpados = [
        str(caminho.relative_to(RAIZ))
        for app in [*APPS, APP]
        for caminho in modulos(app)
        if str(caminho.relative_to(RAIZ)) not in admitidos
        and any("interface.diagnostico_do_ambiente" in nome for nome in importados(caminho))
    ]
    assert culpados == []


def _admitido(nome):
    return (
        nome in ADMITIDOS
        or nome.startswith(f"{ADMITIDO}.")
        or nome.startswith(f"processo_seletivo.{APP}.domain.nomes.")
    )


def test_o_registro_das_rotinas_e_importado_pelos_comandos_que_devem():
    """A exceção existe para alguém: os quatro comandos de rotina gravam o registro."""
    comandos = {
        "avisos/management/commands/despachar_avisos.py",
        "integracao_ifes_ads/management/commands/enviar_eventos_ao_ifes_ads.py",
        "requerimentos/management/commands/carregar_ceps.py",
        "seguranca/management/commands/limpar_registros_expirados.py",
    }
    for comando in comandos:
        assert ADMITIDO in importados(RAIZ / comando), comando


def test_nenhuma_verificacao_envia_mensagem():
    """FR-12402: nada em `diagnostico` chama o envio — nem `send`, nem `send_mail`, nem a fila.

    Fora o módulo da mensagem de teste da `223`, que não é verificação e que nenhuma verificação
    importa — é o caso seguinte que o prova.
    """
    proibidos = ("send_mail", "send_messages", "EmailMessage", "EmailMultiAlternatives", ".send(")
    culpados = {
        str(caminho.relative_to(RAIZ)): [p for p in proibidos if p in caminho.read_text("utf-8")]
        for caminho in modulos(APP)
        if str(caminho.relative_to(RAIZ / APP)) != MODULO_QUE_ENVIA
    }
    assert {arquivo: achados for arquivo, achados in culpados.items() if achados} == {}


def test_nenhuma_verificacao_importa_o_modulo_que_envia():
    """223, D-005, FR-12562: o catálogo, as sondas, a execução e as rotinas não chegam ao envio.

    Se uma sonda importasse o módulo, "nenhuma verificação envia mensagem" passaria a depender da
    disciplina de quem escreve a sonda, e não da forma do código.
    """
    assert (RAIZ / APP / MODULO_QUE_ENVIA).exists()
    culpados = [
        str(caminho.relative_to(RAIZ / APP))
        for caminho in modulos(APP)
        if str(caminho.relative_to(RAIZ / APP)) not in {MODULO_QUE_ENVIA, *PODEM_IMPORTAR_O_ENVIO}
        and any("mensagem_de_teste" in nome for nome in importados(caminho))
    ]
    assert culpados == []
    # E, das outras apps, só a view da página o alcança.
    de_fora = [
        str(caminho.relative_to(RAIZ))
        for app in APPS
        for caminho in modulos(app)
        if any("mensagem_de_teste" in nome for nome in importados(caminho))
    ]
    assert de_fora == ["interface/diagnostico_do_ambiente.py"]


def test_o_diagnostico_nao_importa_a_integracao_que_tambem_e_ponta():
    """Duas pontas não se leem: o estado da integração vem da configuração, e não do código dela."""
    culpados = [
        str(caminho.relative_to(RAIZ))
        for caminho in modulos(APP)
        if any("integracao_ifes_ads" in nome for nome in importados(caminho))
    ]
    assert culpados == []
