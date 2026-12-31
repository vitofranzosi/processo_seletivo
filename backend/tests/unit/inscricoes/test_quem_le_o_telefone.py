"""O telefone da inscrição não sai de onde está (206, FR-11020 a FR-11022, SC-4805).

**Por varredura, e não só caso a caso.** Desde a `206` toda inscrição enviada tem telefone, e é
exatamente quando um dado passa a existir em toda linha que aparece a ideia de usá-lo: no aviso, na
lista publicada, no relatório, numa campanha. Um caso prova que a mensagem de hoje não o leva; não
prova nada sobre o módulo que alguém escrever amanhã. O que se prende aqui é **quem lê a coluna**: a
lista é literal, e quem acrescentar um leitor tem de vir aqui dizer por quê.

Nenhum módulo de aviso, de publicação, de resultado, de relatório, de divulgação, de mesa ou do
assistente está na lista. O que entrar reprova aqui antes de mandar o telefone de alguém para fora.

`telefone_celular`, do Requerimento de Matrícula, é outro campo, com regra própria na `029`.
"""

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"
CAMPO = "telefone"

#: Quem cita o campo, e para quê. Migrations ficam fora: são história, e não leitura.
DO_EDITAL = "o telefone do contato do Edital"
LEITORES = {
    # O dado e a regra: guardar no rascunho, exigir no envio, oferecer o da última inscrição.
    "inscricoes/application/rascunho.py": "grava o rascunho e busca o ponto de partida",
    "inscricoes/application/submissao.py": "a recusa do envio sem telefone",
    # As telas em que a própria pessoa o informa e relê.
    "portal/views.py": "Sua inscrição, a revisão e o comprovante da titular",
    "portal/templates/portal/revisao.html": "a linha da revisão, para a titular, antes do envio",
    "portal/templates/portal/comprovante.html": "o comprovante da titular",
    # O detalhe da inscrição, sob a consulta que já existia.
    "interface/templates/interface/inscricao_detalhe.html": "o detalhe da inscrição",
    # O Apoio ao atendimento (236, FR-13822), só se o correio recusa todos os e-mails da pessoa e
    # há prazo correndo: sem ele, ninguém consegue avisá-la.
    "apoio/application/pessoa.py": "o aviso de quem não recebe e-mail e tem prazo",
    "interface/templates/interface/apoio/pessoa.html": "o mesmo aviso, na página da pessoa",
    # O Requerimento nasce com ele (FR-379 da 029).
    "requerimentos/application/preencher.py": "o ponto de partida do celular do Requerimento",
    "portal/requerimento.py": "o tipo de campo do formulário do Requerimento, e não o dado",
    # Dados de demonstração e de treinamento: gravam, e não leem para decidir nada.
    "processos/management/commands/seed_demo.py": "as inscrições da demonstração",
    "treinamento/construcao.py": "as inscrições dos cenários de treinamento",
    # O telefone **do contato do Edital** (238), que é público: o mesmo nome, e não o dado da
    # pessoa. Nenhum destes lê a inscrição.
    **dict.fromkeys(
        (
            "duvidas/domain/canal.py",
            "editais/domain/contato.py",
            "interface/retificacao.py",
            "interface/templates/interface/_contato_em_vigor.html",
            "interface/views.py",
            "portal/templates/portal/selecao.html",
        ),
        DO_EDITAL,
    ),
}

NO_TEMPLATE = re.compile(r"\{[{%][^}]*\.telefone\b(?!_)")


def _cita_em_python(caminho: Path) -> bool:
    """Atributo `.telefone`, argumento `telefone=` ou a chave `"telefone"` — pela árvore, e não
    pelo texto: comentário e docstring falam do telefone à vontade, e não o leem."""
    arvore = ast.parse(caminho.read_text(encoding="utf-8"))
    docstrings = {
        id(no.body[0].value)
        for no in ast.walk(arvore)
        if isinstance(no, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
        and no.body
        and isinstance(no.body[0], ast.Expr)
        and isinstance(no.body[0].value, ast.Constant)
    }
    for no in ast.walk(arvore):
        if isinstance(no, ast.Attribute) and no.attr == CAMPO:
            return True
        if isinstance(no, ast.keyword) and no.arg == CAMPO:
            return True
        if isinstance(no, ast.Constant) and no.value == CAMPO and id(no) not in docstrings:
            return True
    return False


def _quem_cita() -> set[str]:
    achados = set()
    for caminho in RAIZ.rglob("*.py"):
        if "migrations" in caminho.parts:
            continue
        if _cita_em_python(caminho):
            achados.add(caminho.relative_to(RAIZ).as_posix())
    for caminho in [*RAIZ.rglob("*.html"), *RAIZ.rglob("*.txt")]:
        if NO_TEMPLATE.search(caminho.read_text(encoding="utf-8")):
            achados.add(caminho.relative_to(RAIZ).as_posix())
    return achados


def test_so_os_leitores_declarados_citam_o_telefone_da_inscricao():
    achados = _quem_cita()

    novos = sorted(achados - set(LEITORES))
    sumidos = sorted(set(LEITORES) - achados)
    assert not novos, (
        "módulo novo lendo o telefone da inscrição — diga em LEITORES para quê, ou não leia: "
        + ", ".join(novos)
    )
    assert not sumidos, "leitor declarado que não cita mais o campo: " + ", ".join(sumidos)


def test_nenhum_modulo_que_fala_para_fora_esta_entre_os_leitores():
    """A lista não pode ganhar, por descuido, quem avisa, publica, relata ou divulga."""
    proibidos = (
        "avisos/",
        "publicacoes/",
        "resultados/",
        "relatorios/",
        "divulgacao/",
        "convocacao/",
        "avaliacoes/",
        "agendamento/",
        "comunicados/",
        "duvidas/",
        "inscricoes/application/mensagem.py",
        "inscricoes/templates/",
    )
    for leitor, para_que in LEITORES.items():
        if para_que != DO_EDITAL:
            assert not leitor.startswith(proibidos), leitor


def test_a_varredura_enxerga_um_leitor(tmp_path):
    """Uma varredura que deixa de casar aprova tudo, calada."""
    exemplo = tmp_path / "exemplo.py"
    exemplo.write_text('def f(i):\n    """telefone"""\n    return i.telefone\n', encoding="utf-8")
    so_prosa = tmp_path / "prosa.py"
    so_prosa.write_text('"""O telefone."""\n# inscricao.telefone\nX = 1\n', encoding="utf-8")

    assert _cita_em_python(exemplo)
    assert not _cita_em_python(so_prosa)
    assert NO_TEMPLATE.search("{% if inscricao.telefone %}")
    assert not NO_TEMPLATE.search("{{ requerimento.telefone_celular }}")
