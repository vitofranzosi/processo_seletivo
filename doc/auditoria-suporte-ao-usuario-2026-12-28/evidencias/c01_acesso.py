"""Chamados de acesso: código errado até o cancelamento, pedidos repetidos, correio fora do ar."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sup import Pessoa, correio, mostra, sql, tabela, ultimo_codigo  # noqa: E402

DESAFIOS = (
    "select email_canonico, finalidade, envio, tentativas_codigo, consumido_em is not null as consumido,"
    " to_char(criado_em at time zone 'America/Sao_Paulo','HH24:MI:SS') as criado,"
    " to_char(expira_em at time zone 'America/Sao_Paulo','HH24:MI:SS') as expira"
    " from identidade_desafiodeacesso where email_canonico = %s order by criado_em"
)

correio("normal")

print("\n================ A. código errado repetido")
ana = Pessoa("ana.lima@exemplo.test")
mostra("pede o código", ana.pedir_codigo(), 0)
certo = ultimo_codigo(ana.email)
for i in range(1, 7):
    mostra(f"erro {i}", ana.informar("000000"), 0)
mostra("agora o código certo, depois do cancelamento", ana.informar(certo), 300)
tabela("desafios da Ana", sql(DESAFIOS, [ana.email]))

print("\n================ B. pede de novo logo em seguida, e muitas vezes")
for i in range(1, 8):
    mostra(f"novo pedido {i}", ana.pedir_codigo(), 260)
tabela("desafios da Ana", sql(DESAFIOS, [ana.email]))

print("\n================ C. correio fora do ar")
correio("fora")
bia = Pessoa("bia.rocha@exemplo.test")
mostra("pede o código com o correio fora", bia.pedir_codigo(), 300)
tabela("desafios da Bia", sql(DESAFIOS, [bia.email]))
correio("normal")

print("\n================ D. recusa temporária (caixa cheia)")
caio = Pessoa("caio.nunes@caixacheia.test")
mostra("pede o código", caio.pedir_codigo(), 200)
tabela("desafios do Caio", sql(DESAFIOS, [caio.email]))

print("\n================ E. trilha: o que ficou de tudo isso")
tabela(
    "eventos de auditoria da última hora",
    sql(
        "select operation, count(*) from auditoria_registroauditoria"
        " where occurred_at > now() - interval '15 minutes' group by 1 order by 1"
    ),
)
