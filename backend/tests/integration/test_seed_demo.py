"""O comando de demonstração é caminho documentado no README e não tinha teste algum.

`seed_demo` percorre o fluxo normativo inteiro — cria Processo e Edital, compõe Perfis e
Cronograma, submete, homologa, publica e retifica, com atores distintos em cada etapa. É o que o
README manda rodar para ver o sistema no ar, e era a maior superfície do projeto sem cobertura
nenhuma: qualquer mudança de assinatura nos commands só apareceria para quem tentasse a
demonstração, que costuma ser alguém conhecendo o projeto pela primeira vez.
"""

from io import StringIO

import pytest
from django.core.management import CommandError, call_command
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from processo_seletivo.unidades.models import AutoridadeHabilitada, Unidade

pytestmark = pytest.mark.integration

# O que a demonstração escreve primeiro — Unidades e autoridades —, e o que ela existe para gravar.
GRAVADOS = (Unidade, AutoridadeHabilitada, RegistroAuditoria, ProcessoSeletivo, Edital, Publicacao)


def _executar(**opcoes):
    saida = StringIO()
    call_command("seed_demo", stdout=saida, **opcoes)
    return saida.getvalue()


@pytest.mark.django_db(transaction=True)
def test_a_demonstracao_percorre_o_fluxo_ate_a_retificacao():
    saida = _executar(codigo="PS-TESTE-0001", numero="70", ano=2026)

    processo = ProcessoSeletivo.objects.get(institutional_code="PS-TESTE-0001")
    # **Dois Editais, e não um** (017, T072). O primeiro está com as inscrições abertas — é ele que
    # demonstra a jornada do candidato; o segundo tem o prazo vencido, e é nele que existe resultado
    # divulgado. Um Edital só não conseguiria ser os dois: distribuir exige o conjunto fechado.
    edital = Edital.objects.get(processo=processo, number="70")
    assert edital.status == Edital.Status.PUBLICADO
    assert edital.perfis.count() >= 2
    assert edital.cronograma.eventos.count() >= 3
    # Publicação original mais as Retificações publicadas.
    assert Publicacao.objects.filter(edital=edital).count() >= 2
    assert Retificacao.objects.filter(edital=edital, status=Retificacao.Status.PUBLICADA).exists()
    assert VersaoConsolidada.objects.filter(edital=edital).count() >= 2
    assert str(edital.id) in saida


@pytest.mark.django_db
@pytest.mark.parametrize("numero", ["XY", "5", "123", ""])
def test_o_numero_que_nao_tem_dois_digitos_e_recusado_antes_de_gravar(numero):
    """`doc/achado-seed-demo-numero-nao-numerico.md`: saía um traceback de UUID inválido."""
    antes = [modelo.objects.count() for modelo in GRAVADOS]

    with pytest.raises(CommandError, match="dois dígitos"):
        _executar(codigo="PS-TESTE-0012", numero=numero, ano=2026)

    assert [modelo.objects.count() for modelo in GRAVADOS] == antes


@pytest.mark.django_db(transaction=True)
def test_a_demonstracao_chega_ao_resultado_divulgado():
    """A 017 na demonstração: ato emitido, resultado divulgado e o endereço público na saída.

    O que isto protege é o percurso inteiro — comissão, banca, avaliação, consolidação, ordem e
    divulgação —, feito pelos mesmos commands da aplicação. Semear a publicação por `INSERT`
    produziria uma linha que o sistema nunca teria aceitado, e a demonstração passaria a mostrar um
    estado inalcançável.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.divulgacao.models import PublicacaoResultado, SituacaoDivulgada

    saida = _executar(codigo="PS-TESTE-0010", numero="20", ano=2026)

    processo = ProcessoSeletivo.objects.get(institutional_code="PS-TESTE-0010")
    concluido = Edital.objects.get(processo=processo, number="70")
    assert concluido.status == Edital.Status.PUBLICADO

    ato = AtoDeOrdenacao.objects.get(edital=concluido)
    publicacao = PublicacaoResultado.objects.get(edital=concluido)
    assert publicacao.ato_id == ato.id
    assert publicacao.publicado_por == "paula.publicadora"
    # Desde a `054` o catálogo não traz designação no lugar do nome (FR-992): o nome fica vazio
    # até o Cefor fornecê-lo, e quem assinou se lê pelo cargo.
    assert publicacao.signatario_nome == ""
    assert publicacao.signatario_cargo.startswith("Diretora-Geral")
    assert publicacao.documento.bytes, "a demonstração precisa do documento oficial"

    # Quatro consideradas, três com posição e uma sem — é o que torna a fronteira visível.
    situacoes = SituacaoDivulgada.objects.filter(publicacao=publicacao)
    assert situacoes.count() == 4
    assert situacoes.filter(situacao=SituacaoDivulgada.Situacao.SEM_POSICAO).count() == 1
    conteudo = bytes(publicacao.conteudo_publico).decode()
    assert "DANIEL ROCHA" not in conteudo.upper(), (
        "quem não recebeu posição não é nomeado publicamente"
    )
    assert "ANA SILVA" in conteudo

    assert f"/selecoes/resultados/{publicacao.id}/" in saida

    # O `--ano` vale para os **dois** Editais: eles são do mesmo Processo, e um certame não tem
    # dois anos. Uma demonstração histórica ou futura precisa que os dois acompanhem o argumento.
    assert concluido.year == 2026
    assert (
        Edital.objects.filter(processo=processo).values_list("year", flat=True).distinct().count()
        == 1
    )


@pytest.mark.django_db(transaction=True)
def test_a_segregacao_de_funcoes_e_respeitada_pela_demonstracao():
    """A demonstração precisa passar pelas mesmas recusas do domínio, não contorná-las.

    Se elaborar, homologar e publicar fossem a mesma pessoa, o command recusaria — e uma
    demonstração que só funcionasse driblando a regra não demonstraria o sistema.
    """
    _executar(codigo="PS-TESTE-0002", numero="71", ano=2026)

    from processo_seletivo.publicacoes.models import Homologacao, RevisaoEdital

    revisao = RevisaoEdital.objects.filter(edital__number="71").latest("submitted_at")
    homologacao = Homologacao.objects.get(revisao=revisao)
    publicacao = Publicacao.objects.filter(edital__number="71", revisao=revisao).get()

    assert len({revisao.prepared_by, homologacao.homologated_by, publicacao.published_by}) == 3


@pytest.mark.django_db(transaction=True)
def test_repetir_o_mesmo_codigo_e_recusado_com_a_saida_explicada():
    """Não há como recriar: apagar a demonstração exigiria excluir Publicações.

    A Constituição proíbe e as triggers de imutabilidade recusam. O comando diz o que fazer em
    vez de falhar com erro de banco — e o teste existe porque havia uma flag `--recriar`
    declarada, documentada no `--help` e jamais lida pelo `handle`.
    """
    from django.core.management.base import CommandError

    _executar(codigo="PS-TESTE-0003", numero="72", ano=2026)

    with pytest.raises(CommandError, match="Use --codigo"):
        _executar(codigo="PS-TESTE-0003", numero="72", ano=2026)

    assert ProcessoSeletivo.objects.filter(institutional_code="PS-TESTE-0003").count() == 1


@pytest.mark.django_db(transaction=True)
def test_o_comando_nao_oferece_uma_flag_que_nao_poderia_cumprir():
    from django.core.management import get_commands, load_command_class

    comando = load_command_class(get_commands()["seed_demo"], "seed_demo")
    parser = comando.create_parser("manage.py", "seed_demo")

    assert "--recriar" not in parser.format_help()


@pytest.mark.django_db(transaction=True)
def test_duas_demonstracoes_convivem_com_codigos_distintos():
    """Cada demonstração tem **dois** Processos desde a `028`, e o sufixo `-R` os distingue.

    O segundo é o do ano seguinte, onde mora o Edital reaproveitado que o sistema impede de
    publicar. Ele é Processo próprio porque é outro certame — e porque este mesmo arquivo afirma,
    logo acima, que os Editais de um Processo compartilham o ano.
    """
    _executar(codigo="PS-TESTE-0004", numero="73", ano=2026)
    _executar(codigo="PS-TESTE-0005", numero="74", ano=2026)

    demonstracoes = ProcessoSeletivo.objects.filter(institutional_code__startswith="PS-TESTE-")
    assert demonstracoes.count() == 4
    assert set(demonstracoes.values_list("institutional_code", flat=True)) == {
        "PS-TESTE-0004",
        "PS-TESTE-0004-R",
        "PS-TESTE-0005",
        "PS-TESTE-0005-R",
    }


@pytest.mark.django_db(transaction=True)
def test_a_demonstracao_chega_ao_sorteio_constituido_e_verificavel():
    """O terceiro Edital fecha o ciclo da 021 pelos commands da aplicação (021, SC-006).

    **Pelos mesmos commands**, como o resto deste arquivo: congelar a relação, observar a ocorrência
    e constituir o ato — nesta ordem, que é a inversão que organiza a feature. Semear o sorteio por
    `INSERT` produziria um ato que a aplicação nunca teria aceitado, e a demonstração passaria a
    mostrar um estado que o sistema não sabe alcançar.
    """
    from processo_seletivo.classificacao.models import OrigemDaOrdem
    from processo_seletivo.sorteios.application.verificacao import verificar
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados, Sorteio

    _executar(codigo="PS-TESTE-0006", numero="20", ano=2026)

    sorteio = Sorteio.objects.get()
    relacao = RelacaoDeHabilitados.objects.get()

    assert sorteio.relacao_id == relacao.id
    assert sorteio.ato.origem == OrigemDaOrdem.SORTEIO
    assert relacao.quantidade == 7
    assert relacao.metodo_hash == sorteio.metodo_hash, "o ato roda sob o método comprometido"
    assert sorteio.semente_normalizada, "a semente nasceu do material observado"
    assert verificar(sorteio)["integro"] is True, "a demonstração passa na própria verificação"


@pytest.mark.django_db(transaction=True)
def test_a_relacao_da_demonstracao_e_congelada_antes_da_ocorrencia():
    """A ordem dos fatos, que é a feature: universo comprometido **antes** de a semente existir."""
    from processo_seletivo.sorteios.models import OcorrenciaDaFonte, RelacaoDeHabilitados

    _executar(codigo="PS-TESTE-0007", numero="21", ano=2026)

    relacao = RelacaoDeHabilitados.objects.get()
    ocorrencia = OcorrenciaDaFonte.objects.get()

    assert relacao.publicada_em < ocorrencia.observada_em


@pytest.mark.django_db(transaction=True)
@pytest.mark.usefixtures("em_dezembro_de_2026")
def test_a_demonstracao_contem_o_edital_reaproveitado_que_o_sistema_impede(monkeypatch):
    """O quarto Edital: o que **não** publica, e é isso que ele demonstra (028, FR-366, SC-119).

    É o cenário que a auditoria exploratória de 13/09/2026 mediu — o Edital 12/2027 criado a partir
    do 90/2026, que nascia com as nove etapas CONCLUÍDA e o cronograma do ano anterior já vencido, e
    seguia para a publicação sem que nada o acusasse.

    O teste exige as três coisas de uma vez, porque é assim que a pessoa as encontra: a etapa do
    Cronograma pendente, os três achados na conferência, e a publicação recusada.
    """
    from processo_seletivo.editais.domain.validation import (
        ATO_DE_PUBLICACAO,
        blocking_findings,
        validate_for_publication,
    )
    from processo_seletivo.interface.views import _estado_do_cronograma
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    _executar(codigo="PS-TESTE-0011", numero="61", ano=2026)

    seguinte = ProcessoSeletivo.objects.get(institutional_code="PS-TESTE-0011-R")
    reaproveitado = Edital.objects.get(processo=seguinte)

    assert reaproveitado.status == Edital.Status.EM_ELABORACAO, "ele não publica, e é o ponto"
    assert reaproveitado.year == 2027
    assert reaproveitado.cronograma.eventos.exists(), (
        "a cópia trouxe o cronograma da oferta anterior"
    )

    assert _estado_do_cronograma(reaproveitado) == "pendente"

    achados = validate_for_publication(edital_snapshot(reaproveitado), ato=ATO_DE_PUBLICACAO)
    codigos = {item.code for item in achados}
    assert {
        "schedule_event_in_past",
        "schedule_event_year_mismatch",
        "registration_period_closed",
    } <= codigos, sorted(codigos)
    assert "registration_period_closed" in {i.code for i in blocking_findings(achados)}


@pytest.mark.django_db(transaction=True)
def test_o_segundo_edital_encerra_as_inscricoes_por_retificacao_publicada():
    """A demonstração deixou de tomar o atalho que o sistema passou a recusar (028, FR-355).

    Publicar um Edital cujas inscrições já fecharam é publicar um certame que ninguém pode disputar
    — e nenhum Edital do mundo nasce assim. O prazo é aberto na publicação e encerrado depois, pelo
    ato que existe para isso; a demonstração passa a **mostrar** esse ato.
    """
    from processo_seletivo.inscricoes.domain.periodo import ENCERRADO, periodo_de_inscricoes

    saida = _executar(codigo="PS-TESTE-0012", numero="62", ano=2026)
    assert saida

    processo = ProcessoSeletivo.objects.get(institutional_code="PS-TESTE-0012")
    # O número do segundo Edital é derivado do primeiro pelo próprio comando.
    from processo_seletivo.processos.management.commands.seed_demo import _numero_do_segundo_edital

    concluido = Edital.objects.get(processo=processo, number=_numero_do_segundo_edital("62"))
    versao = VersaoConsolidada.objects.filter(edital=concluido).latest("materialized_at")

    assert periodo_de_inscricoes(versao.content, timezone.now(), suspensao=None).estado == ENCERRADO
    assert Retificacao.objects.filter(
        edital=concluido, status=Retificacao.Status.PUBLICADA
    ).exists(), "o prazo fechou por um ato, e o ato tem de estar no acervo"


@pytest.mark.django_db(transaction=True)
def test_o_quarto_edital_nao_ocupa_a_coordenada_do_primeiro_no_ano_seguinte():
    """A colisão que o review encontrou (#1), e que só aparece na segunda demonstração.

    O Edital reaproveitado nasce no ano **seguinte**, e `uq_edital_scope_number_year` é global ao
    escopo. Se ele reusasse o número do primeiro, a demonstração de 2026 ocuparia `(cefor, 01,
    2027)` — e a demonstração de 2027 com o mesmo `--numero` quebraria com erro de integridade no
    meio da semeadura, e não com a recusa explicada que o comando dá para código repetido.
    """
    _executar(codigo="PS-TESTE-0014", numero="01", ano=2026)

    seguinte = ProcessoSeletivo.objects.get(institutional_code="PS-TESTE-0014-R")
    reaproveitado = Edital.objects.get(processo=seguinte)

    assert reaproveitado.year == 2027
    assert reaproveitado.number != "01", "reusar o número do primeiro colide no ano seguinte"
    assert not Edital.objects.filter(number="01", year=2027).exists()


@pytest.mark.django_db(transaction=True)
def test_a_coordenada_ocupada_pula_o_quarto_edital_e_diz():
    """Quando a coordenada do ano seguinte já está tomada, o comando diz e segue.

    Abortar ali desfaria três Editais corretos por causa do quarto; semear sem conferir devolveria
    um erro de integridade no meio do log. É o mesmo desfecho que o comando já dá quando `--numero`
    não é numérico.

    **O bloqueio é montado à mão, e não por uma segunda demonstração.** Duas semeaduras com
    números aparentados colidem por motivos que nada têm com esta feature — os identificadores
    publicados embutem o número e não o ano, de modo que repetir `--numero` já era recusado antes.
    Montar o obstáculo direto isola o comportamento que este teste afirma.
    """
    from processo_seletivo.processos.management.commands.seed_demo import (
        ESCOPO,
        _numero_do_quarto_edital,
    )

    outro = ProcessoSeletivo.objects.create(
        institution_scope=ESCOPO,
        institutional_code="PS-TESTE-OCUPADO",
        title="Ocupa a coordenada do ano seguinte",
        status=ProcessoSeletivo.Status.EM_ELABORACAO,
        created_at=timezone.now(),
        last_changed_at=timezone.now(),
        created_by="teste",
    )
    Edital.objects.create(
        processo=outro,
        institution_scope=ESCOPO,
        number=_numero_do_quarto_edital("07"),
        year=2027,
        title="Edital que ocupa a vaga",
        created_at=timezone.now(),
        created_by="teste",
        last_edited_by="teste",
    )

    saida = _executar(codigo="PS-TESTE-0017", numero="07", ano=2026)

    assert "o quarto Edital, reaproveitado, não foi criado" in saida
    assert ProcessoSeletivo.objects.filter(institutional_code="PS-TESTE-0017").exists()
    assert not ProcessoSeletivo.objects.filter(institutional_code="PS-TESTE-0017-R").exists()
    assert Edital.objects.filter(processo__institutional_code="PS-TESTE-0017").count() == 3


@pytest.mark.django_db(transaction=True)
def test_o_resumo_enderec_a_o_edital_reaproveitado():
    """SC-119: ele tem de ser percorrível, e sem linha no resumo não era (#2 do review).

    Ele é o único Edital da demonstração que não publica, então não aparece em nenhuma das URLs
    públicas. Sem esta linha, chegar até ele exigia consultar o banco.
    """
    saida = _executar(codigo="PS-TESTE-0019", numero="09", ano=2026)

    seguinte = ProcessoSeletivo.objects.get(institutional_code="PS-TESTE-0019-R")
    reaproveitado = Edital.objects.get(processo=seguinte)

    assert "Reaproveitado" in saida
    assert str(reaproveitado.id) in saida
    assert f"/gestao/editais/{reaproveitado.id}/compor/cronograma" in saida


@pytest.mark.django_db(transaction=True)
def test_a_saida_do_comando_nao_traz_marcacao_de_markdown():
    """#3 do review: `**em elaboração**` saía com os asteriscos crus no terminal."""
    saida = _executar(codigo="PS-TESTE-0020", numero="11", ano=2026)

    assert "**" not in saida, "a saída é lida num terminal, e não renderizada"


@pytest.mark.django_db(transaction=True)
def test_o_log_nao_chama_o_quarto_edital_de_primeiro():
    """#4 do review: `_criar` afirmava "primeiro Edital" nos dois chamadores."""
    saida = _executar(codigo="PS-TESTE-0021", numero="13", ano=2026)

    assert saida.count("Criando Processo e primeiro Edital…") == 1
    assert "onde o Edital reaproveitado é composto" in saida


@pytest.mark.django_db
def test_em_producao_recusa_antes_de_gravar(settings):
    """Publicação é imutável: um Edital fictício publicado em produção não sai mais de lá."""
    settings.AMBIENTE_DE_PRODUCAO = True
    antes = {modelo: modelo.objects.count() for modelo in GRAVADOS}

    with pytest.raises(CommandError, match="não roda em produção"):
        _executar(codigo="PS-TESTE-0030", numero="15", ano=2026)

    assert {modelo: modelo.objects.count() for modelo in GRAVADOS} == antes
