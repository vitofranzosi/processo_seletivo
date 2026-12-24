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
"""

import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1] / "processo_seletivo"
APP = "diagnostico"
ADMITIDO = f"processo_seletivo.{APP}.rotinas"
# O vocabulário das rotinas mora no domínio da app, e vem junto com `rotinas`.
ADMITIDOS = {ADMITIDO, f"processo_seletivo.{APP}", f"processo_seletivo.{APP}.domain.nomes"}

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
        if not citados:
            continue
        de_comando = "management" in caminho.parts and "commands" in caminho.parts
        fora_do_admitido = [nome for nome in citados if not _admitido(nome)]
        if not de_comando or fora_do_admitido:
            culpados[str(caminho.relative_to(RAIZ))] = citados
    assert culpados == {}, (
        f"{app} passou a importar `{APP}` fora de um comando de rotina: o diagnóstico deixou de "
        f"ser ponta e pode entrar no caminho de um ato (FR-12400) — {culpados}"
    )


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
    """FR-12402: nada em `diagnostico` chama o envio — nem `send`, nem `send_mail`, nem a fila."""
    proibidos = ("send_mail", "send_messages", "EmailMessage", "EmailMultiAlternatives", ".send(")
    culpados = {
        str(caminho.relative_to(RAIZ)): [p for p in proibidos if p in caminho.read_text("utf-8")]
        for caminho in modulos(APP)
    }
    assert {arquivo: achados for arquivo, achados in culpados.items() if achados} == {}


def test_o_diagnostico_nao_importa_a_integracao_que_tambem_e_ponta():
    """Duas pontas não se leem: o estado da integração vem da configuração, e não do código dela."""
    culpados = [
        str(caminho.relative_to(RAIZ))
        for caminho in modulos(APP)
        if any("integracao_ifes_ads" in nome for nome in importados(caminho))
    ]
    assert culpados == []
