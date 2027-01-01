"""A medição da jornada: o que se grava, o que se conta e o que se esquece (266)."""

import threading
import uuid
from datetime import timedelta

import pytest
from django.db import connection, connections
from django.urls import reverse

from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.jornada_de_inscricao import coleta
from processo_seletivo.jornada_de_inscricao.fechamento import PRAZO, fechar_as_paradas
from processo_seletivo.jornada_de_inscricao.leitura import numeros, retomadas
from processo_seletivo.jornada_de_inscricao.models import Comeco, JornadaDeInscricao, PassoPerdido
from tests.fixtures.jornada_de_inscricao import DOC, TEC, Pessoa, relogio_que_anda
from tests.fixtures.tempo import mais_rapida

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def relogio(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    with relogio_que_anda() as andando:
        yield andando


@pytest.fixture
def edital(relogio, selecao):
    return selecao


def chegaram(edital):
    return numeros(edital.pk).chegaram


# --- Onde cada uma para ---------------------------------------------------------------------------


def test_cada_etapa_conta_quem_chegou_a_ela(edital):
    Pessoa(edital).clicar()
    Pessoa(edital).clicar().pedir_codigo()
    Pessoa(edital).clicar().pedir_codigo().confirmar()
    Pessoa(edital).clicar().pedir_codigo().confirmar().completar_dados()
    Pessoa(edital).ate_abrir()
    Pessoa(edital).ate_abrir().enviar()

    lido = numeros(edital.pk)
    assert lido.chegaram == (6, 5, 4, 3, 2, 1)
    assert lido.nao_avancaram == (1, 1, 1, 1, 1)
    assert lido.medidas == lido.abertas == 2
    assert lido.dispensadas == (0,) * 6


def test_o_clique_repetido_e_o_codigo_reenviado_nao_somam(edital, relogio):
    pessoa = Pessoa(edital).clicar().clicar().clicar().pedir_codigo("errado@exemplo.test")
    relogio.andar(minutes=2)
    pessoa.pedir_codigo()
    relogio.andar(minutes=2)
    pessoa.pedir_codigo().confirmar()
    assert JornadaDeInscricao.objects.count() == 1
    assert chegaram(edital) == (1, 1, 1, 0, 0, 0)


def test_quem_troca_de_aparelho_depois_do_email_e_a_mesma_jornada(edital, relogio):
    pessoa = Pessoa(edital).clicar().pedir_codigo()
    relogio.andar(days=1)
    pessoa.outro_aparelho().ate_abrir()
    assert JornadaDeInscricao.objects.count() == 2
    assert chegaram(edital) == (1, 1, 1, 1, 1, 0)


def test_quem_troca_antes_do_email_conta_duas_e_isso_e_sabido(edital):
    Pessoa(edital).clicar().outro_aparelho().ate_abrir()
    assert chegaram(edital) == (2, 1, 1, 1, 1, 0)


def test_duas_vagas_sao_duas_jornadas(edital):
    pessoa = Pessoa(edital).ate_abrir(DOC).enviar(DOC)
    pessoa.clicar(TEC)
    lido = numeros(edital.pk)
    assert lido.chegaram == (2, 2, 2, 2, 2, 1)
    assert {perfil: (g.iniciadas, g.enviadas) for perfil, g in lido.por_perfil.items()} == {
        DOC: (1, 1),
        TEC: (1, 0),
    }


def test_a_segunda_vaga_clicada_antes_de_entrar_nao_ganha_etapa_que_nao_fez(edital):
    """O passo é da vaga a caminho da qual a pessoa entrou; a outra ganha só a conta."""
    pessoa = Pessoa(edital).clicar(TEC).clicar(DOC).pedir_codigo().confirmar()
    tecnico = JornadaDeInscricao.objects.get(perfil_id=TEC)
    assert (tecnico.email_em, tecnico.codigo_em) == (None, None)
    assert tecnico.pessoa == pessoa.conta.subject
    assert chegaram(edital) == (2, 1, 1, 0, 0, 0)


def test_o_computador_compartilhado_comeca_outra_jornada_depois_do_sair(edital):
    primeira = Pessoa(edital).ate_abrir().sair()
    segunda = Pessoa(edital)
    segunda.client = primeira.client
    segunda.clicar()
    assert chegaram(edital) == (2, 1, 1, 1, 1, 0)


def test_o_laboratorio_a_segunda_pessoa_nao_apaga_a_primeira(edital, relogio):
    """Quem parou no código não está logado, e não tem "Sair" a tocar."""
    primeira = Pessoa(edital).clicar().pedir_codigo()
    relogio.andar(minutes=5)
    segunda = Pessoa(edital)
    segunda.client = primeira.client
    segunda.ate_abrir()
    assert chegaram(edital) == (2, 2, 1, 1, 1, 0)


def test_o_laboratorio_a_vaga_de_quem_informou_o_email_nao_vira_de_outra_pessoa(edital, relogio):
    primeira = Pessoa(edital).clicar(TEC).pedir_codigo()
    relogio.andar(minutes=5)
    segunda = Pessoa(edital)
    segunda.client = primeira.client
    segunda.ate_abrir(DOC)
    assert JornadaDeInscricao.objects.get(perfil_id=TEC).pessoa == ""


def test_a_mesma_pessoa_que_volta_a_clicar_depois_do_email_continua_uma(edital, relogio):
    pessoa = Pessoa(edital).clicar().pedir_codigo()
    relogio.andar(days=1)
    pessoa.ate_abrir()
    assert JornadaDeInscricao.objects.count() == 2
    assert chegaram(edital) == (1, 1, 1, 1, 1, 0)


def test_o_codigo_barrado_pelo_limite_nao_apaga_que_o_email_foi_informado(edital, monkeypatch):
    from processo_seletivo.identidade.application import desafio

    monkeypatch.setattr(desafio, "LIMITE_POR_ORIGEM", 1)
    Pessoa(edital).clicar().pedir_codigo()
    Pessoa(edital).clicar().pedir_codigo()
    assert DesafioDeAcesso.objects.count() == 1
    assert chegaram(edital) == (2, 2, 0, 0, 0, 0)


def test_trocar_o_email_da_conta_nao_separa_os_aparelhos(edital, relogio):
    from processo_seletivo.identidade.models import CandidateEmail

    pessoa = Pessoa(edital).clicar().pedir_codigo()
    relogio.andar(minutes=5)
    pessoa.outro_aparelho().ate_abrir()
    CandidateEmail.objects.update(email_canonico="outro@exemplo.test")
    assert chegaram(edital) == (1, 1, 1, 1, 1, 0)


def test_a_conta_vazia_descartada_leva_a_jornada_para_a_que_fica(edital):
    pessoa = Pessoa(edital).entrar().clicar()
    coleta.juntou_as_contas(pessoa.conta.subject, "cand:a-que-fica")
    assert JornadaDeInscricao.objects.get().pessoa == "cand:a-que-fica"


# --- Quem já tinha conta --------------------------------------------------------------------------


def test_a_etapa_dispensada_nao_e_dita_como_feita(edital):
    pessoa = Pessoa(edital).ate_abrir(DOC)
    pessoa.clicar(TEC)
    do_tecnico = JornadaDeInscricao.objects.get(perfil_id=TEC)
    assert do_tecnico.ja_identificada and do_tecnico.comeco == Comeco.COMPLETO
    assert (do_tecnico.email_em, do_tecnico.codigo_em, do_tecnico.cadastro_em) == (None,) * 3
    assert numeros(edital.pk).dispensadas == (0, 1, 1, 1, 0, 0)


def test_a_vaga_clicada_antes_de_entrar_por_outra_foi_dispensada(edital):
    pessoa = Pessoa(edital).clicar(TEC).ate_abrir(DOC)
    pessoa.clicar(TEC)
    tecnico = JornadaDeInscricao.objects.get(perfil_id=TEC)
    assert (tecnico.email_em, tecnico.codigo_em, tecnico.ja_identificada) == (None, None, True)
    assert numeros(edital.pk).dispensadas == (0, 1, 1, 1, 0, 0)


def test_os_tres_comecos(edital, relogio):
    Pessoa(edital).ate_abrir()  # primeiro acesso
    antiga = Pessoa(edital).entrar()  # conta sem cadastro
    completa = Pessoa(edital).entrar().completar_dados()
    relogio.andar(days=3)
    antiga.outro_aparelho().ate_abrir()
    completa.outro_aparelho().clicar().pedir_codigo().confirmar()
    Pessoa(edital).clicar()

    por_comeco = numeros(edital.pk).por_comeco
    assert {comeco: grupo.iniciadas for comeco, grupo in por_comeco.items()} == {
        "": 1,
        Comeco.PRIMEIRO_ACESSO: 1,
        Comeco.INCOMPLETO: 1,
        Comeco.COMPLETO: 1,
    }
    # Provou o e-mail nesta jornada, e só o cadastro foi dispensado.
    assert numeros(edital.pk).dispensadas == (0, 0, 0, 1, 0, 0)


def test_quem_entrou_sem_vaga_e_logo_escolheu_ainda_e_primeiro_acesso(edital):
    Pessoa(edital).entrar().clicar()
    unica = JornadaDeInscricao.objects.get()
    assert (unica.comeco, unica.ja_identificada) == (Comeco.PRIMEIRO_ACESSO, True)
    assert chegaram(edital) == (1, 1, 1, 0, 0, 0)


def test_quem_entrou_por_outra_porta_depois_do_clique_nao_perde_etapa(edital):
    """Clicou, fechou, entrou pelo cabeçalho e voltou a clicar: o segundo clique completa."""
    pessoa = Pessoa(edital).clicar()
    sessao = pessoa.client.session
    sessao.pop("portal_acesso_destino")
    sessao.save()
    pessoa.entrar().clicar()
    assert JornadaDeInscricao.objects.count() == 1
    assert numeros(edital.pk).chegaram == (1, 1, 1, 0, 0, 0)
    assert numeros(edital.pk).dispensadas == (0, 1, 1, 0, 0, 0), "entrou, e não para esta vaga"


# --- Cancelar e refazer ---------------------------------------------------------------------------


def test_cancelar_e_refazer_e_uma_jornada_so(edital, relogio):
    pessoa = Pessoa(edital).ate_abrir().enviar()
    pessoa.cancelar()
    lido = numeros(edital.pk)
    assert (lido.enviadas, lido.canceladas, lido.refeitas, lido.ativas) == (1, 1, 0, 0)

    relogio.andar(minutes=5)
    pessoa.outro_aparelho().clicar().pedir_codigo().confirmar().clicar()
    lido = numeros(edital.pk)
    assert (lido.iniciadas, lido.enviadas, lido.refeitas, lido.ativas) == (1, 1, 0, 0)

    pessoa.enviar()
    lido = numeros(edital.pk)
    assert (lido.iniciadas, lido.enviadas) == (1, 1)
    assert (lido.canceladas, lido.refeitas, lido.ativas) == (1, 1, 1)


# --- O tempo --------------------------------------------------------------------------------------


def test_os_tres_tempos_e_a_retomada(edital, relogio):
    pessoa = Pessoa(edital).clicar()
    relogio.andar(minutes=10)
    pessoa.pedir_codigo().confirmar().completar_dados().clicar()
    relogio.andar(days=2)
    pessoa.enviar()
    Pessoa(edital).ate_abrir()

    lido = numeros(edital.pk)
    # O relógio do teste também anda sozinho: passa um instante de cada limite, e vai ao seguinte.
    assert lido.minutos_ate_abrir == (15,)
    assert lido.minutos_de_preenchimento == (3 * 24 * 60,)
    assert lido.minutos_ate_enviar == (3 * 24 * 60,)
    assert retomadas(edital.pk) == (1, 1)


# --- O fechamento ---------------------------------------------------------------------------------


def _de_tudo(edital, relogio):
    Pessoa(edital).clicar()
    Pessoa(edital).clicar().pedir_codigo()
    Pessoa(edital).clicar(TEC).pedir_codigo().confirmar()
    Pessoa(edital).ate_abrir()
    cancelou = Pessoa(edital).ate_abrir().enviar().cancelar()
    relogio.andar(minutes=5)
    cancelou.outro_aparelho().clicar().pedir_codigo().confirmar().clicar()
    dupla = Pessoa(edital).clicar().pedir_codigo()
    relogio.andar(minutes=90)
    dupla.outro_aparelho().ate_abrir().enviar()


def test_fechar_nao_muda_numero_nenhum_e_nao_deixa_ligacao(edital, relogio):
    _de_tudo(edital, relogio)
    antes = numeros(edital.pk)
    ligadas = set(JornadaDeInscricao.objects.values_list("pk", flat=True))
    relogio.andar(days=31)

    assert fechar_as_paradas() == len(ligadas)

    assert _comparavel(numeros(edital.pk)) == _comparavel(antes)
    assert not JornadaDeInscricao.objects.filter(fechada=False).exists()
    assert not ligadas & set(JornadaDeInscricao.objects.values_list("pk", flat=True))
    assert fechar_as_paradas() == 0
    assert _comparavel(numeros(edital.pk)) == _comparavel(antes)


def _comparavel(lido):
    """Sem a ordem das medidas de tempo, que não é promessa."""
    return {
        campo: sorted(valor) if campo.startswith("minutos") else valor
        for campo, valor in vars(lido).items()
        if campo != "por_comeco"
    } | {
        comeco: (grupo.iniciadas, grupo.enviadas, sorted(grupo.minutos_ate_enviar))
        for comeco, grupo in lido.por_comeco.items()
    }


def test_quem_ainda_anda_nao_se_fecha(edital, relogio):
    pessoa = Pessoa(edital).clicar().pedir_codigo()
    relogio.andar(days=8)
    pessoa.outro_aparelho().clicar().pedir_codigo()
    relogio.andar(days=25)
    assert fechar_as_paradas() == 0
    relogio.andar(days=6)
    assert fechar_as_paradas() == 2
    assert chegaram(edital) == (1, 1, 0, 0, 0, 0)


@pytest.mark.parametrize("volta", ["clicar", "pedir_codigo"])
def test_a_volta_na_mesma_sessao_adia_o_fechamento(edital, relogio, volta):
    """O prazo é do último sinal da pessoa, ainda que ela não tenha andado."""
    pessoa = Pessoa(edital).clicar()
    if volta == "pedir_codigo":
        pessoa.pedir_codigo()
    relogio.andar(days=8)
    getattr(pessoa, volta)()
    relogio.andar(days=25)
    assert fechar_as_paradas() == 0
    relogio.andar(days=6)
    assert fechar_as_paradas() == 1


def test_o_rascunho_espera_o_fim_das_inscricoes(edital, relogio, monkeypatch):
    """O Edital de período longo: a jornada de quem abriu e não enviou fica até poder ter fim."""
    from processo_seletivo.jornada_de_inscricao import fechamento

    pessoa = Pessoa(edital).ate_abrir()
    relogio.andar(days=45)
    monkeypatch.setattr(fechamento, "_pararam_de_receber", lambda ids, agora: set())
    assert fechar_as_paradas() == 0
    monkeypatch.undo()
    assert pessoa.inscricao().status == Inscricao.Status.RASCUNHO


def test_o_edital_que_ainda_recebe_segura_o_rascunho(edital):
    from django.utils import timezone

    from processo_seletivo.jornada_de_inscricao.fechamento import _pararam_de_receber

    agora = timezone.now()
    assert _pararam_de_receber([edital.pk], agora) == set()
    assert _pararam_de_receber([edital.pk], agora + timedelta(days=30)) == {edital.pk}


def test_quem_volta_depois_de_fechada_comeca_outra(edital, relogio):
    """O limite declarado: trinta dias parada, a jornada já não tem de quem ser."""
    pessoa = Pessoa(edital).clicar()
    relogio.andar(days=8)
    ha_muito = coleta.timezone.now() - PRAZO - timedelta(days=1)
    JornadaDeInscricao.objects.update(clicou_em=ha_muito, movimento_em=ha_muito)
    assert fechar_as_paradas() == 1
    pessoa.clicar()
    assert chegaram(edital)[0] == 2


def test_o_banco_recusa_a_fechada_com_pessoa(edital):
    from django.db import IntegrityError, transaction

    Pessoa(edital).clicar()
    with pytest.raises(IntegrityError, match="ck_jornada_fechada_sem_pessoa"), transaction.atomic():
        JornadaDeInscricao.objects.update(fechada=True, etapa=0)


def test_o_fechamento_que_cai_no_meio_nao_muda_nada(edital, relogio, monkeypatch):
    _de_tudo(edital, relogio)
    antes = _comparavel(numeros(edital.pk))
    relogio.andar(days=31)

    def cai(*_, **__):
        raise RuntimeError

    monkeypatch.setattr(JornadaDeInscricao.objects.__class__, "bulk_create", cai)
    with pytest.raises(RuntimeError):
        fechar_as_paradas()
    monkeypatch.undo()
    assert _comparavel(numeros(edital.pk)) == antes
    assert not JornadaDeInscricao.objects.filter(fechada=True).exists()


def test_o_pedido_de_codigo_apagado_nao_tira_a_etapa(edital):
    Pessoa(edital).clicar().pedir_codigo()
    DesafioDeAcesso.objects.all().delete()
    assert chegaram(edital) == (1, 1, 0, 0, 0, 0)


def test_a_limpeza_diaria_fecha(edital, relogio, capsys):
    from django.core.management import call_command

    Pessoa(edital).clicar()
    relogio.andar(days=31)
    call_command("limpar_registros_expirados", banco=connection.settings_dict["NAME"])
    assert "1 ligações entre pessoa e jornada" in capsys.readouterr().out


@pytest.mark.skipif(connection.vendor != "postgresql", reason="a trava é do PostgreSQL")
def test_duas_limpezas_ao_mesmo_tempo_nao_contam_em_dobro(edital, relogio):
    _de_tudo(edital, relogio)
    antes = _comparavel(numeros(edital.pk))
    relogio.andar(days=31)
    fechadas, juntas = [], threading.Barrier(2)

    def fechar():
        try:
            juntas.wait(10)
            fechadas.append(fechar_as_paradas())
        finally:
            connections.close_all()

    limpezas = [threading.Thread(target=fechar) for _ in range(2)]
    for limpeza in limpezas:
        limpeza.start()
    for limpeza in limpezas:
        limpeza.join()
    assert sorted(fechadas) == [0, 8]
    assert _comparavel(numeros(edital.pk)) == antes


# --- Nunca atrapalhar -----------------------------------------------------------------------------


def test_desligada_nada_se_grava_e_a_jornada_segue(edital, settings):
    settings.JORNADA_DE_INSCRICAO = False
    pessoa = Pessoa(edital).ate_abrir()
    assert pessoa.inscricao()
    assert not JornadaDeInscricao.objects.exists()
    assert coleta.CHAVE not in pessoa.client.session


def test_a_falha_ao_gravar_nao_chega_a_pessoa_e_aparece_na_cobertura(edital, monkeypatch):
    Pessoa(edital).ate_abrir().enviar()
    with monkeypatch.context() as quebrado:
        quebrado.setattr(coleta, "JornadaDeInscricao", None)
        sem_medicao = Pessoa(edital).ate_abrir()
    assert sem_medicao.inscricao()
    lido = numeros(edital.pk)
    assert (lido.abertas, lido.medidas, lido.cobertura_basta) == (2, 1, False)
    # Os dois cliques dela. Os outros passos não tinham jornada a que pertencer.
    assert (
        list(PassoPerdido.objects.values_list("edital_id", "passo")) == [(edital.pk, "clicou")] * 2
    )


def test_o_registro_da_falha_nao_repete_dado(edital, monkeypatch):
    anotados = []

    class Quebrado:
        @property
        def objects(self):
            raise RuntimeError("maria@exemplo.test")

    monkeypatch.setattr(coleta, "JornadaDeInscricao", Quebrado())
    monkeypatch.setattr(
        coleta.logger, "error", lambda texto, *args, **extra: anotados.append((texto % args, extra))
    )
    Pessoa(edital).clicar()
    assert anotados == [
        (
            "O passo da jornada não foi gravado (RuntimeError).",
            {"extra": {"code": "jornada_nao_gravada", "operation": "clicou"}},
        )
    ]


@pytest.mark.skipif(connection.vendor != "postgresql", reason="a trava é do PostgreSQL")
def test_com_a_tabela_travada_a_pessoa_segue_em_menos_de_um_segundo(edital):
    travou, solta, respostas = threading.Event(), threading.Event(), []

    def travar():
        from django.db import transaction

        try:
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(
                    f"LOCK TABLE {JornadaDeInscricao._meta.db_table} IN ACCESS EXCLUSIVE MODE"
                )
                travou.set()
                solta.wait(10)
        finally:
            connections.close_all()

    outra = threading.Thread(target=travar)
    outra.start()
    try:
        assert travou.wait(10)
        # Sem o limite da gravação, cada clique esperaria os 10 s da trava.
        durou, cliques = mais_rapida(
            lambda: respostas.append(
                Pessoa(edital).client.post(reverse("portal:inscrever", args=[edital.id, DOC]))
            ),
            teto=1,
        )
        ainda_travada = outra.is_alive()
    finally:
        solta.set()
        outra.join()
    assert [r.status_code for r in respostas] == [302] * cliques
    assert ainda_travada, "o clique esperou a trava acabar"
    assert durou < 1
    assert not JornadaDeInscricao.objects.exists()
    assert numeros(edital.pk).perdas.quantas == cliques, "ela não abriu, e mesmo assim consta"


@pytest.mark.parametrize("vaga", ["edital", "perfil"])
def test_endereco_inventado_nao_e_jornada(edital, vaga):
    inventado = uuid.uuid4()
    args = [inventado, DOC] if vaga == "edital" else [edital.id, inventado]
    Pessoa(edital).client.post(reverse("portal:inscrever", args=args))
    assert not JornadaDeInscricao.objects.exists()


def test_o_clique_depois_do_prazo_nao_e_jornada(edital, relogio):
    relogio.andar(days=12)
    Pessoa(edital).clicar()
    assert not JornadaDeInscricao.objects.exists()


def test_a_sessao_guarda_no_maximo_vinte_vagas(edital):
    sessao = {coleta.CHAVE: {f"a:{n}": str(uuid.uuid4()) for n in range(20)}}
    coleta.clicou(sessao, (edital.pk, DOC), recebe=lambda: True)
    assert len(sessao[coleta.CHAVE]) == coleta.VAGAS_POR_SESSAO
    assert f"{edital.pk}:{DOC}" in sessao[coleta.CHAVE]
