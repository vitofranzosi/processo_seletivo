"""Os conteúdos canônicos da suspensão e da retomada, fixos, sem banco (194, T-009).

É deles que o lote PDF/A do CI (`tests/pdfa/exemplares.py`) compõe os exemplares `suspensao` e
`retomada`, sem banco: o conteúdo tem a forma que `conteudo_da_suspensao` e `conteudo_da_retomada`
produzem, com a Retificação citada na retomada, para o exemplar exercitar a frase mais longa.
"""

CABECALHO = {
    "unidade": {
        "cabecalho": ["Instituto Federal do Espírito Santo", "Centro de Referência em Formação"],
        "local": "Vitória",
        "sigla": "CEFOR",
        "nome": "Centro de Referência em Formação e em Educação a Distância",
    },
    "edital": "Edital nº 28/2026",
    "processo": "Processo Seletivo Simplificado 2026",
    "publicadoEm": "2027-01-08T14:30:00-03:00",
    "signatario": {"nome": "Fulana de Tal", "cargo": "Diretora-Geral", "atoDeNomeacao": ""},
}


def suspensao():
    return {
        "cabecalho": {
            **CABECALHO,
            "ato": "suspensao",
            "numero": 1,
            "titulo": "Suspensão das inscrições nº 1",
        },
        "desde": "2027-01-08T14:30:00-03:00",
        "inicioPublicado": "2027-01-05T09:00:00-03:00",
        "terminoPublicado": "2027-01-20T23:59:00-03:00",
        "antesDaAbertura": False,
        "motivo": "Reavaliação da viabilidade de um dos polos de oferta.",
    }


def retomada():
    return {
        "cabecalho": {
            **CABECALHO,
            "ato": "retomada",
            "numero": 1,
            "titulo": "Retomada das inscrições nº 1",
        },
        "desde": "2027-01-10T10:00:00-03:00",
        "terminoQueVale": "2027-01-31T23:59:00-03:00",
        "retificacaoPublicadaEm": "2027-01-09T16:00:00-03:00",
        "motivo": "Polo de oferta confirmado pela direção.",
    }
