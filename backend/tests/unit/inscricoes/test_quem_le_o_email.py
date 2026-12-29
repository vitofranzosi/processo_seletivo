"""O e-mail gravado na inscrição não é endereço de envio (237, FR-13912, SC-7303).

Ele é o da época, e pode já ter saído da conta: a caixa pode estar com outra pessoa. Quem envia
pergunta a `identidade/application/endereco.py`, que responde o principal. **Por varredura**, porque
um caso prova a mensagem de hoje, e não o remetente que alguém escrever amanhã: a lista é literal, e
quem acrescentar um leitor tem de vir aqui dizer por quê.
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"

LEITORES = {
    "identidade/application/endereco.py": "a reserva de quem não tem e-mail provado",
    "integracao_ifes_ads/application/conteudo.py": "a lista do evento de conversão; não é envio",
    "matriculas/application/exportar.py": "a reserva da planilha, sem e-mail na conta",
    "convocacao/application/mensagens_da_renuncia.py": "a reserva, sem e-mail na conta",
    "portal/views.py": "o que o comprovante da titular mostra",
    "processos/management/commands/seed_demo.py": "os dados de demonstração",
}


def _le_o_email_da_inscricao(caminho):
    for no in ast.walk(ast.parse(caminho.read_text(encoding="utf-8"))):
        if not isinstance(no, ast.Attribute) or no.attr != "email":
            continue
        dono = no.value
        nome = dono.attr if isinstance(dono, ast.Attribute) else getattr(dono, "id", "")
        if nome in {"inscricao", "registro", "item_da_inscricao"}:
            return True
    return False


def test_so_os_leitores_declarados_leem_o_email_da_inscricao():
    achados = {
        caminho.relative_to(RAIZ).as_posix()
        for caminho in RAIZ.rglob("*.py")
        if "migrations" not in caminho.parts and _le_o_email_da_inscricao(caminho)
    }
    novos = sorted(achados - set(LEITORES))
    assert not novos, (
        "módulo novo lendo o e-mail da inscrição — para enviar, use `endereco_da_inscricao`; para "
        "mostrar, diga em LEITORES para quê: " + ", ".join(novos)
    )
    assert not set(LEITORES) - achados, "leitor declarado que não lê mais o campo"


def test_a_varredura_enxerga_um_leitor(tmp_path):
    exemplo = tmp_path / "exemplo.py"
    exemplo.write_text("def f(aviso):\n    return aviso.inscricao.email\n", encoding="utf-8")
    prosa = tmp_path / "prosa.py"
    prosa.write_text('"""inscricao.email"""\nX = 1\n', encoding="utf-8")
    assert _le_o_email_da_inscricao(exemplo)
    assert not _le_o_email_da_inscricao(prosa)
