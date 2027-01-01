"""O indeferido na verificação deixa a vaga reservada, nos dois modelos de ingresso (201, 164).

A retirada da reserva só vale antes da Etapa que o corte governa (164, FR-7027). Até a versão 3, os
dois modelos punham a verificação da autodeclaração **depois** da análise documental: o derivado
dizia que o indeferido perdia a vaga reservada, e a ocupação continuava a contá-lo nela. A versão 4
inverte as duas. O roteiro abaixo percorre o certame pelos comandos, **na ordem das Etapas que o
Edital declara** — e por isso o mesmo roteiro, na versão 3, mostra o defeito que a 4 corrige.

O quadro do polo cai a 1 vaga de ampla, 1 PcD e 2 PPI, como faria a Unidade que oferta menos: o que
se confere é quem ocupa, e não o tamanho do quadro.
"""

import copy
from collections import Counter
from dataclasses import replace
from datetime import timedelta
from uuid import UUID

import pytest
from django.utils import timezone

from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import calcular_corte
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import (
    continuar_corte,
    emitir_corte,
)
from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.convocacao.application.convocar import convocar, verificar_chamada
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.convocacao.domain.orientacao import Orientacao
from processo_seletivo.editais.domain.validation import ETAPA_SEM_ATO_DEPENDENTE
from processo_seletivo.editais.models.perfis import LinhaDoQuadroDeVagas, PerfilVaga
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.interface import andamento
from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
from processo_seletivo.processos.models import Edital
from processo_seletivo.resultados.application.consolidacao import consolidar
from processo_seletivo.resultados.application.ocorrencia import registrar_ocorrencia
from processo_seletivo.resultados.application.prontidao import participacao
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures import recursos
from tests.fixtures.comissao import alocar_em, constituir, inscrever
from tests.fixtures.mesa import distribuir_para
from tests.fixtures.modelos_de_edital import (
    ELABORADORA,
    achados_da_submissao,
    aplicar_referencia,
)
from tests.fixtures.publicacao import encerrar_inscricoes, levar_a_publicacao
from tests.fixtures.sorteio import METODO

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

SORTEIO = "ingresso-por-sorteio-com-reserva"
TITULOS = "ingresso-por-titulos-com-reserva"
MODELOS = (SORTEIO, TITULOS)
QUADRO = {None: 1, "PcD": 1, "PPI": 2}
#: Meses de docência de cada inscrição, na ordem: a única nota que o roteiro dos títulos dá.
MESES = (36, 34, 30, 26, 22, 18, 14, 10, 6)


class Certame:
    """O derivado publicado, a presidência e o Perfil P01, conduzidos pelos comandos do GPS."""

    def __init__(self, edital, gestor, *, quantos_ppi):
        self.edital = edital
        self.gestor = gestor
        self.processo = edital.processo
        self.presidente = ator_institucional("maria")
        self.passos = 0
        conteudo = edital.versoes_consolidadas.latest("materialized_at").content
        self.perfil = next(p for p in conteudo["profiles"] if p["code"] == "P01")
        (self.marco,) = self.perfil["classificationMilestones"]
        self.listas = {m["code"]: m["id"] for m in self.perfil["competitionModalities"]}
        etapas = conteudo["stages"]
        self.governada = next(
            e for e in etapas if e["id"] == self.marco["cutRule"]["governedStage"]
        )
        self.verificacao = next(e for e in etapas if e["modalityCodes"] == ["PPI"])
        self.titulos = next((e for e in etapas if e["forma"] == "PONTUADA"), None)
        self.membros = constituir(
            gestor, self.processo, [("maria", Funcao.PRESIDENTE), ("joao", Funcao.MEMBRO)]
        )
        for etapa in etapas:
            alocar_em(gestor, self.processo, self.membros["joao"], edital, etapa["id"])
        # A primeira é da ampla; as outras concorrem à PPI, e à ampla também.
        self.inscricoes = inscrever(
            edital,
            1 + quantos_ppi,
            perfil=self.perfil["id"],
            modalidades=dict.fromkeys(range(1, 1 + quantos_ppi), self.listas["PPI"]),
        )

    def _ato(self, comando, **campos):
        self.passos += 1
        return comando(
            actor=campos.pop("actor", self.presidente),
            processo_id=self.processo.id,
            idempotency_key=f"verificacao-antes-{self.passos:04d}",
            correlation_id="teste",
            **campos,
        )

    def _recorte(self, lista):
        return {
            "perfil_id": self.perfil["id"],
            "marco_id": self.marco["id"],
            "lista_id": self.listas.get(lista),
        }

    # --- as Etapas

    def avaliar(self, etapa, sentidos, *, criterios=None):
        """Distribui, conclui e consolida `{inscrição: sentido}` — ou `None`, na Etapa de nota."""
        from processo_seletivo.avaliacoes.application.avaliacao import concluir

        self.passos += 1
        cenario = {
            "edital": self.edital,
            "processo": self.processo,
            "membros": self.membros,
            "etapa": etapa["id"],
        }
        distribuir_para(
            cenario, self.gestor, ["joao"], list(sentidos), chave=f"lote-{self.passos:04d}"
        )
        versao = self.edital.versoes_consolidadas.latest("materialized_at")
        for inscricao, sentido in sentidos.items():
            concluir(
                ator=ator_institucional("joao"),
                edital=self.edital,
                etapa_id=etapa["id"],
                inscricao_id=inscricao.id,
                pontuacao=None,
                sentido=sentido,
                criterios=criterios(inscricao) if criterios else None,
                parecer="Conferido.",
                expected_revision=1,
                versao_reconhecida=versao.id,
                correlation_id="teste",
            )
        self._ato(
            consolidar,
            edital_id=self.edital.id,
            etapa_id=etapa["id"],
            inscricao_ids=[i.id for i in sentidos],
        )

    def faltar(self, inscricao):
        self._ato(
            registrar_ocorrencia,
            edital_id=self.edital.id,
            etapa_id=self.verificacao["id"],
            inscricao_ids=[inscricao.id],
            motivo="Não compareceu à entrevista.",
        )

    def analisar_quem_participa(self):
        """Defere os documentos de quem a Etapa recebe e ainda não tem resultado nela."""
        participantes, _, _ = participacao(edital=self.edital, etapa_id=self.governada["id"])
        feitas = set(
            ResultadoEtapa.vigentes.filter(etapa_id=self.governada["id"]).values_list(
                "inscricao_id", flat=True
            )
        )
        a_analisar = [i for i in self.inscricoes if i.id in participantes - feitas]
        if a_analisar:
            self.avaliar(self.governada, dict.fromkeys(a_analisar, "FAVORAVEL"))
        return a_analisar

    # --- a ordem, o corte e a ocupação

    def classificar(self):
        if self.titulos is None:
            self._sortear()
            return
        por_id = {i.id: MESES[posicao] for posicao, i in enumerate(self.inscricoes)}
        docencia = "Experiência como docente em instituições de ensino"

        def ficha(inscricao):
            return [
                {
                    "criterionId": criterio["id"],
                    # O critério de valor fixo se responde em pontos, e o de tempo, em quantidade.
                    ("quantidade" if criterio["pointsPerUnit"] else "pontos"): str(
                        por_id[inscricao.id] if criterio["name"] == docencia else 0
                    ),
                    "justificativa": "",
                }
                for criterio in self.titulos["criteria"]
            ]

        self.avaliar(self.titulos, dict.fromkeys(self.inscricoes), criterios=ficha)
        for lista in (None, "PPI"):
            recorte = self._recorte(lista)
            self._ato(
                emitir_ordem,
                edital_id=self.edital.id,
                **recorte,
                confirmacao_do_calculo=assinatura_da_proposta(
                    calcular_ordem(edital=self.edital, **recorte)
                ),
            )

    def _sortear(self):
        from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
        from processo_seletivo.sorteios.application.relacao import publicar_relacao
        from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
        from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste

        relacoes = [
            self._ato(publicar_relacao, edital_id=self.edital.id, **self._recorte(lista))["relacao"]
            for lista in (None, "PPI")
        ]
        ocorrencia = self._ato(
            observar_ocorrencia,
            fonte=METODO["source"],
            referencia=METODO["occurrence"],
            fonte_externa=FonteDeTeste(),
        )["ocorrencia"]
        for relacao in relacoes:
            self._ato(
                constituir_sorteio,
                edital_id=self.edital.id,
                relacao_id=relacao,
                ocorrencia_id=ocorrencia,
            )

    def cortar(self):
        for lista in (None, "PPI"):
            recorte = self._recorte(lista)
            self._ato(
                emitir_corte,
                edital_id=self.edital.id,
                **recorte,
                confirmacao_do_calculo=assinatura_do_corte(
                    calcular_corte(edital=self.edital, **recorte)
                ),
            )

    def chamar_a_faixa_seguinte(self, lista, quantidade):
        self._ato(
            continuar_corte,
            edital_id=self.edital.id,
            **self._recorte(lista),
            quantidade=quantidade,
            motivo="As vagas reservadas de quem deixou a lista PPI.",
        )

    def apurar(self, motivo=""):
        for lista in (None, "PPI"):
            self._ato(
                emitir_apuracao,
                actor=self.gestor,
                edital_id=self.edital.id,
                **self._recorte(lista),
                motivo=motivo,
            )

    # --- o que se lê

    def ordem(self, lista):
        ato = AtoDeOrdenacao.objects.get(
            edital=self.edital,
            marco_id=self.marco["id"],
            lista_id=self.listas.get(lista),
            sucessores__isnull=True,
        )
        por_id = {i.id: i for i in self.inscricoes}
        posicoes = ato.posicoes.filter(posicao__isnull=False).order_by("posicao")
        return [por_id[p.inscricao_id] for p in posicoes]

    def ocupadas(self, lista):
        return self._contexto(lista)["apuracao"].ocupadas

    def fila(self, lista):
        """Quem será chamado para as vagas do recorte, na ordem."""
        chamaveis = {str(i) for i in self._contexto(lista)["fila"]}
        return [i for i in self.ordem(lista) if str(i.id) in chamaveis]

    def regularizaveis(self, lista):
        return {str(i) for i in self._contexto(lista)["regularizaveis"]}

    def causas(self, lista):
        return self._contexto(lista)["causasDeObsolescencia"]

    def ocupando(self, lista):
        return self._contexto(lista)["ocupando"]

    def regularizar(self, lista, inscricao):
        """Chama o indeferido na análise para regularizar, e registra que ele regularizou."""
        recorte = self._recorte(lista)
        chamada = self._ato(
            convocar,
            actor=self.gestor,
            edital_id=self.edital.id,
            perfil_id=UUID(recorte["perfil_id"]),
            marco_id=UUID(recorte["marco_id"]),
            lista_id=UUID(recorte["lista_id"]),
            inscricao_id=inscricao.id,
            fundamento="Regularizar a documentação.",
            vencimento=timezone.now() + timedelta(days=5),
            orientacao=Orientacao(
                tipo="PRESENCIAL",
                o_que_fazer="Entregar o documento que faltou.",
                local="Secretaria",
                inicio=timezone.now() + timedelta(days=2),
            ),
        )
        self._ato(
            desfechar,
            actor=self.gestor,
            convocacao_id=UUID(chamada["id"]),
            especie="REGULARIZACAO",
            fundamento="Entregou o documento.",
            outros_canais=True,
        )

    def verificar_a_chamada(self, lista, inscricao):
        """As recusas da chamada individual, sem praticá-la."""
        recorte = self._recorte(lista)
        return verificar_chamada(
            edital=self.edital,
            perfil=UUID(recorte["perfil_id"]),
            marco=UUID(recorte["marco_id"]),
            lista=UUID(recorte["lista_id"]),
            inscricao=inscricao.id,
            especie="",
            agora=timezone.now(),
        )

    def _contexto(self, lista):
        return contexto_do_recorte(edital=self.edital, **self._recorte(lista))


def _reduzir_o_quadro(edital):
    """As vagas do P01 que a Unidade oferta, antes de submeter — e o método que se pode sortear."""
    perfil = PerfilVaga.objects.get(edital=edital, code="P01")
    for linha in LinhaDoQuadroDeVagas.objects.filter(perfil=perfil).select_related("modalidade"):
        linha.vagas_imediatas = QUADRO[linha.modalidade.code if linha.modalidade else None]
        linha.save(update_fields=["vagas_imediatas"])
    PerfilVaga.objects.filter(pk=perfil.pk).update(immediate_vacancies=sum(QUADRO.values()))
    edital.refresh_from_db()
    if edital.metodo_de_sorteio_comum:
        Edital.objects.filter(pk=edital.pk).update(metodo_de_sorteio_comum=METODO)


@pytest.fixture
def certame(vazio_sem_publicado, gestor, api_client, monkeypatch, raiz_de_arquivos):
    def montar(chave, *, versao=None, quantos_ppi=8):
        pacote = catalogo.do_pacote()
        if versao is not None:
            um_so = catalogo.Catalogo([replace(pacote.modelo(chave), atual=versao)], pacote.raiz)
            monkeypatch.setattr(catalogo, "atual", lambda: um_so)
        # As inscrições abriram há cinco dias, e a Retificação as encerra: o certame corre hoje.
        hoje = timezone.localdate()
        aplicar_referencia(
            vazio_sem_publicado,
            ator_institucional(*ELABORADORA),
            chave=chave,
            ancora=hoje - timedelta(days=5),
        )
        edital = levar_a_publicacao(
            api_client,
            vazio_sem_publicado,
            regravar_rascunho=False,
            antes_de_submeter=_reduzir_o_quadro,
        )
        edital = encerrar_inscricoes(api_client, edital, timezone.now() - timedelta(days=1))
        return Certame(edital, gestor, quantos_ppi=quantos_ppi)

    return montar


def _ate_a_verificacao(certame):
    """Classifica, corta e percorre as Etapas na ordem do Edital: a primeira pessoa da PPI é
    indeferida, e a segunda falta. As duas fora da vaga da ampla, que as tiraria da reserva sozinha.
    """
    certame.classificar()
    certame.cortar()
    da_vaga_da_ampla = certame.ordem(None)[: QUADRO[None]]
    indeferida, ausente, *seguintes = [i for i in certame.ordem("PPI") if i not in da_vaga_da_ampla]
    analise_antes = certame.governada["order"] < certame.verificacao["order"]
    if analise_antes:
        certame.analisar_quem_participa()
    certame.avaliar(certame.verificacao, {indeferida: "DESFAVORAVEL"})
    certame.faltar(ausente)
    if not analise_antes:
        certame.analisar_quem_participa()
    certame.apurar()
    return indeferida, ausente, seguintes


@pytest.mark.parametrize("chave", MODELOS)
def test_o_indeferido_e_o_ausente_deixam_a_reserva_e_a_vaga_vai_ao_proximo(certame, chave):
    c = certame(chave)
    indeferida, ausente, seguintes = _ate_a_verificacao(c)

    assert c.ocupadas("PPI") == 0
    assert not {indeferida, ausente} & set(c.fila("PPI"))

    # O corte do sorteio já traz quinze suplentes; o dos títulos não traz nenhum, e quem conduz
    # emite a faixa seguinte. Verificam-se quatro pessoas, e **as últimas ninguém verifica**.
    if chave == TITULOS:
        c.chamar_a_faixa_seguinte("PPI", 4)
        c.chamar_a_faixa_seguinte(None, 2)
    c.avaliar(c.verificacao, dict.fromkeys(seguintes[:4], "FAVORAVEL"))
    c.analisar_quem_participa()
    c.apurar("A faixa seguinte e a verificação dela.")

    assert c.fila("PPI")[: QUADRO["PPI"]] == seguintes[: QUADRO["PPI"]]
    # As duas continuam na ampla: na ordem, analisadas pela faixa dela, e chamáveis por ela.
    assert {indeferida, ausente} <= set(c.fila(None))


@pytest.mark.parametrize("chave", MODELOS)
def test_a_verificacao_depois_da_analise_tambem_tira_da_vaga_reservada(certame, chave):
    """164, FR-7014 e FR-7027, emendadas: a versão 3 verificava depois da análise, e o indeferido e
    o ausente ocupavam a vaga reservada e eram chamados por ela."""
    c = certame(chave, versao=3)
    indeferida, ausente, _ = _ate_a_verificacao(c)

    assert c.ocupadas("PPI") == 0
    assert not {indeferida, ausente} & set(c.fila("PPI"))
    assert not {str(indeferida.id), str(ausente.id)} & c.regularizaveis("PPI")
    assert indeferida.id in {i.id for i in c.ordem("PPI")}, "a lista publicada não muda"


@pytest.mark.parametrize("chave", MODELOS)
def test_o_indeferimento_depois_da_apuracao_a_torna_obsoleta(certame, chave):
    c = certame(chave, versao=3)
    c.classificar()
    c.cortar()
    c.analisar_quem_participa()
    c.apurar()
    assert c.ocupadas("PPI") == QUADRO["PPI"]
    assert "resultado_posterior" not in c.causas("PPI")
    da_vaga_da_ampla = c.ordem(None)[: QUADRO[None]]
    titular = next(i for i in c.ordem("PPI") if i not in da_vaga_da_ampla)

    c.avaliar(c.verificacao, {titular: "DESFAVORAVEL"})

    assert "resultado_posterior" in c.causas("PPI")
    assert "resultado_posterior" not in c.causas(None), "na ampla ela continua"
    c.apurar("A banca indeferiu uma pessoa.")
    assert c.ocupadas("PPI") == QUADRO["PPI"] - 1
    assert "resultado_posterior" not in c.causas("PPI")


@pytest.mark.parametrize("chave", MODELOS)
def test_pela_vaga_reservada_so_se_chama_quem_a_banca_ouviu(certame, chave):
    c = certame(chave, versao=3)
    c.classificar()
    c.cortar()
    c.analisar_quem_participa()
    c.apurar()
    proxima = c.fila("PPI")[0]

    with pytest.raises(DomainError) as erro:
        c.verificar_a_chamada("PPI", proxima)
    assert erro.value.code == "sem_a_verificacao"

    c.avaliar(c.verificacao, {proxima: "FAVORAVEL"})
    c.verificar_a_chamada("PPI", proxima)


def deferir_o_recurso(c, inscricao, etapa):
    """O recurso contra o resultado da Etapa, deferido, com o sucessor habilitado."""
    resultado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=etapa["id"])
    versao = c.edital.versoes_consolidadas.latest("materialized_at")
    recurso = recursos.interpor(inscricao=inscricao, versao=versao, resultado=resultado)
    recursos.admitir(recurso)
    decisao = recursos.decidir(
        recurso,
        protegido=resultado,
        consequencia="HABILITADA",
        forma="DECISORIA",
        sentido="FAVORAVEL",
        versao=versao,
    )
    recursos.superar(resultado, decisao)


# --- os achados da revisão independente de 27/12/2026 ---------------------------------------------


def _titulares_da_ppi(c):
    da_vaga_da_ampla = c.ordem(None)[: QUADRO[None]]
    return [i for i in c.ordem("PPI") if i not in da_vaga_da_ampla]


def test_quem_regularizou_e_a_banca_indeferiu_depois_deixa_a_vaga(certame):
    """A inclusão da regularização corria depois do filtro da habilitação, e a mantinha na vaga."""
    c = certame(SORTEIO, versao=3)
    c.classificar()
    c.cortar()
    alvo = _titulares_da_ppi(c)[0]
    participantes, _, _ = participacao(edital=c.edital, etapa_id=c.governada["id"])
    c.avaliar(
        c.governada,
        {
            i: "DESFAVORAVEL" if i == alvo else "FAVORAVEL"
            for i in c.inscricoes
            if i.id in participantes
        },
    )
    c.apurar()
    c.regularizar("PPI", alvo)
    assert str(alvo.id) in c.ocupando("PPI")

    c.avaliar(c.verificacao, {alvo: "DESFAVORAVEL"})
    assert "resultado_posterior" in c.causas("PPI")
    c.apurar("A banca indeferiu.")

    assert str(alvo.id) not in c.ocupando("PPI")
    assert c.ocupadas("PPI") == QUADRO["PPI"] - 1


@pytest.mark.parametrize("chave", MODELOS)
def test_o_recurso_deferido_contra_a_banca_tambem_envelhece_a_apuracao(certame, chave):
    c = certame(chave, versao=3)
    c.classificar()
    c.cortar()
    c.analisar_quem_participa()
    titular = _titulares_da_ppi(c)[0]
    c.avaliar(c.verificacao, {titular: "DESFAVORAVEL"})
    c.apurar()
    assert "resultado_posterior" not in c.causas("PPI")

    deferir_o_recurso(c, titular, c.verificacao)

    assert "resultado_posterior" in c.causas("PPI")


def test_o_indeferimento_de_quem_a_faixa_nao_alcancou_nao_pede_nova_apuracao(certame):
    c = certame(TITULOS)
    c.classificar()
    c.cortar()
    *outros, ultima = c.ordem("PPI")
    c.avaliar(c.verificacao, dict.fromkeys(outros, "FAVORAVEL"))
    c.analisar_quem_participa()
    c.apurar()

    c.avaliar(c.verificacao, {ultima: "DESFAVORAVEL"})

    assert c.causas("PPI") == []


def test_o_recurso_contra_a_banca_impede_dar_a_vaga_por_vazia(certame):
    """Com só a Etapa governada perguntada, a vaga de quem recorria podia sair da reserva."""
    from processo_seletivo.interface.destinacao_da_vaga import Composicao
    from processo_seletivo.ocupacao.application.destinacao import leitura_da_vaga

    c = certame(TITULOS, versao=3, quantos_ppi=2)
    c.classificar()
    c.cortar()
    c.analisar_quem_participa()
    ppi = c.ordem("PPI")
    c.avaliar(c.verificacao, dict.fromkeys(ppi, "DESFAVORAVEL"))
    c.apurar()
    recursos.interpor(
        inscricao=ppi[0],
        versao=c.edital.versoes_consolidadas.latest("materialized_at"),
        resultado=ResultadoEtapa.vigentes.get(inscricao=ppi[0], etapa_id=c.verificacao["id"]),
    )

    leitura = leitura_da_vaga(edital=c.edital, **c._recorte("PPI"), fatos_externos=Composicao())

    assert "recurso_da_eliminacao_pendente" in {
        i.codigo for i in leitura["situacao"]["impedimentos"]
    }
    assert leitura["restantes"], "quem recorre ainda pode voltar"


def test_o_sorteio_que_enumera_a_etapa_governada_tambem_espera_o_corte(certame):
    """No sorteio a Etapa enumerada só dá visibilidade, e não dispensa a espera (014, FR-214)."""
    c = certame(SORTEIO)
    conteudo = copy.deepcopy(c.edital.versoes_consolidadas.latest("materialized_at").content)
    for perfil in conteudo["profiles"]:
        for marco in perfil["classificationMilestones"]:
            marco["stages"] = [c.governada["id"]]

    participantes, _, aguardando = participacao(
        edital=c.edital, etapa_id=c.governada["id"], conteudo=conteudo
    )

    assert participantes == set()
    assert aguardando == {i.id for i in c.inscricoes}


def test_a_verificacao_recebe_todos_os_inscritos_e_so_retem_a_analise_deles(certame):
    """O que a ordem nova custa: antes do corte, a Etapa alcança a lista inteira, e não a faixa.

    Quem concorre à PPI e ninguém verificou espera — inclusive para a análise que faria pela ampla.
    Os outros seguem.
    """
    c = certame(SORTEIO)
    c.classificar()
    c.cortar()
    ampla, *ppi = c.inscricoes
    participantes, _, _ = participacao(edital=c.edital, etapa_id=c.verificacao["id"])
    assert participantes == {i.id for i in ppi}

    c.avaliar(c.verificacao, dict.fromkeys(ppi[:3], "FAVORAVEL"))

    participantes, _, aguardando = participacao(edital=c.edital, etapa_id=c.governada["id"])
    assert participantes == {i.id for i in (ampla, *ppi[:3])}
    assert aguardando == {i.id for i in ppi[3:]}


@pytest.mark.parametrize("chave", MODELOS)
def test_ninguem_e_analisado_nem_ocupa_a_reserva_antes_da_verificacao(certame, chave):
    """FR-12767: a espera vale antes do primeiro resultado da verificação, e não só depois dele."""
    c = certame(chave)
    c.classificar()
    c.cortar()
    ampla, *ppi = c.inscricoes

    assert c.analisar_quem_participa() == [ampla]
    _, _, aguardando = participacao(edital=c.edital, etapa_id=c.governada["id"])
    assert aguardando == {i.id for i in ppi}

    c.avaliar(c.verificacao, dict.fromkeys(ppi, "FAVORAVEL"))
    c.analisar_quem_participa()
    c.apurar()
    assert c.ocupadas("PPI") == QUADRO["PPI"]


def _celula(certame, tipo, lista):
    lido = andamento.do_edital(certame.edital, certame.presidente)
    perfil = next(p for p in lido.perfis if p.perfil["id"] == certame.perfil["id"])
    if tipo == andamento.ETAPA:
        pontos = [p for p in perfil.pontos if p.etapa and p.etapa["id"] == certame.governada["id"]]
    else:
        pontos = [p for p in perfil.pontos if p.tipo == tipo]
    (ponto,) = pontos
    return ponto.celula(certame.listas.get(lista))


@pytest.mark.parametrize("verificadas", (0, 1))
def test_a_vaga_reservada_nao_vai_a_ampla_enquanto_alguem_espera_a_verificacao(
    certame, verificadas
):
    """FR-12768: nem o Centro oferece a apuração, nem o comando a aceita se ela ceder a vaga.

    No modelo por títulos, que reverte pelo saldo, apurar com cotista à espera cedia as duas vagas.
    """
    c = certame(TITULOS)
    c.classificar()
    c.cortar()
    ppi = c.ordem("PPI")
    if verificadas:
        c.avaliar(c.verificacao, dict.fromkeys(ppi[:verificadas], "FAVORAVEL"))
    c.analisar_quem_participa()

    assert _celula(c, andamento.ETAPA, None).situacao == andamento.DEPOIS
    assert _celula(c, andamento.APURACAO, None).situacao == andamento.PENDENTE
    assert _celula(c, andamento.APURACAO, "PPI").situacao == andamento.DEPOIS
    with pytest.raises(DomainError) as recusa:
        c.apurar()
    assert recusa.value.code == "cessao_antes_da_verificacao"

    c.avaliar(c.verificacao, dict.fromkeys(ppi[verificadas:], "FAVORAVEL"))
    c.analisar_quem_participa()
    assert _celula(c, andamento.APURACAO, "PPI").situacao == andamento.PENDENTE
    c.apurar("Depois da verificação.")
    apuracao = c._contexto("PPI")["apuracao"]
    assert (apuracao.efetivas, apuracao.ocupadas) == (2, 2)


def _avisos(edital, chave, *, versao, monkeypatch, substituindo=False):
    pacote = catalogo.do_pacote()
    um_so = catalogo.Catalogo([replace(pacote.modelo(chave), atual=versao)], pacote.raiz)
    monkeypatch.setattr(catalogo, "atual", lambda: um_so)
    aplicar_referencia(
        edital,
        ator_institucional(*ELABORADORA),
        chave=chave,
        idem=f"avisos-{versao:04d}",
        substituindo=substituindo,
    )
    return Counter(achado.code for achado in achados_da_submissao(edital))


@pytest.mark.parametrize("chave", MODELOS)
@pytest.mark.usefixtures("em_dezembro_de_2026")
def test_a_versao_nova_perde_o_aviso_da_etapa_sem_efeito_e_nao_ganha_outro(
    vazio_sem_publicado, monkeypatch, chave
):
    """225, FR-12715: as duas verificações da versão 3 eram acusadas na Revisão."""
    antes = _avisos(vazio_sem_publicado, chave, versao=3, monkeypatch=monkeypatch)
    depois = _avisos(
        vazio_sem_publicado, chave, versao=4, monkeypatch=monkeypatch, substituindo=True
    )

    assert antes[ETAPA_SEM_ATO_DEPENDENTE] == 2
    assert depois[ETAPA_SEM_ATO_DEPENDENTE] == 0
    assert depois - antes == Counter()
