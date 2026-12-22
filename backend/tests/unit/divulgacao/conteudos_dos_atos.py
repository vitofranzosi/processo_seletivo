"""Os conteúdos do resultado da Etapa (185) e da prorrogação da validade (187), fixos, sem banco.

É deles que o lote PDF/A do CI (`tests/pdfa/exemplares.py`) compõe os exemplares `etapa` e
`prorrogacao`. O cabeçalho da Etapa tem a forma que `divulgacao/application/etapas.py` monta ao
publicar; a prorrogação passa pela própria `conteudo_da_prorrogacao`, para que a forma não divirja.
"""

from datetime import date, datetime
from types import SimpleNamespace

from processo_seletivo.divulgacao.application.etapas import DESFECHOS, PRAZO_DA_CORRECAO
from processo_seletivo.divulgacao.infrastructure.documento_da_validade import (
    conteudo_da_prorrogacao,
)
from processo_seletivo.divulgacao.models import PublicacaoDaEtapa
from processo_seletivo.editais.domain import validade
from processo_seletivo.shared.tempo import ZONA

CEFOR = "Centro de Referência em Formação e em Educação a Distância"


def etapa():
    """A preliminar que sucede outra: é a que escreve o período, o alcance do prazo e o motivo.

    Sessenta inscrições, para a relação atravessar páginas e repetir o cabeçalho da tabela.
    """
    cabecalho = {
        "titulo": PublicacaoDaEtapa.Natureza.PRELIMINAR.label,
        "edital": "Edital 28/2026",
        "etapa": "Verificação de heteroidentificação",
        "publicado_em": "2026-12-10T14:30:00-03:00",
        "prazo": "2026-12-14T23:59:00-03:00",
        "prazo_de": "2026-12-11T00:00:00-03:00",
        "prazo_da_correcao": PRAZO_DA_CORRECAO,
        "motivo": "Correção do desfecho de uma inscrição, lançado na linha errada.",
        "signatario_nome": "Fulana de Tal",
        "signatario_cargo": "Diretora-Geral",
        "signatario_ato_de_nomeacao": "Portaria nº 100/2026",
        "unidade": {"cabecalho": [CEFOR]},
    }
    desfechos = list(DESFECHOS.values())
    linhas = [
        (
            f"INS-2026-{numero:04d}",
            "Professor Mediador — Educação Básica",
            desfechos[numero % len(desfechos)],
        )
        for numero in range(1, 61)
    ]
    return cabecalho, linhas


def prorrogacao():
    regra = validade.montar(
        marco=validade.HOMOLOGACAO_DO_RESULTADO_FINAL,
        quantidade=1,
        unidade=validade.ANOS,
        prorrogacao=validade.UMA_UNICA_VEZ,
    )
    return conteudo_da_prorrogacao(
        edital=SimpleNamespace(number="28", year=2026),
        versao=SimpleNamespace(content={"processoTitle": "Processo Seletivo Simplificado 2026"}),
        regra=regra,
        numero=1,
        inicio=date(2026, 12, 15),
        termino_anterior=date(2027, 12, 15),
        termino_novo=date(2028, 12, 15),
        motivo="Permanência da necessidade de bolsistas nos cursos em andamento.",
        agora=datetime(2027, 11, 30, 10, tzinfo=ZONA),
        assinante=SimpleNamespace(
            nome="Fulana de Tal", cargo="Diretora-Geral", ato_de_nomeacao="Portaria nº 100/2026"
        ),
        unidade=SimpleNamespace(
            cabecalho=(CEFOR,),
            local="Vitória",
            sigla="CEFOR",
            nome=CEFOR,
        ),
    )
