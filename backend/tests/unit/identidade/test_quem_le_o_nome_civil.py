"""O nome civil é a exceção, e quem o lê está nesta lista (243, FR-14503, FR-14511, SC-7903).

`nome` é calculado pelo banco e já é o social de quem tem um: superfície nova nasce certa sem saber
disso. O que a suíte precisa pegar é o contrário, alguém ir buscar o civil. **Por varredura**, e a
lista é literal: quem acrescentar um leitor vem aqui dizer por que aquela pessoa precisa dele.
"""

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3] / "processo_seletivo"
LE = re.compile(r"\bnome_civil\b|\bos_dois_nomes\b|\blinhas_do_nome\b")

GRAVA, PROPRIA, CONFERE, SETOR, SAIU = (
    "grava, ou carrega o cadastro",
    "a própria pessoa",
    "quem compara com o documento",
    "o setor que formaliza, e a matrícula",
    "o que saiu antes de existir nome social",
)
LEITORES = {
    "shared/nome_social.py": GRAVA,
    "identidade/application/credenciais.py": GRAVA,
    "identidade/application/nome_social.py": GRAVA,
    "inscricoes/application/rascunho.py": GRAVA,
    "portal/identidade.py": GRAVA,
    "treinamento/construcao.py": GRAVA,
    "processos/management/commands/seed_demo.py": GRAVA,
    "portal/views.py": PROPRIA,
    "portal/templates/portal/revisao.html": PROPRIA,
    "inscricoes/application/consulta.py": CONFERE
    + ": a conferência de identidade, por ato com motivo",
    "interface/views.py": CONFERE + ": os documentos da convocação e o balcão",
    "interface/templates/interface/_nome_civil.html": CONFERE,
    "interface/templates/interface/coincidencias/detalhe.html": CONFERE + ": o caso de CPF",
    "requerimentos/application/documento_da_pessoa.py": SETOR + ": o Requerimento",
    "formalizacao/application/conjunto.py": SETOR,
    "formalizacao/application/situacao.py": SETOR + ": quem deixou de ser apta, para a busca",
    "formalizacao/application/exportar.py": SETOR + ": a relação do pacote",
    "interface/quadro_da_formalizacao.py": SETOR + ": a busca",
    "matriculas/application/exportar.py": SETOR + ": a planilha",
    "sorteios/models.py": SAIU,
    "agendamento/models.py": SAIU,
}


def _sem_comentario(caminho):
    texto = caminho.read_text(encoding="utf-8")
    if caminho.suffix == ".html":
        texto = re.sub(r"{%\s*comment.*?endcomment\s*%}", "", texto, flags=re.S)
        return re.sub(r"{#.*?#}", "", texto)
    texto = re.sub(r'"""(?:.|\n)*?"""', "", texto)
    return re.sub(r"(?m)(^|\s)#.*$", "", texto)


def _leitores(raiz):
    return {
        caminho.relative_to(raiz).as_posix()
        for padrao in ("*.py", "*.html", "*.txt")
        for caminho in raiz.rglob(padrao)
        if "migrations" not in caminho.parts and LE.search(_sem_comentario(caminho))
    }


def test_so_os_declarados_leem_o_nome_civil():
    achados = _leitores(RAIZ)
    novos = sorted(achados - set(LEITORES))
    assert not novos, (
        "lugar novo lendo o nome civil. Para tratar ou mostrar a pessoa, use `nome`; se alguém "
        "precisa do civil para um ato, diga em LEITORES qual: " + ", ".join(novos)
    )
    assert not set(LEITORES) - achados, f"não lê mais: {sorted(set(LEITORES) - achados)}"


def test_quem_mostra_o_civil_na_gestao_passa_pela_porta_da_conferencia():
    """O fragmento só aparece com `dois_nomes`, e quem o dá pergunta se a pessoa confere."""
    fonte = (RAIZ / "interface" / "views.py").read_text(encoding="utf-8")
    assert len(re.findall(r"_quem_tem_dois_nomes\([^)]*confere=", fonte)) >= 1
    assert fonte.count("_quem_tem_dois_nomes(") == 3


def test_a_varredura_enxerga_um_leitor(tmp_path):
    (tmp_path / "a.py").write_text("x = inscricao.nome_civil\n", encoding="utf-8")
    (tmp_path / "b.html").write_text("{{ pessoa.nome_civil }}", encoding="utf-8")
    (tmp_path / "c.py").write_text('"""nome_civil"""\n# nome_civil\nx = 1\n', encoding="utf-8")
    assert _leitores(tmp_path) == {"a.py", "b.html"}
