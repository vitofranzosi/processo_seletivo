"""A base de CEP nos testes: a que vem com o sistema, salvo quando o caso precisa de outra.

Desde a `245` a base existe em todo lugar, suíte inclusive, e o CEP do Cefor responde sem preparo
nenhum. Os dois casos que o arquivo real não oferece — base ausente e registro incompleto — trocam o
fornecedor da porta, que é o ponto de troca que o domínio já tem (`FR-389`).
"""

from processo_seletivo.requerimentos.domain import endereco

CEP = "29040860"


def sem_base(monkeypatch):
    monkeypatch.setattr(endereco, "_fornecedor", lambda cep: None)


def base_que_responde(monkeypatch, **campos):
    """Todo CEP conhecido é este: o endereço do Cefor, com o que o caso mudar."""
    achado = endereco.EnderecoDeReferencia(
        **{
            "cep": CEP,
            "logradouro": "Rua Barão de Mauá",
            "bairro": "Jucutuquara",
            "municipio": "Vitória",
            "uf": "ES",
            "codigo_ibge": "3205309",
            **campos,
        }
    )
    monkeypatch.setattr(endereco, "_fornecedor", lambda cep: achado if cep == achado.cep else None)
