"""Prepara o banco local da biblioteca: a autoridade fictícia e a segunda Unidade, de teste.

Um banco recém-migrado e semeado (`semear_unidades`) tem a Unidade e não tem quem responda pelos
atos dela: a publicação recusaria. A autoridade é cadastrada pelo comando da tela "Autoridades",
com cargo que diz o que ela é — fictícia, de um banco de modelos.

A segunda Unidade existe para a validação: aplicar um modelo cuja base é do Cefor a um Edital de
outra Unidade é o que prova a independência entre a base e o derivado (188, US6). É registrada pelo
comando da tela "Unidades", com nome que diz o que ela é.

Idempotente: a segunda execução devolve a mesma autoridade e encontra a Unidade registrada.
"""

from datetime import date

import gps

from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.application import autoridades, registro
from processo_seletivo.unidades.domain import nomes


def main():
    banco = gps.exigir_banco_local()
    autoridade = autoridades.cadastrar(
        actor=gps.ator("biblioteca.unidade", nomes.GERIR),
        cargo="Autoridade fictícia da biblioteca de modelos (banco local, sem valor legal)",
        nome="",
        ato_de_nomeacao="",
        inicio_vigencia=date(2026, 1, 1),
        idempotency_key=gps.chave("autoridade-ficticia"),
        correlation_id=gps.CORRELACAO,
    )
    print(f"Banco {banco}: autoridade {autoridade.id} — {autoridade.cargo}")
    institucional = Actor("biblioteca.institucional", "institucional", frozenset({nomes.ADMINISTRAR}))
    try:
        unidade = registro.registrar(
            institucional,
            campos={
                "codigo": gps.UNIDADE_DE_TESTE,
                "sigla": "Teste",
                "nome": "Unidade de teste da biblioteca de modelos (fictícia)",
                "cabecalho": ["Unidade de teste da biblioteca de modelos", "(fictícia)"],
                "local": "Vitória (ES)",
                "atendimento": "",
            },
            motivo="Unidade fictícia do banco local, para validar a aplicação entre Unidades.",
            correlation_id=gps.CORRELACAO,
        )
        print(f"Unidade de teste registrada: {unidade.codigo}")
    except DomainError as recusa:
        if recusa.code != nomes.CODIGO_JA_REGISTRADO:
            raise
        print(f"Unidade de teste já registrada: {gps.UNIDADE_DE_TESTE}")


if __name__ == "__main__":
    main()
