"""Nove roteiros pelo portal, com o relógio andando: o uso real, o decorrido e o estimado.

Não é teste da suíte: é a prova do estudo. Copie para `backend/tests/` e rode contra PostgreSQL, com
`ROTEIROS_SAIDA=<arquivo>`. Cada passo é `(uso, parado)`, em minutos, antes do ato registrado.
"""

import os

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.application.rascunho import anexar_documento, gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.jornada_de_inscricao.leitura import ATOS_DO_PREENCHIMENTO
from processo_seletivo.jornada_de_inscricao.models import JornadaDeInscricao
from processo_seletivo.portal.identidade import contrato_de
from tests.fixtures.cancelamento import DECLARACOES
from tests.fixtures.candidato import MODALIDADE_AC, TELEFONE, pdf
from tests.fixtures.jornada_de_inscricao import Pessoa, relogio_que_anda
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

pytestmark = pytest.mark.django_db(transaction=True)
DIA, LIMITES = 24 * 60, (10, 15, 30, 60)
# e-mail, código, cadastro, abrir, gravar, documento 1, documento 2, enviar
ROTEIROS = {
    "Maria, tudo de uma vez": [1, 1, 2, 0, 1, 1, 1, 1],
    "João, volta dois dias depois": [1, 2, 2, 1, 2, (2, 2 * DIA), 1, 1],
    "Digitaliza um documento e volta à noite": [1, 1, 2, 0, 1, (2, 6 * 60), 1, 1],
    "Para três vezes em três dias": [1, 1, (2, DIA), 0, (2, DIA), (2, DIA), 1, 1],
    "Atende o telefone por 10 minutos": [1, 1, 2, 0, 1, (1, 10), 1, 1],
    "Almoça por 25 minutos": [1, 1, 2, 0, 1, (1, 25), 1, 1],
    "Usa leitor de tela, devagar": [3, 4, 9, 1, 11, 6, 6, 5],
    "Preenche 25 minutos sem salvar": [1, 1, 2, 0, 25, 1, 1, 1],
    "Troca do celular para o computador": [1, 1, 2, 0, (1, 50), 1, 1, 1],
}


@pytest.mark.parametrize("nome", ROTEIROS)
def test_roteiro(nome, selecao, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    passos = [p if isinstance(p, tuple) else (p, 0) for p in ROTEIROS[nome]]
    uso = sum(p[0] for p in passos)
    with relogio_que_anda() as relogio:
        andar = iter(passos)

        def esperar():
            relogio.andar(minutes=sum(next(andar)))

        pessoa = Pessoa(selecao).clicar()
        for ato in (pessoa.pedir_codigo, pessoa.confirmar, pessoa.completar_dados, pessoa.clicar):
            esperar()
            ato()
        esperar()
        quem, inscricao = contrato_de(pessoa.conta), pessoa.inscricao()
        inscricao = gravar_dados(
            identidade=quem,
            inscricao=inscricao,
            dados={"telefone": TELEFONE, "modality_id": MODALIDADE_AC},
        )
        for requisito in (DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL):
            esperar()
            anexar_documento(
                identidade=quem, inscricao=inscricao, requirement_id=requisito, arquivo=pdf()
            )
        esperar()
        inscricao.refresh_from_db()
        enviar_inscricao(
            identidade=quem,
            inscricao=inscricao,
            declaracoes=DECLARACOES,
            idempotency_key=f"roteiro-{inscricao.pk}",
        )
    linha = JornadaDeInscricao.objects.get(pessoa=pessoa.conta.subject)
    instantes = [linha.clicou_em, linha.email_em, linha.codigo_em, linha.cadastro_em]
    instantes += RegistroAuditoria.objects.filter(
        aggregate_id=inscricao.pk, operation__in=ATOS_DO_PREENCHIMENTO
    ).values_list("occurred_at", flat=True)
    instantes = sorted(filter(None, instantes))
    intervalos = [
        (b - a).total_seconds() / 60 for a, b in zip(instantes, instantes[1:], strict=False)
    ]
    decorrido = sum(intervalos)
    em_horas = f"{decorrido / 60:.1f} h" if decorrido >= 60 else f"{decorrido:.0f} min"
    estimados = [f"{sum(i for i in intervalos if i <= limite):.0f}" for limite in LIMITES]
    with open(os.environ["ROTEIROS_SAIDA"], "a") as saida:
        saida.write(f"| {nome} | {em_horas} | {uso} | {' | '.join(estimados)} |\n")
