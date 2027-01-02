"""A vaga sem quem a ocupe nas três telas, a conferência e a recusa a quem não pode (155, T030).

O cenário é a V-1: o único cotista PPI é chamado e desiste, e a reserva fica sem quem a ocupe.
**O prazo de recurso é dado como encerrado** substituindo a conta da janela: o marco do sorteio
declara prazo computável, e ele corre da publicação — sem isso, toda tela diria, com razão, que o
prazo impede (o caso tem teste próprio, em `test_condicao_do_esgotamento.py`).

**Dois caminhos, um ato em cada.** No Edital silente, a declaração de vaga não preenchida, com a
Retificação ao lado; onde o Edital declara a reversão por esgotamento, a destinação à ampla.

**SC-2101**: nenhuma tela oferece o ato que o comando recusaria — o botão só aparece com a vaga
disponível, e a vaga impedida diz o impedimento no lugar dele.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import MovimentoDeVaga, VagaNaoPreenchida
from tests.fixtures import ocupacao_da_tela
from tests.fixtures.ocupacao_da_tela import chamar_na_ampla, pela_desistencia
from tests.fixtures.sorteio import MARCO
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

DESTINAR = "Destinar à ampla concorrência"
SILENTE = "Este Edital não declara o que acontece com a vaga reservada não preenchida."
DECLARAR = "Declarar a vaga não preenchida"


@pytest.fixture
def prazo_encerrado(monkeypatch):
    ocupacao_da_tela.encerrar_o_prazo(monkeypatch)


def ocupacao(client, certame):
    resposta = client.get(reverse("interface:ocupacao", args=[certame["edital"].id, MARCO]))
    assert resposta.status_code == 200
    return resposta.content.decode()


def assinatura_de(pagina):
    marcador = 'name="leitura" value="'
    inicio = pagina.index(marcador) + len(marcador)
    return pagina[inicio : pagina.index('"', inicio)]


def secao_da_ppi(pagina):
    """O detalhe da lista, onde moram as ações e os registros dela (277)."""
    inicio = pagina.index("Pretos, pardos e indígenas (PPI)</h3>")
    fim = re.search(r"</div>\s*</details>\s*(?:<!--.*?-->\s*)*(?=<details|</div>)", pagina[inicio:])
    return pagina[inicio : inicio + fim.start()]


def centro(client, certame):
    return client.get(
        reverse("interface:pagina-anterior", args=[certame["edital"].id])
    ).content.decode()


def declarar_pela_tela(client, certame, **extra):
    from tests.fixtures.ocupacao_sorteada import LISTA_PPI as PPI

    return client.post(
        reverse("interface:declarar-nao-preenchida", args=[certame["edital"].id, MARCO]),
        {"lista": PPI, "chave": "tela-np-155-chave", **extra},
    )


# --- A reversão por esgotamento: a destinação por ato próprio -------------------------------------


@pytest.fixture
def esgotada(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """A V-1 sem o resultado definitivo: o impedimento no lugar do ato."""
    return pela_desistencia(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        "tela-155",
        reversao=nomes.REVERSAO_POR_ESGOTAMENTO,
    )


@pytest.fixture
def disponivel(
    db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, prazo_encerrado
):
    return ocupacao_da_tela.reversao_por_esgotamento(
        gestor, api_client, manager_headers, process_payload
    )


def conferir(client, certame, **extra):
    from tests.fixtures.ocupacao_sorteada import LISTA_PPI as PPI

    return client.post(
        reverse("interface:destinar-vaga", args=[certame["edital"].id, MARCO]),
        {"lista": PPI, "chave": "tela-155-chave", **extra},
    )


class TestOcupacao:
    def test_a_situacao_diz_a_lista_a_quantidade_e_o_que_o_edital_declara(
        self, client, seletor_ligado, disponivel
    ):
        """UX-600, em palavras e sem código de espécie."""
        identificar(client, "carlos", ["gestor"])

        pagina = ocupacao(client, disponivel)

        assert "1 vaga da lista «Pretos, pardos e indígenas" in pagina
        assert "sem quem a ocupe" in pagina
        assert "O Edital declara: «" in pagina
        assert "ON_EXHAUSTION" not in pagina
        assert DESTINAR in pagina

    def test_quem_audita_le_a_situacao_e_nao_recebe_o_ato(self, client, seletor_ligado, disponivel):
        identificar(client, "aud", ["auditor"])

        pagina = ocupacao(client, disponivel)

        assert "sem quem a ocupe" in pagina
        assert DESTINAR not in pagina
        assert "é ato de quem apura a ocupação deste marco" in pagina

    def test_impedida_diz_o_impedimento_e_nao_oferece_o_ato(self, client, seletor_ligado, esgotada):
        """SC-2101, FR-6303: sem o definitivo, o impedimento no lugar do botão."""
        identificar(client, "carlos", ["gestor"])

        pagina = ocupacao(client, esgotada)

        assert "a destinação à ampla concorrência ainda não cabe" in pagina
        assert "o resultado deste marco ainda não foi divulgado" in pagina
        assert DESTINAR not in pagina


class TestConferencia:
    def test_a_conferencia_diz_tudo_antes_e_nao_grava(self, client, seletor_ligado, disponivel):
        """FR-6309 e UX-601: origem, destino, quantidade, gatilho, frase, versão e efeito."""
        identificar(client, "carlos", ["gestor"])

        pagina = conferir(client, disponivel).content.decode()

        assert "Conferir a destinação de 1 vaga à ampla concorrência" in pagina
        assert "por esgotamento" in pagina
        assert "O que o Edital declara" in pagina and "Versão do Edital lida" in pagina
        assert "Efetivas na ampla concorrência depois" in pagina
        assert "passar antes por outras cotas" in pagina, "o lembrete da FR-6309"
        assert MovimentoDeVaga.objects.count() == 0

    def test_confirmar_grava_e_volta_a_ocupacao(self, client, seletor_ligado, disponivel):
        identificar(client, "carlos", ["gestor"])
        conferencia = conferir(client, disponivel).content.decode()

        resposta = conferir(client, disponivel, confirmar="1", leitura=assinatura_de(conferencia))

        assert resposta.status_code == 302
        assert MovimentoDeVaga.objects.count() == 1
        pagina = ocupacao(client, disponivel)
        assert "Vaga destinada à ampla concorrência: 1 vaga." in pagina
        assert "já foi destinada à ampla concorrência" in pagina
        assert DESTINAR not in pagina, "nenhum ato destina de novo"

    def test_a_recusa_volta_a_ocupacao_dita(self, client, seletor_ligado, esgotada):
        identificar(client, "carlos", ["gestor"])

        resposta = conferir(client, esgotada)

        assert resposta.status_code == 302
        pagina = ocupacao(client, esgotada)
        assert "Não foi possível destinar a vaga:" in pagina
        assert MovimentoDeVaga.objects.count() == 0

    def test_quem_nao_apura_e_recusado_e_nada_e_gravado(self, client, seletor_ligado, disponivel):
        """FR-6341: a mesma autoridade da emissão, negada por padrão."""
        identificar(client, "aud", ["auditor"])

        resposta = conferir(client, disponivel, confirmar="1", leitura="qualquer")

        assert resposta.status_code == 403
        assert MovimentoDeVaga.objects.count() == 0


class TestOutrasTelas:
    def test_o_centro_leva_ao_caminho_disponivel(self, client, seletor_ligado, disponivel):
        """UX-602: no lugar de "Ocupar a vaga — impedida", o caminho disponível, com link."""
        identificar(client, "maria", ["elaborador"])

        corpo = client.get(
            reverse("interface:pagina-anterior", args=[disponivel["edital"].id])
        ).content.decode()

        assert DESTINAR in corpo
        assert "Ocupar a vaga" not in corpo

    def test_retificada_para_o_saldo_a_faixa_vazia_nao_e_oferecida(
        self, client, seletor_ligado, silente, prazo_encerrado, api_client
    ):
        """A vaga que a apuração ainda não cedeu: a frase diz emitir a seguinte, e a faixa seguinte
        não alcançaria ninguém."""
        from tests.fixtures.edital import PROFILE_ID
        from tests.fixtures.publicacao import retify

        retify(
            api_client,
            silente["edital"],
            [
                {
                    "targetPath": f"/profiles/id={PROFILE_ID}/vacancyReversion",
                    "operation": "REPLACE",
                    "newValue": {"kind": nomes.REVERSAO_POR_SALDO},
                }
            ],
            suffix="saldo155",
        )
        identificar(client, "carlos", ["gestor"])

        secao = secao_da_ppi(ocupacao(client, silente))

        assert "o próximo passo é atualizar quem ocupa cada vaga" in secao
        assert "causar-faixa" not in secao and "faixa seguinte com" not in secao

    def test_o_centro_nomeia_o_impedimento(self, client, seletor_ligado, esgotada):
        identificar(client, "carlos", ["gestor"])

        corpo = client.get(
            reverse("interface:pagina-anterior", args=[esgotada["edital"].id])
        ).content.decode()

        assert "o resultado deste marco ainda não foi divulgado" in corpo
        assert "Ocupar a vaga" not in corpo

    def test_a_convocacao_cita_a_situacao_com_a_fila_vazia(
        self, client, seletor_ligado, disponivel
    ):
        from tests.fixtures.ocupacao_sorteada import LISTA_PPI as PPI

        identificar(client, "carlos", ["gestor"])

        corpo = client.get(
            reverse("interface:convocacao", args=[disponivel["edital"].id, MARCO]) + f"?lista={PPI}"
        ).content.decode()

        assert "Não há mais quem convocar até o limite definido." in corpo
        assert f"{DESTINAR}</p>" in corpo and "Abrir ocupação" in corpo

    def test_a_declaracao_pedida_assim_mesmo_e_recusada(self, client, seletor_ligado, disponivel):
        """FR-6327: o pedido que a tela não oferece volta à ocupação com a razão dita."""
        identificar(client, "carlos", ["gestor"])

        resposta = declarar_pela_tela(client, disponivel)

        assert resposta.status_code == 302
        pagina = ocupacao(client, disponivel)
        assert "Não foi possível declarar a vaga não preenchida:" in pagina
        assert "O caminho é a destinação à ampla concorrência" in pagina
        assert VagaNaoPreenchida.objects.count() == 0


def test_por_saldo_a_apuracao_cede_e_nenhuma_tela_oferece_ato(
    client,
    seletor_ligado,
    db,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
):
    """Sob a reversão por saldo, a apuração cede a vaga, como antes da `155`: o desfecho não a
    emite (FR-885 da `050`), e a reserva não tem vaga sem quem a ocupe a dizer — nem frase, nem
    botão."""
    certame = pela_desistencia(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        "tela-saldo-155",
        reversao=nomes.REVERSAO_POR_SALDO,
    )
    identificar(client, "carlos", ["gestor"])

    secao = secao_da_ppi(ocupacao(client, certame))

    assert DESTINAR not in secao
    assert DECLARAR not in secao
    assert "sem quem a ocupe" not in secao


# --- O Edital silente, a não preenchida e o desfazimento dela (155, T034, T037) ------------------


@pytest.fixture
def silente(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """O C09 (agora em `tests/fixtures/ocupacao_da_tela.py`)."""
    return ocupacao_da_tela.silente(gestor, api_client, manager_headers, process_payload)


class TestOEditalSilente:
    def test_a_ocupacao_diz_a_frase_e_os_dois_caminhos(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        """FR-6321, US2.1: a frase, a Retificação e a declaração — e nenhuma destinação."""
        identificar(client, "carlos", ["gestor", "elaborador"])

        pagina = ocupacao(client, silente)

        assert SILENTE in pagina
        assert DECLARAR in pagina
        assert "abrir a Retificação deste Edital" in pagina
        assert DESTINAR not in pagina, "FR-6320: sem reversão declarada, nada vai à ampla"
        # Só a seção da PPP: a faixa de outra lista depende de quem o sorteio pôs onde.
        assert "Pedir mais pessoas da lista para estas vagas" not in secao_da_ppi(pagina)

    def test_quem_nao_retifica_ve_o_caminho_nomeado(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        """FR-6321: a fase admite a Retificação, e quem apura sem elaborar vê o caminho nomeado.

        O defeito que este caso prende: a condição lia a permissão de quem olha junto com a fase, e
        a presidência do C09 — que apura e não elabora — via só a declaração de não preenchida,
        como se a Retificação não existisse.
        """
        identificar(client, "carlos", ["gestor"])

        pagina = ocupacao(client, silente)

        assert SILENTE in pagina
        assert "que é ato de quem elabora o Edital" in pagina
        assert "abrir a Retificação deste Edital" not in pagina

    def test_o_centro_tem_um_ato_por_caminho(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        identificar(client, "maria", ["elaborador"])

        corpo = centro(client, silente)

        assert DECLARAR in corpo
        assert "Retificar o Edital para declarar a reversão" in corpo
        assert DESTINAR not in corpo
        assert "Ocupar a vaga" not in corpo

    def test_a_convocacao_diz_a_mesma_situacao(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        from tests.fixtures.ocupacao_sorteada import LISTA_PPI as PPI

        identificar(client, "carlos", ["gestor"])

        corpo = client.get(
            reverse("interface:convocacao", args=[silente["edital"].id, MARCO]) + f"?lista={PPI}"
        ).content.decode()

        assert SILENTE in corpo
        assert f"{DECLARAR}</p>" in corpo and "Abrir ocupação" in corpo

    def test_sem_o_definitivo_o_impedimento_e_dito(
        self,
        client,
        seletor_ligado,
        db,
        gestor,
        api_client,
        manager_headers,
        process_payload,
        raiz_de_arquivos,
    ):
        certame = pela_desistencia(
            gestor, api_client, manager_headers, process_payload, "tela-np-imp", reversao=None
        )
        identificar(client, "carlos", ["gestor"])

        pagina = ocupacao(client, certame)

        assert "a declaração de vaga não preenchida ainda não cabe" in pagina
        assert "o resultado deste marco ainda não foi divulgado" in pagina
        assert DECLARAR + "</button>" not in pagina, "SC-2101: o impedimento no lugar do ato"


class TestADeclaracaoPelaTela:
    def test_sem_fundamento_a_conferencia_volta_com_a_recusa(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        """US2.2: o fundamento é obrigatório, e nada é gravado."""
        identificar(client, "carlos", ["gestor"])
        conferencia = declarar_pela_tela(client, silente).content.decode()
        assert "Conferir a declaração de 1 vaga não preenchida" in conferencia
        assert 'name="fundamento" rows="3"' in conferencia

        resposta = declarar_pela_tela(
            client, silente, confirmar="1", leitura=assinatura_de(conferencia), fundamento=" "
        )

        assert resposta.status_code == 200
        assert "exige fundamento escrito" in resposta.content.decode()
        assert VagaNaoPreenchida.objects.count() == 0

    def test_com_fundamento_grava_e_o_centro_nao_tem_mais_providencia(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        """US2.3, SC-2100: um estado final com uma confirmação, e a fase sem providência da PPP."""
        identificar(client, "carlos", ["gestor"])
        conferencia = declarar_pela_tela(client, silente).content.decode()

        resposta = declarar_pela_tela(
            client,
            silente,
            confirmar="1",
            leitura=assinatura_de(conferencia),
            fundamento="O Edital não declara reversão, e ninguém concorre pela cota.",
        )

        assert resposta.status_code == 302
        assert VagaNaoPreenchida.objects.count() == 1
        pagina = ocupacao(client, silente)
        assert "Vaga declarada não preenchida: 1 vaga." in pagina
        assert "1 vaga declarada não preenchida. Fundamento: O Edital não declara" in pagina
        assert "Desfazer esta declaração" in pagina
        assert DECLARAR + "</button>" not in pagina
        corpo = centro(client, silente)
        assert DECLARAR not in corpo and "Ocupar a vaga" not in corpo


class TestQuemNaoApura:
    def test_le_a_situacao_e_nao_recebe_o_ato(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        identificar(client, "aud", ["auditor"])

        pagina = ocupacao(client, silente)

        assert SILENTE in pagina
        assert DECLARAR + "</button>" not in pagina
        assert "é ato de quem apura a ocupação deste marco" in pagina

    def test_e_recusado_e_nada_e_gravado(self, client, seletor_ligado, silente, prazo_encerrado):
        """FR-6341: a mesma autoridade da emissão, negada por padrão."""
        identificar(client, "aud", ["auditor"])

        resposta = declarar_pela_tela(
            client, silente, confirmar="1", leitura="qualquer", fundamento="Sem autoridade."
        )

        assert resposta.status_code == 403
        assert VagaNaoPreenchida.objects.count() == 0


class TestODesfazimentoPelaTela:
    FUNDAMENTO = "O Edital não declara reversão, e ninguém concorre pela cota."

    def declarar(self, client, certame):
        conferencia = declarar_pela_tela(client, certame).content.decode()
        declarar_pela_tela(
            client,
            certame,
            confirmar="1",
            leitura=assinatura_de(conferencia),
            fundamento=self.FUNDAMENTO,
        )
        return VagaNaoPreenchida.objects.get()

    def desfazer(self, client, certame, declaracao, **extra):
        return client.post(
            reverse("interface:desfazer-nao-preenchida", args=[certame["edital"].id, MARCO]),
            {"ato": str(declaracao.id), "chave": "tela-desf-np-155", **extra},
        )

    def test_sem_chamada_dependente_desfaz_e_os_dois_ficam(
        self, client, seletor_ligado, silente, prazo_encerrado
    ):
        """FR-6334, FR-6336: o ato contrário cita o original, e os dois continuam legíveis."""
        identificar(client, "carlos", ["gestor"])
        declaracao = self.declarar(client, silente)
        assert "Desfazer esta declaração" in ocupacao(client, silente)
        conferencia = self.desfazer(client, silente, declaracao).content.decode()
        assert "Desfazer a declaração de 1 vaga não preenchida" in conferencia
        assert "pessoa chamada para esta vaga" not in conferencia

        resposta = self.desfazer(
            client,
            silente,
            declaracao,
            confirmar="1",
            leitura=assinatura_de(conferencia),
            motivo="Declarada por engano.",
        )

        assert resposta.status_code == 302
        assert VagaNaoPreenchida.objects.count() == 2
        pagina = ocupacao(client, silente)
        assert "Declaração de vaga não preenchida desfeita: 1 vaga volta a contar" in pagina
        assert "declaração desfeita: 1 vaga volta a contar como a ocupar" in pagina
        assert "Desfazer esta declaração" not in pagina

    def test_com_chamada_dependente_a_tela_nomeia_e_a_trilha_registra(
        self, client, seletor_ligado, silente, prazo_encerrado, monkeypatch
    ):
        """US6.2, FR-6335: a tela mostra o impedimento, sem a ação; o pedido direto é recusado e
        fica na trilha.

        **A chamada dependente chega pela composição da interface**, que é o que a tela e o ato
        perguntam; a declaração deixa a reserva sem vaga a ocupar, e uma chamada que a lesse de
        verdade pediria outro cenário. O caminho da condução até a pergunta tem o caso dele no
        comando (`test_desfazimento_da_nao_preenchida.py`).

        A primeira versão deixava o botão visível para que a recusa acontecesse; o usuário recusou
        esse desenho em 12/11/2026 — ação oferecida só para ser negada contraria a FR-6302.
        """
        from processo_seletivo.auditoria.models import RegistroAuditoria
        from processo_seletivo.interface import destinacao_da_vaga
        from processo_seletivo.ocupacao.application import destinacao

        identificar(client, "carlos", ["gestor"])
        declaracao = self.declarar(client, silente)
        chamada = {"id": "00000000-0000-4000-8000-00000000c155", "rotulo": "P-0701 — Fulana"}

        def dependentes(**pergunta):
            return [{**chamada, "ocupa": False}] if pergunta.get("nao_preenchida_id") else []

        monkeypatch.setattr(destinacao_da_vaga, "chamadas_dependentes", dependentes)

        pagina = ocupacao(client, silente)
        assert "Esta declaração não se desfaz agora" in pagina
        assert "P-0701 — Fulana foi chamada para ela" in pagina
        assert "Desfazer esta declaração" not in pagina, (
            "FR-6302: sem ação que terminaria em recusa"
        )

        conferencia = self.desfazer(client, silente, declaracao).content.decode()
        assert "O desfazimento não cabe agora" in conferencia
        assert "a chamada precisa do seu desfecho antes" in conferencia
        assert 'name="confirmar"' not in conferencia, "a conferência não oferece o ato"

        # **O pedido enviado direto**, sem a tela: o comando recusa e registra (FR-6335).
        leitura = destinacao.previa_do_desfazimento_da_nao_preenchida(
            edital=silente["edital"],
            declaracao_id=str(declaracao.id),
            chamadas_dependentes=dependentes,
        )["assinatura"]
        resposta = self.desfazer(
            client,
            silente,
            declaracao,
            confirmar="1",
            leitura=leitura,
            motivo="Declarada por engano.",
        )

        assert resposta.status_code == 302
        pagina = ocupacao(client, silente)
        assert "Não foi possível desfazer a declaração de vaga não preenchida:" in pagina
        assert "precisa do seu desfecho antes" in pagina
        assert VagaNaoPreenchida.objects.count() == 1, "nada desfeito"
        evento = RegistroAuditoria.objects.get(operation="OCUPACAO_DESFAZIMENTO_IMPEDIDO")
        assert evento.detalhe["chamadas"] == [{**chamada, "ocupa": False}]


# --- O desfazimento da destinação ----------------------------------------------------------------


class TestODesfazimentoDaDestinacao:
    def destinar(self, client, certame):
        conferencia = conferir(client, certame).content.decode()
        conferir(client, certame, confirmar="1", leitura=assinatura_de(conferencia))
        return MovimentoDeVaga.objects.get()

    def desfazer(self, client, certame, movimento, **extra):
        return client.post(
            reverse("interface:desfazer-destinacao", args=[certame["edital"].id, MARCO]),
            {"ato": str(movimento.id), "chave": "tela-desf-155", **extra},
        )

    def test_sem_chamada_dependente_desfaz_e_os_dois_ficam(
        self, client, seletor_ligado, disponivel
    ):
        identificar(client, "carlos", ["gestor"])
        movimento = self.destinar(client, disponivel)
        assert "Desfazer esta destinação" in ocupacao(client, disponivel)
        conferencia = self.desfazer(client, disponivel, movimento).content.decode()
        assert "Desfazer a destinação de 1 vaga" in conferencia
        assert "pessoa chamada para esta vaga" not in conferencia

        resposta = self.desfazer(
            client,
            disponivel,
            movimento,
            confirmar="1",
            leitura=assinatura_de(conferencia),
            motivo="Destinada por engano.",
        )

        assert resposta.status_code == 302
        assert MovimentoDeVaga.objects.count() == 2
        pagina = ocupacao(client, disponivel)
        assert "Destinação desfeita: 1 vaga volta à lista de origem." in pagina
        assert "desfazendo a destinação de" in pagina
        assert "Desfazer esta destinação" not in pagina

    def test_com_chamada_dependente_a_tela_nomeia_e_a_trilha_registra(
        self, client, seletor_ligado, disponivel, gestor
    ):
        """US6.2, FR-6335: a tela mostra o impedimento, sem a ação; o pedido direto é recusado e
        fica na trilha.

        A primeira versão deixava o botão visível para que a recusa acontecesse; o usuário recusou
        esse desenho em 12/11/2026 — ação oferecida só para ser negada contraria a FR-6302.
        """
        from processo_seletivo.auditoria.models import RegistroAuditoria
        from processo_seletivo.interface.destinacao_da_vaga import chamadas_dependentes
        from processo_seletivo.ocupacao.application import destinacao

        identificar(client, "carlos", ["gestor"])
        movimento = self.destinar(client, disponivel)
        chamar_na_ampla(disponivel, gestor, "tela-desf-dep")

        pagina = ocupacao(client, disponivel)
        assert "Esta destinação não se desfaz agora" in pagina
        assert "Desfazer esta destinação" not in pagina, (
            "FR-6302: sem ação que terminaria em recusa"
        )

        conferencia = self.desfazer(client, disponivel, movimento).content.decode()
        assert "O desfazimento não cabe agora" in conferencia
        assert "a chamada precisa do seu desfecho antes" in conferencia
        assert "corrija o quadro de vagas por Retificação" in conferencia
        assert 'name="confirmar"' not in conferencia, "a conferência não oferece o ato"

        # **O pedido enviado direto**, sem a tela: o comando recusa e registra (FR-6335).
        leitura = destinacao.previa_do_desfazimento_da_destinacao(
            edital=disponivel["edital"],
            movimento_id=str(movimento.id),
            chamadas_dependentes=chamadas_dependentes,
        )["assinatura"]
        resposta = self.desfazer(
            client,
            disponivel,
            movimento,
            confirmar="1",
            leitura=leitura,
            motivo="Destinada por engano.",
        )

        assert resposta.status_code == 302
        pagina = ocupacao(client, disponivel)
        assert "Não foi possível desfazer a destinação:" in pagina
        assert "precisa do seu desfecho antes" in pagina
        assert MovimentoDeVaga.objects.count() == 1, "nada desfeito"
        evento = RegistroAuditoria.objects.get(operation="OCUPACAO_DESFAZIMENTO_IMPEDIDO")
        assert len(evento.detalhe["chamadas"]) == 3, "as duas publicadas e a destinada"
