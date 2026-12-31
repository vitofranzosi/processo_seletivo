"""A tela do recorte da convocação: os estados distintos, a confirmação, e o que ela não diz (019).

**O que só um teste de interface alcança** é a prosa. O campo que não existe é metade da garantia da
`UX-039`; a outra metade é esta — porque uma tela mente dizendo *"recebido em"* sem precisar de
coluna nenhuma para isso.

**E a confirmação antes do ato irreversível** (`UX-036`) só existe aqui: o domínio não tem tela, e
foi o defeito `E2E16-004` da `016` — três ações voltando para a mesma página com um aviso único, e
quem acabara de desfechar lendo "Apuração emitida".
"""

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.domain import nomes
from tests.fixtures.atendimento import pagina_da_unica
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID
from tests.interface.conftest import identificar
from tests.interface.test_convocacao_em_fluxo import postar_chamada

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

# As palavras que esta feature não diz, e a razão de cada uma:
#
# - *recebido*, *lido*, *entregue*: o sistema registra que **enviou** (`UX-039`, `FR-288a`);
# - *direito à vaga*: convocar chama para cumprir uma etapa, e não entrega a vaga (`FR-292c`).
PROIBIDAS = ("recebido em", "recebida em", "lido em", "entregue em", "direito à vaga")


@pytest.fixture
def cenario_da_tela(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="interface-019"
    )


def abrir(client, edital):
    return client.get(reverse("interface:convocacao", args=[edital.id, MARCO]))


def proximo(edital):
    contexto = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    return contexto["fila"][0]


def test_a_rota_pende_do_marco_como_a_da_ocupacao():
    """O recorte é o do marco, e o `?lista=` escolhe qual — o mesmo precedente da `016`."""
    caminho = reverse(
        "interface:convocacao",
        args=["00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000002"],
    )

    assert caminho.endswith("/convocacao")
    assert "/marcos/" in caminho


def test_as_rotas_de_leitura_e_de_ato_sao_distintas():
    edital = "00000000-0000-4000-8000-000000000001"
    marco = "00000000-0000-4000-8000-000000000002"

    leitura = reverse("interface:convocacao", args=[edital, marco])
    ato = reverse("interface:convocar", args=[edital, marco])

    assert leitura != ato
    assert ato.endswith("/convocacao/convocar")


class TestOsEstadosDistintos:
    def test_a_tela_mostra_os_quatro_numeros_da_016(self, client, seletor_ligado, cenario_da_tela):
        """**Os quatro juntos** (`UX-031`), e vindos da `016` — esta tela não os recalcula.

        Desde a `143` (FR-5005), rotulados como da apuração: "Ocupadas", sozinho, se lia como
        pessoas que já preenchem as vagas.
        """
        edital, _, _ = cenario_da_tela
        identificar(client, "carlos", ["gestor"])

        pagina = abrir(client, edital).content.decode()

        for rotulo in (
            "Publicadas no Edital",
            "Efetivas",
            "Consideradas ocupadas na apuração",
            "A ocupar na apuração",
        ):
            assert rotulo in pagina

    def test_sem_convocacao_praticada_a_tela_o_diz_com_palavras(
        self, client, seletor_ligado, cenario_da_tela
    ):
        """Nenhuma convocação **não** é desenhado como zero solto numa tabela vazia."""
        edital, _, _ = cenario_da_tela
        identificar(client, "carlos", ["gestor"])

        pagina = abrir(client, edital).content.decode()

        assert "Nenhuma pessoa foi convocada até o momento." in pagina

    def test_convocado_sem_envio_e_um_estado_proprio(
        self, client, seletor_ligado, cenario_da_tela, gestor
    ):
        """`R-009`: sem este estado, falha de infraestrutura vira silêncio da pessoa.

        E o desfecho que decorre de silêncio é perda de vaga — por um servidor de SMTP fora do ar.
        """
        edital, _, _ = cenario_da_tela
        convocar(edital, gestor, proximo(edital), idempotency_key="tela-sem-envio")
        identificar(client, "carlos", ["gestor"])

        pagina = pagina_da_unica(client, edital)

        assert "prazo não iniciado" in pagina

    def test_o_prazo_sai_em_data_e_hora_locais_dizendo_de_onde_corre(
        self, client, seletor_ligado, cenario_da_tela, gestor
    ):
        """`UX-038`: um prazo sem referência é uma data solta.

        A diferença entre 17h e 14h decide se alguém perde a vaga, e ISO com fuso não é legível
        para quem conduz o certame.
        """
        from datetime import timedelta

        from django.utils import timezone

        edital, _, _ = cenario_da_tela
        vencimento = timezone.localtime(timezone.now() + timedelta(days=3))
        convocar(
            edital,
            gestor,
            proximo(edital),
            vencimento=vencimento,
            idempotency_key="tela-prazo",
        )
        identificar(client, "carlos", ["gestor"])

        pagina = pagina_da_unica(client, edital)

        assert vencimento.strftime("%d/%m/%Y %H:%M") in pagina
        assert "contado do envio da mensagem de convocação" in pagina

    def test_a_fila_esgotada_nao_oferece_botao_que_esta_feature_nao_cumpre(
        self, client, seletor_ligado, cenario_da_tela, gestor
    ):
        """`UX-037`: ampliar a faixa é ato da `014`, e um botão aqui prometeria o que não se cumpre.

        A tela diz onde o ato acontece, em vez de oferecer um controle que responderia com recusa.
        """
        edital, _, _ = cenario_da_tela
        while True:
            contexto = selectors.contexto_do_recorte(
                edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
            )
            if not contexto["fila"]:
                break
            convocar(
                edital,
                gestor,
                contexto["fila"][0],
                idempotency_key=f"tela-esgota-{len(contexto['convocacoes'])}",
            )
        identificar(client, "carlos", ["gestor"])

        pagina = abrir(client, edital).content.decode()

        assert "Não há mais quem convocar dentro da faixa" in pagina
        # **O cenário publica o 14/2026, que não admite continuação** (014, D-011): mandar pedir a
        # faixa seguinte na ocupação era mandar a uma recusa (achado 02 do estudo de 11/11/2026).
        # A tela diz por que a fila acabou, e não oferece o caminho.
        assert "este Edital não publicou continuação além dela" in pagina
        assert "solicitar a próxima faixa" not in pagina.lower()


class TestAConfirmacaoAntesDoAtoIrreversivel:
    def test_convocar_pede_confirmacao_e_diz_que_e_irreversivel(
        self, client, seletor_ligado, cenario_da_tela
    ):
        edital, _, _ = cenario_da_tela
        identificar(client, "carlos", ["gestor"])

        pagina = abrir(client, edital).content.decode()

        assert 'class="confirmar"' in pagina
        assert "Estas convocações são irreversíveis." in pagina

    def test_desfechar_pede_confirmacao(self, client, seletor_ligado, cenario_da_tela, gestor):
        edital, _, _ = cenario_da_tela
        convocar(edital, gestor, proximo(edital), idempotency_key="tela-desfecho")
        identificar(client, "carlos", ["gestor"])

        pagina = pagina_da_unica(client, edital)

        assert "Registrar o desfecho é irreversível" in pagina

    def test_a_mensagem_de_sucesso_nomeia_o_ato_praticado(
        self, client, seletor_ligado, cenario_da_tela, gestor
    ):
        """**Foi o defeito `E2E16-004`** (`UX-036`): três ações, um aviso único, e a frase errada.

        Aqui as três voltam para a mesma tela, e cada uma diz o que aconteceu.
        """
        edital, _, _ = cenario_da_tela
        identificar(client, "carlos", ["gestor"])

        # Pela conferência da chamada (152, FR-5810): o primeiro clique só confere.
        resposta = postar_chamada(
            client,
            reverse("interface:convocar", args=[edital.id, MARCO]),
            {
                "inscricao": str(proximo(edital)),
                "especie": nomes.VAGA_INICIAL,
                "fundamento": "No interesse da Administração, item 8.2.",
                "chave": "tela-sucesso",
            },
        )

        assert resposta.status_code == 302
        pagina = client.get(resposta["Location"]).content.decode()
        assert "convocação feita" in pagina
        assert "Definido quem ocupa cada vaga" not in pagina, (
            "a frase da 016 não pode aparecer aqui"
        )


class TestOVocabularioDaTela:
    @pytest.mark.parametrize("proibida", PROIBIDAS)
    def test_a_tela_nao_afirma_recebimento_nem_direito_a_vaga(
        self, client, seletor_ligado, cenario_da_tela, gestor, proibida
    ):
        edital, _, _ = cenario_da_tela
        convocar(edital, gestor, proximo(edital), idempotency_key="tela-vocab")
        identificar(client, "carlos", ["gestor"])

        # A tela e a página da pessoa, onde o que era do cartão passou a morar (216).
        for pagina in (abrir(client, edital).content.decode(), pagina_da_unica(client, edital)):
            assert proibida.lower() not in pagina.lower()

    def test_a_tela_diz_enviada_em_e_nao_recebida_em(
        self, client, seletor_ligado, cenario_da_tela, gestor, settings
    ):
        """A frase positiva, para que a ausência acima não passe por tela vazia."""
        from processo_seletivo.convocacao.application.comunicar import comunicar

        settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
        edital, _, _ = cenario_da_tela
        convocada = convocar(edital, gestor, proximo(edital), idempotency_key="tela-enviada")
        comunicar(
            actor=gestor,
            processo_id=edital.processo_id,
            convocacao_id=convocada["id"],
            idempotency_key="tela-enviada-comunicar",
            correlation_id="teste",
        )
        identificar(client, "carlos", ["gestor"])

        pagina = pagina_da_unica(client, edital)

        assert "Enviada em" in pagina


def test_a_tela_nao_afirma_numero_de_ocupacao_diferente_do_apurado(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """`FR-278a`, e é a janela entre o desfecho e a emissão seguinte (`T046a`).

    Registrada a desistência, a apuração vigente **não é reescrita**: ela continua dizendo o número
    que apurou, e a tela o mostra com a obsolescência declarada. O modo de errar aqui é a tela
    calcular o número novo por conta própria — e passaria a existir duas respostas para *"quantas
    vagas estão ocupadas"*, que é exatamente o que a `Q-1` recusou.
    """
    from unittest import mock

    from processo_seletivo.convocacao.application.desfechar import desfechar
    from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
    from processo_seletivo.shared.api.problems import DomainError

    edital, _, _ = cenario_da_tela
    convocada = convocar(edital, gestor, proximo(edital), idempotency_key="tela-obsoleta")
    # **Desde a `050`, a janela só existe quando a apuração seguinte não sai com o desfecho**
    # (`D-005` da `050`): aqui, porque a emissão é recusada. É a janela que a `FR-278a` protege.
    with mock.patch(
        "processo_seletivo.ocupacao.application.emissao.emitir_sucessora_por_efeito",
        side_effect=DomainError("empate_na_fronteira_do_alvo", "Empate não julgado.", 409),
    ):
        desfechar(
            actor=gestor,
            processo_id=edital.processo_id,
            convocacao_id=convocada["id"],
            especie=nomes.DESISTENCIA_EXPRESSA,
            fundamento="Desistência expressa registrada em processo.",
            idempotency_key="tela-obsoleta-desfecho",
            correlation_id="teste",
        )
    vigente = apuracao_vigente(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None)
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert "A apuração das vagas está desatualizada." in pagina
    assert "um desfecho de convocação mudou quem ocupa vaga" in pagina
    assert (
        f"<li><strong>{vigente.ocupadas}</strong>Consideradas ocupadas na apuração</li>" in pagina
    ), "o número exibido é o que a apuração vigente apurou, e não um recalculado pela tela"


def test_o_historico_mostra_a_reclassificacao_com_fundamento_e_posicao_nova(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """`T077`, `FR-291`: quem lê o histórico precisa saber onde o reclassificado está **agora**.

    **A posição é derivada, e não guardada**: cada chamada seguinte a desloca, e uma coluna exigiria
    `UPDATE` numa tabela append-only. E a linha diz, com todas as letras, que ele continua
    habilitado — porque a reclassificação não afirma perda de habilitação (`D-008`).
    """
    from processo_seletivo.convocacao.application.desfechar import desfechar

    edital, _, _ = cenario_da_tela
    convocada = convocar(edital, gestor, proximo(edital), idempotency_key="hist-reclass")
    desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocada["id"],
        especie=nomes.RECLASSIFICACAO,
        fundamento="Não compareceu à chamada do item 7.2 do Edital 69/2026.",
        idempotency_key="hist-reclass-desfecho",
        correlation_id="teste",
    )
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(
        reverse("interface:convocacao-historico", args=[edital.id, MARCO])
    ).content.decode()

    assert "Reclassificação" in pagina
    assert "item 7.2 do Edital 69/2026" in pagina
    assert "na fila de chamada" in pagina
    assert "continua habilitado" in pagina


def test_a_trilha_do_edital_lista_os_atos_da_019_em_linguagem_humana(
    client, seletor_ligado, cenario_da_tela, gestor, settings
):
    """`T091`, `FR-296`: quem audita não tem por que aprender o vocabulário interno do sistema.

    **A trilha exibia `OCUPACAO_APURAR` cru**, e a `019` teria acrescentado mais quatro códigos à
    mesma tela. As frases dizem o ato praticado — *"Convocação praticada"* —, e não o nome da função
    que o praticou.
    """
    from processo_seletivo.convocacao.application.comunicar import comunicar
    from processo_seletivo.convocacao.application.desfechar import desfechar
    from processo_seletivo.interface.views import OPERACOES

    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    edital, _, _ = cenario_da_tela
    convocada = convocar(edital, gestor, proximo(edital), idempotency_key="trilha-conv")
    comunicar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocada["id"],
        idempotency_key="trilha-comunicar",
        correlation_id="teste",
    )
    desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocada["id"],
        especie=nomes.ACEITE,
        fundamento="Matrícula efetivada.",
        idempotency_key="trilha-desfecho",
        correlation_id="teste",
    )
    identificar(client, "carlos", ["gestor", "auditor"])

    pagina = client.get(reverse("interface:auditoria", args=[edital.id])).content.decode()

    assert "Convocação praticada" in pagina
    assert "Comunicação de convocação emitida" in pagina
    assert "Desfecho de convocação registrado" in pagina
    assert "Apuração de ocupação de vagas" in pagina
    for cru in ("CONVOCACAO_CONVOCAR", "CONVOCACAO_DESFECHAR", "OCUPACAO_APURAR"):
        assert cru not in pagina, "o código interno não aparece na tela de quem audita"
    for operacao in (
        "CONVOCACAO_CONVOCAR",
        "CONVOCACAO_DESFECHAR",
        "CONVOCACAO_COMUNICAR",
        "CONVOCACAO_ATESTAR",
    ):
        assert operacao in OPERACOES


def test_a_tela_identifica_a_pessoa_por_protocolo_e_nome_e_nao_por_uuid(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """**Achado do percurso conduzido**: a fila e os dois seletores saíam em UUID.

    Tecnicamente exato e operacionalmente inútil — quem vai convocar confere contra a lista
    publicada, e a lista publicada tem protocolo e nome. É a mesma lição que a fixture de inscrição
    da `009` registra ao gerar `INS-<ano>-NNNN` em vez de quatro dígitos nus: identificador sorteado
    é indistinguível de ruído.

    **O identificador continua sendo o valor que o formulário envia.** O que mudou é o que a pessoa
    lê — e é por isso que a asserção olha o texto, e não o `value` do `option`.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    edital, _, _ = cenario_da_tela
    alguem = proximo(edital)
    registro = Inscricao.objects.get(id=alguem)
    identificar(client, "carlos", ["gestor"])

    antes = abrir(client, edital).content.decode()

    assert registro.protocolo in antes, "a fila e o seletor nomeiam a pessoa"
    assert registro.nome in antes
    assert f'value="{alguem}"' in antes, "o formulário continua enviando o identificador"
    assert f">{alguem}<" not in antes, "mas nenhum UUID é oferecido como texto ao leitor"

    convocar(edital, gestor, alguem, idempotency_key="tela-protocolo")
    depois = abrir(client, edital).content.decode()

    assert f"{registro.protocolo} — {registro.nome}" in depois, (
        "e a chamada praticada também é lida por protocolo e nome"
    )


def test_o_atestado_nao_redireciona_para_fora_do_sistema(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """**`voltar` vem do corpo do pedido, e corpo de pedido é entrada do usuário.**

    Sem conferência, um formulário forjado noutro domínio levaria quem está autenticado na gestão
    para fora do sistema com um clique — e a página de destino veria um visitante que acabou de
    praticar um ato administrativo.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    edital, _, _ = cenario_da_tela
    alguem = Inscricao.objects.filter(edital=edital).first()
    identificar(client, "carlos", ["gestor"])

    resposta = client.post(
        reverse("interface:atestar", args=[alguem.id]),
        {
            "especie": "NAO_ACESSO_AO_AMBIENTE",
            "conclusao": "Não acessou o ambiente virtual.",
            "referencia_do_prazo": "Primeira semana letiva, item 9.4.",
            "voltar": "https://exemplo-malicioso.test/colher",
            "chave": "atestado-redirect",
        },
    )

    assert resposta.status_code == 302
    assert not resposta["Location"].startswith("http"), resposta["Location"]
    assert "exemplo-malicioso" not in resposta["Location"]


def test_o_efeito_de_ocupacao_cita_o_desfecho_que_o_produziu(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """`FR-294`: a proveniência precisa apontar para o ato que de fato produziu o efeito.

    **Apontar para a convocação faria a trilha da `016` citar a chamada como causa de uma exclusão
    que ela não causou.** Quem convoca não exclui ninguém — e a mesma chamada pode ter um desfecho
    sucedido por outro, de modo que o identificador da convocação não distingue os dois.
    """
    from processo_seletivo.convocacao.application.desfechar import desfechar
    from processo_seletivo.convocacao.models import DesfechoDaConvocacao

    edital, _, _ = cenario_da_tela
    convocada = convocar(edital, gestor, proximo(edital), idempotency_key="prov-conv")

    declarado = desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocada["id"],
        especie=nomes.DESISTENCIA_EXPRESSA,
        fundamento="Desistência expressa registrada em processo.",
        idempotency_key="prov-desfecho",
        correlation_id="teste",
    )

    desfecho = DesfechoDaConvocacao.objects.select_related("efeito").get(id=declarado["id"])
    assert str(desfecho.efeito.ato_de_origem_id) == declarado["id"]
    assert str(desfecho.efeito.ato_de_origem_id) != convocada["id"]
    assert desfecho.efeito.rotulo_da_origem == "desfecho de convocação"


def test_com_reclassificado_e_classificados_a_espera_a_tela_manda_pedir_a_faixa(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """O caso do TMD (FR-283, emendada): sem suplente no corte, o Centro mandava chamar de novo
    quem não entregou os documentos, com os demais sorteados ainda à espera."""
    from tests.fixtures.convocacao import montar_o_69
    from tests.integration.convocacao.test_reclassificacao_integrada import chamar_e_responder

    edital = montar_o_69(gestor, api_client, manager_headers, process_payload)
    identificar(client, "carlos", ["gestor"])
    chamar_e_responder(edital, gestor, proximo(edital), nomes.RECLASSIFICACAO, "tela-69")

    tela = abrir(client, edital).content.decode()
    centro = client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()

    assert "Solicitar a próxima faixa de classificação" in tela
    # A mesma ação que o Centro cobra: a tela dizia "Nenhum ato a praticar" (263, FR-16707).
    assert "Nenhuma ação pendente" not in tela
    assert "Quem foi reclassificado volta a esta fila depois" in tela
    assert "próxima da fila</strong>" not in tela
    # O ato é da presidência, e quem lê é o Gestor: vem entre os de outras pessoas, com o termo.
    assert "solicitar a próxima faixa de classificação" in centro.lower()
    assert "convocar o próximo suplente" not in centro.lower()
    assert "convocar a próxima pessoa da fila" not in centro.lower()


def test_a_vaga_nova_ja_chamada_nao_pede_outra_faixa(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """Todos aceitaram, surgiu uma vaga e a pessoa dela já foi chamada: nem o Centro nem a
    convocação mandam trazer mais alguém (133, FR-4547). Mandavam, e a segunda chamada saía."""
    from tests.fixtures.convocacao import montar_o_69
    from tests.integration.convocacao.test_chamada_alem_das_vagas import pedir_a_faixa_seguinte
    from tests.integration.convocacao.test_reclassificacao_integrada import chamar_e_responder
    from tests.integration.ocupacao.test_acrescimo import acrescentar

    edital = montar_o_69(gestor, api_client, manager_headers, process_payload, reserva="UNLIMITED")
    identificar(client, "carlos", ["gestor"])
    chamar_e_responder(edital, gestor, proximo(edital), nomes.ACEITE, "tela-alem")
    acrescentar(edital, gestor, chave="tela-alem-vaga")
    pedir_a_faixa_seguinte(edital, gestor, "tela-alem-faixa")
    convocar(edital, gestor, proximo(edital), idempotency_key="tela-alem-2")

    tela = abrir(client, edital).content.decode()
    centro = client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()

    assert "sem chamada em aberto" not in tela
    assert "solicitar a próxima faixa" not in centro.lower()
    assert "convocar o próximo suplente" not in centro.lower()
    assert "convocar a próxima pessoa da fila" not in centro.lower()
