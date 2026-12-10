"""O menor arquivo de configuração válido, e as peças para variá-lo nos testes (183).

Cada teste parte de `arquivo_minimo()` e mexe só no que quer provar: assim a recusa ou o efeito
observado é daquele campo, e não de outro que o teste esqueceu de preencher.
"""

import copy
import json

ORIGEM = {"pagina": 1, "item": "1", "trecho": "trecho do edital"}


def arquivo_minimo():
    return copy.deepcopy(
        {
            "contrato": "gps.edital.configuracao/1",
            "produzido_por": {"ferramenta": "teste"},
            "fonte": {"arquivo": "edital.pdf", "paginas": 10},
            "identificacao": {
                "numero": "12",
                "ano": 2027,
                "titulo": "Processo seletivo de teste",
                "origem": ORIGEM,
            },
            "perfis": [
                {
                    "ref": "polo-a",
                    "nome": "Polo A",
                    "vagas_imediatas": 20,
                    "cadastro_de_reserva": {"tipo": "nenhum", "origem": ORIGEM},
                    "requisitos": ["Ter concluído o ensino médio."],
                    "modalidades": [],
                    "origem": ORIGEM,
                }
            ],
            "cronograma": [
                {
                    "ref": "ev-insc",
                    "tipo": "INSCRICAO",
                    "descricao": "Período de inscrições",
                    "inicio": {"data": "2027-03-01", "hora": "08:00"},
                    "fim": {"data": "2027-03-10", "hora": "23:59"},
                    "periodo_de_inscricao": True,
                    "origem": ORIGEM,
                }
            ],
            "pendencias": [],
        }
    )


def em_bytes(documento) -> bytes:
    return json.dumps(documento, ensure_ascii=False).encode("utf-8")


def modalidade(ref, codigo, *, percentual="25", data="2017-03-27", ampla=None):
    item = {"ref": ref, "codigo": codigo, "nome": f"Modalidade {codigo}", "origem": ORIGEM}
    if percentual is not None:
        item["regra_normativa"] = {
            "fundamento": "Resolução CS nº 10/2017",
            "percentual": percentual,
        }
        if data:
            item["regra_normativa"]["data_do_fundamento"] = data
    if ampla is not None:
        item["ampla_concorrencia"] = ampla
    return item


def etapa(ref="et-1", *, forma="pontuada", eliminatoria=True, classificatoria=True, **extra):
    return {
        "ref": ref,
        "nome": "Análise curricular",
        "ordem": 1,
        "forma": forma,
        "eliminatoria": eliminatoria,
        "classificatoria": classificatoria,
        "origem": ORIGEM,
        **extra,
    }


def documento(ref="doc-1", *, obrigatorio=True, momento="inscricao", **extra):
    return {
        "ref": ref,
        "nome": "Documento de identidade",
        "obrigatorio": obrigatorio,
        "momento": momento,
        "origem": ORIGEM,
        **extra,
    }


AUSENTE = {"estado": "ausente"}
INCERTO = {"estado": "incerto", "motivo": "o quadro e o texto divergem", "evidencias": [ORIGEM]}
