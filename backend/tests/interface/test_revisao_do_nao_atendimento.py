"""A revisão do não atendimento pela tela: da providência ao portal e ao histórico (212)."""

import html
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import (
    Convocacao,
    DesfechoDaConvocacao,
    RevisaoDoNaoAtendimento,
)
from processo_seletivo.processos.models import Edital
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.candidato import identificar as entrar_no_portal
from tests.fixtures.corte import MARCO as MARCO_DO_CORTE
from tests.fixtures.documentos_da_convocacao import FICHA, apresentar, documentos_do_bolsista
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.renuncia import identidade_de
from tests.fixtures.revisao import MOTIVO, como_antes_da_211, confirmar, dar_por_ausente, rever
from tests.fixtures.sorteio import LISTA_PPI, MARCO
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_do_texto import _bloco, _campos_da_conferencia, _seguir
from tests.interface.test_renuncia_na_convocacao import formulario

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def carlos(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


@pytest.fixture
def quem_enviou(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Quem tinha enviado o documento e foi dado por ausente, como antes da `211`."""
    from types import SimpleNamespace

    fx = SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )
    cenario = jornada.certame(fx, prefixo="212-tela", documentos=documentos_do_bolsista())
    pessoa, convocacao = jornada.convocar(cenario, gestor, letra="212t")
    apresentar(pessoa, convocacao, FICHA)
    return SimpleNamespace(
        edital=cenario[0],
        pessoa=pessoa,
        convocacao=convocacao,
        desfecho=como_antes_da_211(cenario[0], gestor, convocacao),
    )


@pytest.fixture
def curso(gestor, api_client, manager_headers, process_payload):
    return montar_duas_listas(gestor, api_client, manager_headers, process_payload, prefixo="212t")


def pagina_de(client, convocacao, marco=MARCO):
    destino = reverse(
        "interface:convocacao-da-pessoa", args=[convocacao.edital_id, marco, convocacao.id]
    )
    lista = {"lista": convocacao.lista_id} if convocacao.lista_id else {}
    return client.get(destino, lista).content.decode()


def texto(pagina):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", pagina)).split())


def decidir(client, desfecho, marco=MARCO, *, marcada=False, **mudado):
    """Da página da pessoa à confirmação. Devolve a conferência e a página depois do ato."""
    acao, campos = formulario(pagina_de(client, desfecho.convocacao, marco), "sem-efeito")
    campos = {**campos, "hipotese": "ERRO", "motivo": MOTIVO, **mudado}
    conferencia = _seguir(client, client.post(acao, campos))
    acao, campos = _campos_da_conferencia(conferencia)
    ciencia = {"ciencia_da_vaga": "1"} if marcada else {}
    resposta = client.post(acao, {**campos, **ciencia, "etapa": "confirmar"})
    return conferencia, _seguir(client, resposta)


class TestAProvidencia:
    def _centro(self, client, edital):
        return texto(client.get(reverse("interface:detalhe", args=[edital.id])).content.decode())

    def test_aparece_e_some_com_a_revisao(self, client, seletor_ligado, gestor, quem_enviou):
        """FR-11620, US3.1: no Centro, em Minhas atividades e no quadro, com o caminho até ela.

        Pela presidência: com ela ativa, a condução não é do Gestor (196, Q-MA-1).
        """
        identificar(client, "maria", [])
        minhas = reverse("interface:minhas-etapas")
        rever_uma = "Rever 1 não atendimento de quem enviou algo"

        assert rever_uma in self._centro(client, quem_enviou.edital)
        pagina = client.get(minhas).content.decode()
        assert rever_uma in texto(pagina)
        [caminho] = set(re.findall(r'href="([^"]*passo=rever[^"]*)"', pagina))
        assert f"/convocacao/{quem_enviou.convocacao.id}" in caminho
        relacao = reverse("interface:convocacao", args=[quem_enviou.edital.id, MARCO_DO_CORTE])
        quadro = client.get(relacao, {"passo": "rever"}).content.decode()
        assert quem_enviou.pessoa.protocolo in quadro
        assert "não atendimento a rever: a pessoa tinha enviado algo" in quadro

        rever(gestor, quem_enviou.desfecho, hipotese="RESPONDEU")

        assert "Rever 1" not in self._centro(client, quem_enviou.edital)
        assert "Rever 1" not in texto(client.get(minhas).content.decode())

    def test_confirmado_sai_da_lista_sem_mudar_de_efeito(self, carlos, quem_enviou):
        """US3.2, FR-11621."""
        pagina = pagina_de(carlos, quem_enviou.convocacao, MARCO_DO_CORTE)
        assert "a pessoa já tinha enviado algo do que foi pedido" in pagina
        assert "O candidato não o lê." in pagina
        acao, campos = formulario(pagina, "confirmar")

        depois = _seguir(carlos, carlos.post(acao, {**campos, "motivo": "Era de outro Edital."}))

        assert "Não atendimento relido e mantido" in depois
        assert "Motivo: Era de outro Edital." in depois
        assert "O registro está certo" not in depois
        assert "Rever 1" not in self._centro(carlos, quem_enviou.edital)
        assert RevisaoDoNaoAtendimento.objects.get().decisao == "CONFIRMADO"

    def test_o_nao_atendimento_de_quem_nada_enviou_nao_e_cobrado(self, carlos, curso):
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-t")

        pagina = pagina_de(carlos, desfecho.convocacao)

        # O formulário existe, e a hipótese de quem respondeu não.
        assert "Tornar sem efeito o não atendimento" in pagina
        assert "A pessoa tinha respondido" not in pagina
        assert "O registro está certo" not in pagina
        assert "Rever 1" not in self._centro(carlos, curso.edital)

    def test_a_reaberta_sem_vencimento_tambem_se_decide(
        self, client, seletor_ligado, gestor, curso
    ):
        """Sem data, ela ficava à espera do candidato, em "nada a fazer até a data", para sempre."""
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-t")
        rever(gestor, desfecho)
        identificar(client, "maria", [])

        minhas = texto(client.get(reverse("interface:minhas-etapas")).content.decode())
        pagina = texto(pagina_de(client, desfecho.convocacao))

        assert "Decidir 1 convocação" in minhas
        assert "convocação vencida" not in minhas
        assert "Resposta de 1 convocação" not in minhas
        assert "a comissão reabriu esta convocação, e ela não tem vencimento" in pagina

    def test_a_reaberta_pede_decisao_e_nao_o_mesmo_registro(
        self,
        client,
        seletor_ligado,
        gestor,
        api_client,
        manager_headers,
        process_payload,
        raiz_de_arquivos,
    ):
        """O Centro convidava a repetir, em conjunto, o registro que se acabou de rever."""
        from types import SimpleNamespace

        from tests.integration.convocacao.test_lote_pela_resposta import gesto, previa, vencida

        fx = SimpleNamespace(
            gestor=gestor,
            api_client=api_client,
            manager_headers=manager_headers,
            process_payload=process_payload,
        )
        cenario = jornada.certame(fx, prefixo="212-re", documentos=documentos_do_bolsista())
        _, convocacao = jornada.convocar(cenario, gestor, letra="212r")
        with vencida():
            gesto(cenario[0], gestor, previa(cenario[0])["assinatura"])
            rever(gestor, DesfechoDaConvocacao.objects.get())
            identificar(client, "maria", [])
            centro = self._centro(client, cenario[0])
            pagina = texto(pagina_de(client, convocacao, MARCO_DO_CORTE))
            relacao = reverse("interface:convocacao", args=[cenario[0].id, MARCO_DO_CORTE])
            quadro = texto(client.get(relacao, {"passo": "decidir"}).content.decode())

        assert "Registrar o não atendimento de" not in centro
        assert "Decidir 1 convocação vencida" in centro
        assert "Decidir: a comissão reabriu esta convocação" in pagina
        assert "reaberta pela comissão" in quadro


class TestAConferencia:
    def test_com_a_vaga_livre_diz_que_ela_volta_e_nao_pede_ciencia(self, carlos, quem_enviou):
        conferencia, depois = decidir(
            carlos, quem_enviou.desfecho, MARCO_DO_CORTE, hipotese="RESPONDEU"
        )

        lido = _bloco(conferencia)
        assert "Tornar sem efeito o não atendimento de" in lido
        assert "a pessoa volta a contar entre as vagas" in lido
        assert "Ninguém foi chamado para esta lista depois do registro." in lido
        assert "foi tornado sem efeito em" in lido and "Recolhido em “Motivo da revisão”" in lido
        assert "ciencia_da_vaga" not in conferencia
        # O ato devolve, e não retira: a confirmação fica na cor comum (FR-12766).
        assert (
            "perigoso" not in conferencia.split('id="conferir-o-texto"')[1].split("</section>")[0]
        )
        assert "A convocação voltou a ficar em aberto, com o prazo de antes." in depois
        assert "Registrar desfecho" in depois
        assert "Não atendimento tornado sem efeito." in depois
        assert RevisaoDoNaoAtendimento.objects.get().hipotese == "RESPONDEU"

    def test_com_a_vaga_ja_dada_mostra_as_duas_e_exige_a_ciencia(self, carlos, curso):
        """US2, UX-3201: quem volta, quem foi chamada, e quantas pessoas para quantas vagas."""
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-t")
        proxima = next(i for i in curso.fila(LISTA_PPI) if i != curso.pessoa)
        ato = curso.chamar(LISTA_PPI, proxima, chave="212-t-2", justifica_precedencia=True)
        outra = Convocacao.objects.get(id=ato["id"]).inscricao

        conferencia, depois = decidir(carlos, desfecho)

        lido = _bloco(conferencia)
        assert f"{outra.nome} · {outra.protocolo}, convocada em" in lido
        assert "Continua como está." in lido
        assert "a lista fica com 2 pessoas para 1 vaga" in lido
        assert "Sei que ficam 2 pessoas para 1 vaga" in lido
        assert "Confirme que sabe que falta vaga para todos." in depois
        assert not RevisaoDoNaoAtendimento.objects.exists()

        _, depois = decidir(carlos, desfecho, marcada=True)

        assert "Esta lista ficou com 2 pessoas para 1 vaga." in texto(depois)
        convocacao = reverse("interface:convocacao", args=[curso.edital.id, MARCO])
        lida = texto(carlos.get(convocacao, {"lista": LISTA_PPI}).content.decode())
        assert "Há 1 pessoa a mais do que as vagas desta lista" in lida
        assert "cada vaga deste recorte já tem alguém" not in lida

    def test_as_duas_aceitas_a_ocupacao_e_o_historico_dizem_o_excesso(self, carlos, curso, gestor):
        """FR-11613: "0 a ocupar" nunca sozinho."""
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-t")
        proxima = next(i for i in curso.fila(LISTA_PPI) if i != curso.pessoa)
        ato = curso.chamar(LISTA_PPI, proxima, chave="212-t-2", justifica_precedencia=True)
        rever(gestor, desfecho, ciencia_da_vaga=True)
        for indice, convocacao in enumerate((ato["id"], desfecho.convocacao_id)):
            curso.desfechar(convocacao, nomes.ACEITE, chave=f"212-t-a-{indice}")

        ocupacao = carlos.get(reverse("interface:ocupacao", args=[curso.edital.id, MARCO]))
        assert "Esta lista tem 1 pessoa além das vagas dela" in texto(ocupacao.content.decode())
        historico = reverse("interface:ocupacao-historico", args=[curso.edital.id, MARCO])
        lido = texto(carlos.get(historico, {"lista": LISTA_PPI}).content.decode())
        assert "1 Além das vagas" in lido
        centro = carlos.get(reverse("interface:detalhe", args=[curso.edital.id]))
        assert "1 pessoa a mais do que as vagas" in texto(centro.content.decode())

    def test_outra_pessoa_reviu_antes(self, carlos, gestor, quem_enviou):
        acao, campos = formulario(
            pagina_de(carlos, quem_enviou.convocacao, MARCO_DO_CORTE), "sem-efeito"
        )
        rever(gestor, quem_enviou.desfecho)

        depois = _seguir(carlos, carlos.post(acao, {**campos, "hipotese": "ERRO", "motivo": "x"}))

        assert "já foi tornado sem efeito em" in depois

    def test_o_que_impede_e_dito_no_lugar_do_formulario(self, carlos, curso):
        curso.vagar_a_ampla()
        desfecho = dar_por_ausente(curso, LISTA_PPI, curso.pessoa, chave="212-t")
        curso.chamar(None, curso.pessoa, chave="212-t-2", justifica_precedencia=True)

        pagina = pagina_de(carlos, desfecho.convocacao)

        assert "Este registro não pode ser tornado sem efeito agora." in pagina
        assert "convocação em aberto pela lista Ampla concorrência" in pagina
        assert "sem-efeito" not in pagina

    def test_quem_so_consulta_le_e_nao_reve(self, client, seletor_ligado, quem_enviou):
        identificar(client, "alba", ["auditor"])

        pagina = pagina_de(client, quem_enviou.convocacao, MARCO_DO_CORTE)

        assert "a pessoa já tinha enviado algo do que foi pedido" in pagina
        assert "sem-efeito" not in pagina and "Manter o registro" not in pagina
        for rota in ("tornar-nao-atendimento-sem-efeito", "confirmar-nao-atendimento"):
            destino = reverse(
                f"interface:{rota}",
                args=[quem_enviou.edital.id, MARCO_DO_CORTE, quem_enviou.desfecho.id],
            )
            assert client.post(destino, {"motivo": "x"}).status_code in (403, 404)
        assert not RevisaoDoNaoAtendimento.objects.exists()


def test_o_historico_mostra_os_atos_em_ordem(carlos, gestor, quem_enviou):
    """FR-11623: o registro, a confirmação, a revisão e o que veio depois."""
    confirmar(gestor, quem_enviou.desfecho)
    rever(gestor, quem_enviou.desfecho, hipotese="RESPONDEU")
    from tests.fixtures.documentos_da_convocacao import desfechar

    desfechar(quem_enviou.edital, gestor, quem_enviou.convocacao, nomes.INDEFERIMENTO, "212-fim")

    lido = texto(
        carlos.get(
            reverse("interface:convocacao-historico", args=[quem_enviou.edital.id, MARCO_DO_CORTE])
        ).content.decode()
    )

    secao = lido.split("Não atendimentos revistos")[1]
    ordem = [
        secao.index(parte)
        for parte in (
            "Não atendimento à convocação, registrado por",
            "relido e mantido por",
            "tornado sem efeito por",
            "Indeferimento, registrado por",
        )
    ]
    assert ordem == sorted(ordem)


def test_a_trilha_diz_os_dois_atos_em_palavras(client, seletor_ligado, gestor, quem_enviou):
    confirmar(gestor, quem_enviou.desfecho)
    rever(gestor, quem_enviou.desfecho)
    identificar(client, "alba", ["auditor"])

    pagina = client.get(
        reverse("interface:auditoria", args=[quem_enviou.edital.id])
    ).content.decode()

    assert "Não atendimento tornado sem efeito" in pagina
    assert "Não atendimento relido e mantido" in pagina
    assert "CONVOCACAO_NAO_ATENDIMENTO" not in pagina


class TestOPortal:
    def _ler(self, client, pessoa):
        entrar_no_portal(client, identidade_de(pessoa))
        return client.get(reverse("portal:convocacao", args=[pessoa.id])).content.decode()

    def test_a_pessoa_le_que_mudou_sem_promessa(self, client, gestor, quem_enviou):
        """US4, FR-11622, UX-3202: antes, reaberta e depois do novo desfecho."""
        pessoa = quem_enviou.pessoa
        assert "tornado sem efeito" not in self._ler(client, pessoa)

        rever(gestor, quem_enviou.desfecho, hipotese="RESPONDEU")

        hoje = f"{timezone.localdate():%d/%m/%Y}"
        lido = texto(self._ler(client, pessoa))
        assert (
            f"O registro de que você não atendeu a esta convocação, de {hoje}, foi tornado sem "
            f"efeito em {hoje}. A comissão vai analisar a sua convocação" in lido
        )
        assert MOTIVO in lido
        assert "Convocação não atendida" not in lido
        aviso = lido.split("O registro de que você não atendeu")[1].split(MOTIVO)[0]
        assert "vaga" not in aviso

        from tests.fixtures.documentos_da_convocacao import desfechar

        desfechar(
            quem_enviou.edital, gestor, quem_enviou.convocacao, nomes.INDEFERIMENTO, "212-fim"
        )
        lido = texto(self._ler(client, pessoa))
        assert "Indeferido na convocação" in lido
        assert "tornado sem efeito" not in lido

    @pytest.mark.parametrize(
        ("desligar", "porque"),
        [("processo", "Este processo seletivo terminou"), ("edital", "Este Edital foi cancelado")],
    )
    def test_terminado_o_certame_ninguem_promete_analise(
        self, client, gestor, quem_enviou, desligar, porque
    ):
        rever(gestor, quem_enviou.desfecho, hipotese="RESPONDEU")
        if desligar == "processo":
            jornada.encerrar_o_processo(quem_enviou.edital)
        else:
            Edital.objects.filter(id=quem_enviou.edital.id).update(status="CANCELADO")

        lido = texto(self._ler(client, quem_enviou.pessoa))

        assert f"{porque}, e nenhum outro resultado será registrado nesta convocação." in lido
        assert "A comissão vai analisar a sua convocação" not in lido

    def test_a_confirmacao_nao_chega_a_pessoa(self, client, gestor, quem_enviou):
        confirmar(gestor, quem_enviou.desfecho, motivo="Só para a comissão.")

        lido = self._ler(client, quem_enviou.pessoa)

        assert "Convocação não atendida" in lido
        assert "Só para a comissão." not in lido


def test_o_inventario_esquece_o_que_a_comissao_releu(gestor, quem_enviou):
    from tests.integration.convocacao.test_inventariar_desfechos_sem_lastro import rodar

    assert quem_enviou.pessoa.protocolo in rodar()
    confirmar(gestor, quem_enviou.desfecho)
    assert quem_enviou.pessoa.protocolo not in rodar()
    assert DesfechoDaConvocacao.objects.count() == 1
