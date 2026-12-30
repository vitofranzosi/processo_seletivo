"""O caminho do candidato até a convocação e o Requerimento de Matrícula (059).

**A tela existia; o caminho, não.** A `019` criou a convocação do candidato escrevendo que ele *"não
deve depender da caixa de entrada para saber que foi chamado"*, e nenhuma tela do portal levava a
ela. A `029` criou o requerimento pedido *na convocação*, e nenhuma tela levava a ele. A mensagem
mandava a pessoa a "Minhas inscrições", que dizia só "Acompanhar".

Os testes aqui são de tela e de destino: **o texto certo, e o `href` certo**. Uma indicação sem
link, ou um link para a inscrição errada, passaria por qualquer verificação de domínio.
"""

import re
from datetime import timedelta
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.portal.identidade import CHAVE_SESSAO
from processo_seletivo.requerimentos.application import preencher
from tests.fixtures.candidato import MARIA
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture
def certame(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """O cenário da `019`: o Edital **não** pede o requerimento."""
    return montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="portal-059"
    )


@pytest.fixture
def certame_na_convocacao(
    db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """O mesmo cenário, com o Edital pedindo o requerimento **na convocação** — o 69 e o 46.

    O gancho declara antes de o conteúdo congelar, que é o único momento em que dá: depois da
    publicação o conteúdo é imutável. É a forma de `test_portal_sucessao.py`.
    """
    from tests.fixtures.publicacao import publish_original
    from tests.fixtures.requerimento import declarar

    def publicar_declarando(api_client, manager_headers, process_payload, *, draft=None):
        return publish_original(
            api_client,
            manager_headers,
            process_payload,
            draft=draft,
            antes_de_submeter=declarar("AT_CALL"),
        )

    return montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="portal-059-req",
        publicar=publicar_declarando,
    )


def entrar_como(client, inscricao):
    registro, _ = CandidateIdentity.objects.get_or_create(
        subject=inscricao.identity_subject, defaults={"created_at": timezone.now()}
    )
    sessao = client.session
    sessao[CHAVE_SESSAO] = str(registro.pk)
    sessao.save()


def primeira_da_fila(edital, inscricoes):
    """A inscrição que a fila chama primeiro — a fila guarda identificadores, e não linhas."""
    alvo = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["fila"][0]
    return next(i for i in inscricoes if i.id == alvo)


def convocada(certame, gestor, client, chave, **kwargs):
    edital, _, inscricoes = certame
    pessoa = primeira_da_fila(edital, inscricoes)
    declarado = convocar(edital, gestor, pessoa.id, idempotency_key=chave, **kwargs)
    entrar_como(client, pessoa)
    return pessoa, declarado


def comunicar(edital, gestor, convocacao_id, chave):
    from processo_seletivo.convocacao.application.comunicar import comunicar as emitir

    return emitir(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocacao_id,
        idempotency_key=chave,
        correlation_id="teste-059",
    )


def responder(edital, gestor, convocacao_id, chave, especie=nomes_da_convocacao.ACEITE):
    return desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocacao_id,
        especie=especie,
        fundamento="Manifestação registrada em processo.",
        idempotency_key=chave,
        correlation_id="teste-059",
    )


def visivel(resposta):
    """O que a pessoa lê — sem a folha de estilo do `base.html`, cuja prosa cita o domínio."""
    corpo = resposta.content.decode()
    return re.sub(r"<style.*?</style>", " ", corpo, flags=re.S)


def item_da_lista(client, inscricao):
    """O `<li>` da inscrição em "Minhas inscrições" — a asserção é sobre **aquele** item."""
    pagina = visivel(client.get(reverse("portal:inscricoes")))
    itens = re.findall(r'<li class="selecao">.*?</li>', pagina, flags=re.S)
    destino = reverse("portal:inscricao", args=[inscricao.id])
    (item,) = [i for i in itens if f'href="{destino}"' in i]
    return item


def acao_principal(item):
    (acao,) = re.findall(r'<a class="principal" href="([^"]+)">([^<]+)</a>', item)
    return acao


class TestMinhasInscricoes:
    """`US1`, `FR-1089` a `FR-1091`."""

    def test_a_convocacao_aberta_e_indicada_e_leva_a_tela_dela(self, client, certame, gestor):
        edital, _, _ = certame
        pessoa, declarado = convocada(certame, gestor, client, "l-aberta")
        comunicar(edital, gestor, declarado["id"], "l-aberta-com")

        item = item_da_lista(client, pessoa)

        assert "Convocação aberta" in item
        assert acao_principal(item) == (
            reverse("portal:convocacao", args=[pessoa.id]),
            "Ver convocação",
        )
        assert reverse("portal:acompanhamento", args=[pessoa.id]) in item, (
            "o acompanhamento continua alcançável a partir do item (D-003)"
        )

    def test_antes_do_envio_a_convocacao_ja_e_indicada(self, client, certame, gestor):
        """O portal é o lugar onde a informação está sempre — inclusive antes da mensagem."""
        pessoa, _ = convocada(certame, gestor, client, "l-sem-envio")

        item = item_da_lista(client, pessoa)

        assert "Convocação aberta" in item
        assert acao_principal(item)[1] == "Ver convocação"

    def test_com_o_vencimento_decorrido_diz_o_prazo_e_mantem_a_acao(self, client, certame, gestor):
        """O vencimento não decide nada sozinho (`FR-274`): a ação é a mesma, e só a frase muda.

        "Convocação aberta" chamava a pessoa para o que ela já não podia fazer (FR-1089, revista em
        23/12/2026).
        """
        edital, _, _ = certame
        pessoa, declarado = convocada(
            certame,
            gestor,
            client,
            "l-vencida",
            vencimento=timezone.now() + timedelta(minutes=1),
        )
        comunicar(edital, gestor, declarado["id"], "l-vencida-com")

        from unittest import mock

        depois = timezone.now() + timedelta(days=2)
        with mock.patch("django.utils.timezone.now", return_value=depois):
            item = item_da_lista(client, pessoa)

        assert "Prazo da convocação encerrado" in item
        assert "Convocação aberta" not in item
        assert acao_principal(item) == (
            reverse("portal:convocacao", args=[pessoa.id]),
            "Ver convocação",
        )

    def test_sem_convocacao_o_item_fica_como_estava(self, client, certame):
        _, _, inscricoes = certame
        pessoa = inscricoes[0]
        entrar_como(client, pessoa)

        item = item_da_lista(client, pessoa)

        assert "Convocação" not in item
        assert acao_principal(item) == (
            reverse("portal:acompanhamento", args=[pessoa.id]),
            "Acompanhar",
        )

    def test_a_concluida_vira_nota_e_a_acao_volta_a_ser_acompanhar(self, client, certame, gestor):
        """`FR-1091`, `D-004`: quem volta meses depois vê o que se registrou sem abrir nada."""
        edital, _, _ = certame
        pessoa, declarado = convocada(certame, gestor, client, "l-concluida")
        responder(edital, gestor, declarado["id"], "l-concluida-desf")

        item = item_da_lista(client, pessoa)

        assert "Convocação aberta" not in item
        # O rótulo da FR-1172 da `063`, e não a espécie crua (156, FR-6405).
        assert "Convocação: Vaga confirmada" in item
        assert acao_principal(item) == (
            reverse("portal:acompanhamento", args=[pessoa.id]),
            "Acompanhar",
        )

    def test_a_mensagem_aponta_a_convocacao_da_inscricao(self):
        """`FR-1104`, revista pela 121: o endereço da mensagem é o da convocação da inscrição, e não
        "Minhas inscrições". A gestão continua montando a base do portal num lugar só — os gestos
        individuais e os lotes da `050` —, e o envio junta a ela a rota da convocação (FR-3883).
        Mudar um deles em silêncio mandaria parte das pessoas a outro lugar — e é por isso que a
        regra fica presa aqui, e não num comentário.
        """
        import uuid

        from processo_seletivo.convocacao.application.comunicar import link_da_convocacao

        views = (RAIZ / "processo_seletivo/interface/views.py").read_text(encoding="utf-8")
        enderecos = re.findall(r"endereco_do_portal=([^\n]+)", views)

        assert enderecos, "a varredura deixou de achar onde a gestão monta o endereço"
        assert set(enderecos) == {'request.build_absolute_uri(reverse("portal:inscricoes")),'}
        inscricao_id = uuid.uuid4()
        convocacao = reverse("portal:convocacao", args=[inscricao_id])
        base = "https://selecoes.exemplo.test" + reverse("portal:inscricoes")
        assert (
            link_da_convocacao(base, inscricao_id) == f"https://selecoes.exemplo.test{convocacao}"
        )
        assert link_da_convocacao("", inscricao_id) == convocacao, "sem base, o caminho"


class TestRequerimentoNaConvocacao:
    """`US2`, `FR-1096` a `FR-1099`, `D-007`."""

    PREENCHER = "Preencher o Requerimento de Matrícula"
    CONFERIR = "Conferir o Requerimento de Matrícula enviado"

    def telas(self, client, pessoa):
        return [
            visivel(client.get(reverse("portal:convocacao", args=[pessoa.id]))),
            visivel(client.get(reverse("portal:acompanhamento", args=[pessoa.id]))),
        ]

    def test_convocada_sem_rascunho_ve_o_chamado_nas_duas_telas(
        self, client, certame_na_convocacao, gestor
    ):
        pessoa, _ = convocada(certame_na_convocacao, gestor, client, "r-aberto")
        destino = reverse("portal:requerimento", args=[pessoa.id])

        for pagina in self.telas(client, pessoa):
            assert f'<a class="principal" href="{destino}">{self.PREENCHER}</a>' in pagina
            assert self.CONFERIR not in pagina

    def test_com_rascunho_o_chamado_e_o_mesmo(
        self, client, certame_na_convocacao, gestor, campos_de_exemplo
    ):
        pessoa, _ = convocada(certame_na_convocacao, gestor, client, "r-rascunho")
        preencher.abrir_rascunho(inscricao=pessoa)
        preencher.gravar(inscricao=pessoa, dados=campos_de_exemplo, expected_revision=None)

        for pagina in self.telas(client, pessoa):
            assert self.PREENCHER in pagina

    def test_enviado_ve_a_conferencia_e_nao_o_chamado(
        self, client, certame_na_convocacao, gestor, campos_de_exemplo
    ):
        pessoa, declarado = convocada(certame_na_convocacao, gestor, client, "r-enviado")
        enviar(pessoa, campos_de_exemplo)
        destino = reverse("portal:requerimento", args=[pessoa.id])

        for pagina in self.telas(client, pessoa):
            assert f'href="{destino}">{self.CONFERIR}</a>' in pagina
            assert self.PREENCHER not in pagina

        # **Enviado é estado terminal de leitura** (`FR-406` da `029`): desfechada a chamada, o
        # que a pessoa mandou continua a um clique.
        edital, _, _ = certame_na_convocacao
        responder(edital, gestor, declarado["id"], "r-enviado-desf")
        for pagina in self.telas(client, pessoa):
            assert self.CONFERIR in pagina

    def test_desfechada_sem_envio_nao_oferece_nada(self, client, certame_na_convocacao, gestor):
        """Um botão que só levaria a recusa é pior do que nenhum (`FR-1098`)."""
        edital, _, _ = certame_na_convocacao
        pessoa, declarado = convocada(certame_na_convocacao, gestor, client, "r-desf")
        responder(
            edital,
            gestor,
            declarado["id"],
            "r-desf-desf",
            especie=nomes_da_convocacao.DESISTENCIA_EXPRESSA,
        )

        for pagina in self.telas(client, pessoa):
            assert self.PREENCHER not in pagina
            assert self.CONFERIR not in pagina
            assert reverse("portal:requerimento", args=[pessoa.id]) not in pagina

    def test_edital_que_nao_pede_nao_oferece_nada(self, client, certame, gestor):
        pessoa, _ = convocada(certame, gestor, client, "r-nao-pede")

        for pagina in self.telas(client, pessoa):
            assert reverse("portal:requerimento", args=[pessoa.id]) not in pagina


def enviar(pessoa, campos):
    preencher.abrir_rascunho(inscricao=pessoa)
    preencher.gravar(inscricao=pessoa, dados=campos, expected_revision=None)
    versao = preencher._conteudo(pessoa)
    return preencher.enviar(
        identidade=MARIA,
        inscricao=pessoa,
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
    )


@pytest.fixture
def campos_de_exemplo():
    from tests.fixtures.requerimento import campos_de_exemplo

    return campos_de_exemplo()


class TestAcompanhamento:
    """`US3`, `FR-1093` a `FR-1095`, `FR-1103`."""

    def abrir(self, client, pessoa):
        return visivel(client.get(reverse("portal:acompanhamento", args=[pessoa.id])))

    def secao(self, pagina):
        (bloco,) = re.findall(
            r'<section class="painel convocacao-da-inscricao".*?</section>', pagina, flags=re.S
        )
        return bloco

    def topo(self, pagina):
        """O bloco de situação (063, D-008): as frases de estado da convocação moram nele."""
        (bloco,) = re.findall(
            r'<section class="situacao-da-inscricao".*?</section>', pagina, flags=re.S
        )
        return bloco

    def test_a_secao_mostra_a_chamada_o_prazo_e_o_caminho(self, client, certame, gestor):
        edital, _, _ = certame
        vencimento = timezone.localtime(timezone.now() + timedelta(days=4))
        pessoa, declarado = convocada(certame, gestor, client, "a-aberta", vencimento=vencimento)
        comunicar(edital, gestor, declarado["id"], "a-aberta-com")

        secao = self.secao(self.abrir(client, pessoa))

        # *"Chamada"*, e não *"Espécie"* (156, FR-6403, R-005).
        assert "1ª chamada, para vaga inicial" in secao
        assert "Espécie" not in secao
        # O formato único do prazo (FR-3747 da `118`), dito como dado do ato nesta seção.
        assert vencimento.strftime("%d/%m/%Y, às %Hh%M") in secao
        assert "contado do envio da comunicação" in secao
        assert f'href="{reverse("portal:convocacao", args=[pessoa.id])}">Ver convocação</a>' in (
            secao
        )

    def test_antes_do_envio_diz_que_o_prazo_nao_comecou(self, client, certame, gestor):
        pessoa, _ = convocada(certame, gestor, client, "a-sem-envio")

        topo = self.topo(self.abrir(client, pessoa))

        # A frase única do prazo que não começou (FR-3749 da `118`).
        assert "conta a partir do envio da comunicação" in topo
        assert "não começou a correr" in topo
        assert "poderá registrar o não atendimento" not in topo, (
            "sem envio não há prazo correndo, e nenhuma consequência de prazo (FR-1177)"
        )

    def test_vencimento_decorrido_nao_decide_nada_sozinho(self, client, certame, gestor):
        edital, _, _ = certame
        pessoa, declarado = convocada(
            certame,
            gestor,
            client,
            "a-vencida",
            vencimento=timezone.now() + timedelta(minutes=1),
        )
        comunicar(edital, gestor, declarado["id"], "a-vencida-com")

        from unittest import mock

        with mock.patch(
            "django.utils.timezone.now", return_value=timezone.now() + timedelta(days=2)
        ):
            topo = self.topo(self.abrir(client, pessoa))

        # O vencimento não decide nada sozinho (`FR-274`): a situação continua "Convocado", e a tela
        # diz que o prazo terminou e quem registra o resultado — sem afirmar perda. O núcleo é o da
        # FR-3748 da `118`, o mesmo das recusas de envio.
        assert "Convocado" in topo
        assert "terminou em" in topo
        assert "não decide nada sozinho: quem registra o resultado é a comissão" in topo
        assert "perd" not in topo
        assert "poderá registrar o não atendimento" not in topo

    def test_a_concluida_continua_consultavel(self, client, certame, gestor):
        edital, _, _ = certame
        pessoa, declarado = convocada(certame, gestor, client, "a-concluida")
        responder(edital, gestor, declarado["id"], "a-concluida-desf")

        pagina = self.abrir(client, pessoa)

        assert "Vaga confirmada" in self.topo(pagina), "o desfecho em linguagem simples (FR-1172)"
        assert reverse("portal:convocacao", args=[pessoa.id]) in self.secao(pagina)

    def test_a_sucessora_ocupa_o_lugar_da_sucedida(self, client, certame, gestor):
        """`FR-1100`: a lista, o acompanhamento e a tela mostram a mesma convocação."""
        edital, _, _ = certame
        antigo = timezone.localtime(timezone.now() + timedelta(days=3))
        novo = timezone.localtime(timezone.now() + timedelta(days=9))
        pessoa, _ = convocada(certame, gestor, client, "a-raiz", vencimento=antigo)
        convocar(
            edital,
            gestor,
            pessoa.id,
            vencimento=novo,
            motivo="Vencimento informado com o dia errado.",
            idempotency_key="a-sucessora",
        )

        secao = self.secao(self.abrir(client, pessoa))
        tela = visivel(client.get(reverse("portal:convocacao", args=[pessoa.id])))

        for pagina in (secao, tela):
            assert novo.strftime("%d/%m/%Y, às %Hh%M") in pagina
        assert antigo.strftime("%d/%m/%Y") not in secao
        # Na tela, a data antiga só nos dados do ato, como a da substituída, que não vale mais
        # (121, FR-3869); e o cartão do prazo diz que este é o prazo válido.
        substituida = (
            "Convocação substituída Não comunicada. O prazo registrado era até "
            f"{antigo.strftime('%d/%m/%Y, às %Hh%M')}, e não vale mais."
        )
        lido = " ".join(re.sub(r"<[^>]+>", " ", tela).split())
        assert substituida in lido
        assert lido.replace(substituida, "").count(antigo.strftime("%d/%m/%Y")) == 0
        assert "Convocação corrigida: este é o prazo válido." in lido

    def test_sem_convocacao_nao_ha_secao(self, client, certame):
        _, _, inscricoes = certame
        entrar_como(client, inscricoes[0])

        pagina = self.abrir(client, inscricoes[0])

        assert "convocacao-da-inscricao" not in pagina
        assert reverse("portal:convocacao", args=[inscricoes[0].id]) not in pagina

    def test_so_a_tela_da_convocacao_registra_leitura(self, client, certame, gestor):
        """`FR-1103`, `D-008`: a trilha responde "a pessoa abriu a convocação?", e só isso."""
        pessoa, _ = convocada(certame, gestor, client, "a-trilha")

        def leituras():
            return RegistroAuditoria.objects.filter(operation="CONVOCACAO_LER").count()

        antes = leituras()
        client.get(reverse("portal:inscricoes"))
        client.get(reverse("portal:acompanhamento", args=[pessoa.id]))
        assert leituras() == antes

        client.get(reverse("portal:convocacao", args=[pessoa.id]))
        assert leituras() == antes + 1


class TestTelaEstreita:
    """`UX-146`: o que esta feature escreve não estoura 375 px — o molde da `019`."""

    TEMPLATES = RAIZ / "processo_seletivo/portal/templates/portal"

    @pytest.mark.parametrize(
        "nome",
        [
            "inscricoes.html",
            "acompanhamento.html",
            "_convocacao_da_inscricao.html",
            "_situacao_da_inscricao.html",
            "_o_que_fazer.html",
        ],
    )
    def test_sem_tabela_e_sem_estilo_embutido(self, nome):
        marcacao = (self.TEMPLATES / nome).read_text(encoding="utf-8")

        assert "<table" not in marcacao, "tabela é o que estoura a viewport estreita"
        assert "style=" not in marcacao, "nenhum estilo embutido, e portanto nenhuma largura fixa"

    def test_a_secao_sai_como_lista_de_definicao(self, client, certame, gestor):
        pessoa, _ = convocada(certame, gestor, client, "e-375")

        pagina = visivel(client.get(reverse("portal:acompanhamento", args=[pessoa.id])))

        assert '<meta name="viewport"' in client.get(reverse("portal:inscricoes")).content.decode()
        assert "<dl" in pagina
