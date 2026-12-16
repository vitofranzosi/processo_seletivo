"""Conteúdos fixos de comunicado, sem banco, para os testes do documento e o lote PDF/A (192)."""

from datetime import UTC, datetime
from types import SimpleNamespace

TEXTO = (
    "A aula inaugural será no dia 03/09/2026, às 19h, pelo canal do Cefor:\n"
    "https://www.youtube.com/@cefor\n"
    "\n"
    "• Quem tem matrícula homologada recebe o acesso ao AVA até 02/09.\n"
    "• Dúvidas: coordenacao@cefor.ifes.edu.br\n"
    "\n"
    "O endereço longo a seguir não cabe numa linha do documento: "
    "https://www.cefor.ifes.edu.br/images/stories/selecao/2026/edital-28/orientacoes-para-o-ambiente-"
    "virtual-de-aprendizagem-e-para-a-aula-inaugural-do-curso.pdf"
)

UNIDADE = SimpleNamespace(
    cabecalho=("MINISTÉRIO DA EDUCAÇÃO", "INSTITUTO FEDERAL DO ESPÍRITO SANTO", "CEFOR"),
    local="Vitória (ES)",
    sigla="Cefor",
    nome="Centro de Referência em Formação e em Educação a Distância",
)
ASSINANTE = SimpleNamespace(
    nome="Fulana de Tal", cargo="Diretora-Geral do Cefor", ato_de_nomeacao="Portaria nº 1/2026"
)
EDITAL = SimpleNamespace(number="28", year=2026)
AGORA = datetime(2026, 8, 24, 13, 42, tzinfo=UTC)


def conteudo(texto=TEXTO, *, titulo="Aula inaugural", numero=3, sem_efeito=None):
    from processo_seletivo.comunicados.infrastructure.documento import conteudo_do_comunicado

    return conteudo_do_comunicado(
        edital=EDITAL,
        conteudo_da_versao={"processoTitle": "Processo Seletivo de Especialização 2026"},
        numero=numero,
        titulo=titulo,
        texto=texto,
        agora=AGORA,
        assinante=ASSINANTE,
        unidade=UNIDADE,
        sem_efeito=sem_efeito,
    )
