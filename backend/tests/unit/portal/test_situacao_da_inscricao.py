"""A situação da inscrição, degrau por degrau, sem banco (063, D-002).

A precedência é a regra da feature, e por isso cada degrau tem caso próprio **e** cada par de
degraus vizinhos tem o caso em que os dois se aplicam e o de cima vence. Os objetos são montados em
memória: a função é pura, e um teste que precisasse do banco para provar uma tabela de precedência
estaria provando outra coisa.
"""

import inspect
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from processo_seletivo.convocacao.domain import nomes as convocacao_nomes
from processo_seletivo.convocacao.domain import o_que_fazer
from processo_seletivo.portal import atendimento, obrigacoes, situacao
from processo_seletivo.recursos.application.selectors import (
    AGUARDANDO_JULGAMENTO,
    DECIDIDO,
)

INSTANTE = datetime(2026, 9, 23, 13, 0, tzinfo=UTC)
PPI = uuid.uuid4()

PERFIL = {
    "id": "perfil",
    "competitionModalities": [{"id": str(PPI), "name": "Pessoas pretas, pardas e indígenas"}],
    "reserveType": "LIMITED",
    "reserveLimit": 9,
    "callForm": "INDIVIDUAL_MESSAGE",
}


def inscricao():
    return SimpleNamespace(id=uuid.uuid4(), edital_id=uuid.uuid4(), submitted_at=INSTANTE)


def cartao(
    *,
    lista_id=None,
    lista="Ampla concorrência",
    posicao=8,
    natureza="DEFINITIVA",
    classificada=True,
    motivo="",
    marco="Classificação final",
    codigo="M1",
):
    rotulo = {"DEFINITIVA": "Resultado definitivo", "PRELIMINAR": "Resultado preliminar"}
    return {
        "publicacao": SimpleNamespace(
            id=uuid.uuid4(),
            lista_id=lista_id,
            natureza=natureza,
            publicado_em=INSTANTE,
            get_natureza_display=lambda: rotulo[natureza],
        ),
        "marco": marco,
        "marco_codigo": codigo,
        "natureza_rotulo": rotulo[natureza],
        "lista": lista,
        "lista_id": lista_id,
        "classificada": classificada,
        "posicao": posicao if classificada else None,
        "compartilhada": False,
        "pontuacao": "7,50" if classificada else "",
        "motivo": motivo,
    }


def convocacao(*, lista_id=None, vencimento=INSTANTE, especie="Para vaga inicial"):
    return SimpleNamespace(
        id=uuid.uuid4(),
        lista_id=lista_id,
        chamada=1,
        vencimento=vencimento,
        criado_em=INSTANTE,
        get_especie_display=lambda: especie,
        # A frase do prazo não iniciado é a do canal (125, FR-3999): sem comunicação e com a forma
        # já lida, como a visibilidade a deixa, a da mensagem — a de sempre.
        comunicacoes=SimpleNamespace(all=lambda: []),
        forma_lida=None,
    )


def desfecho(especie, atestado=None):
    return SimpleNamespace(
        especie=especie,
        fundamento="Registro da comissão.",
        registrado_em=INSTANTE,
        get_especie_display=lambda: especie,
        atestado=SimpleNamespace(especie=atestado) if atestado else None,
    )


def eliminada(etapa="Prova didática", motivo="pontuação inferior à nota mínima"):
    return {"id": uuid.uuid4(), "etapa": etapa, "habilitada": False, "motivo": motivo}


def calcular(**kwargs):
    argumentos = {
        "inscricao": inscricao(),
        "perfil": PERFIL,
        "cartoes": [],
        "resultados_das_etapas": [],
        "convocacao": None,
        "desfecho": None,
        "estado": None,
        "requerimento": "",
        "recorriveis": [],
        "recursos": [],
    }
    argumentos.update(kwargs)
    if argumentos["convocacao"] is not None and "atendimento" not in kwargs:
        # A mesma leitura que a view faz, sobre os mesmos fatos (214, FR-11812).
        politica = argumentos.get("politica_do_requerimento")
        argumentos["atendimento"] = atendimento.do_candidato(
            inscricao=argumentos["inscricao"],
            obrigacoes=argumentos.get("obrigacoes"),
            politica=politica,
            requerimento=argumentos["requerimento"],
            estado=argumentos["estado"],
            desfecho=argumentos["desfecho"],
            vencimento=argumentos["convocacao"].vencimento,
            status_do_processo=(
                "ENCERRADO"
                if getattr(kwargs.get("obrigacoes"), "momento", "")
                == obrigacoes.ENCERRADA_PELO_PROCESSO
                else politica.estado_final_do_processo
                if politica
                else ""
            ),
        )
    return situacao.situacao_da_inscricao(**argumentos)


def textos(resultado):
    return " ".join(linha.texto for linha in resultado.porque)


EM_CURSO = convocacao_nomes.CONVOCADO_PRAZO_EM_CURSO


class TestCadaDegrau:
    def test_desfecho_aceite_e_vaga_confirmada(self):
        resultado = calcular(
            convocacao=convocacao(),
            desfecho=desfecho(convocacao_nomes.ACEITE),
            estado=convocacao_nomes.DESFECHADO,
        )
        assert resultado.rotulo == "Vaga confirmada"
        # Duas camadas (156, FR-1172 revista): a frase simples no texto, e o fundamento gravado,
        # com a data do registro, só no recolhido.
        assert "A comissão confirmou a sua vaga em 23/09/2026." in textos(resultado)
        assert "Registro da comissão." not in textos(resultado)
        assert resultado.porque[0].fundamento == "Registrado em 23/09/2026: Registro da comissão."
        assert resultado.porque[0].rotulo_do_fundamento == "Fundamento do registro"
        # Diz e leva (241, FR-14306): "Nada por enquanto." calava o que vem depois.
        assert resultado.o_que_fazer.principal == "Você não precisa enviar mais nada por aqui."
        assert resultado.o_que_fazer.link_rotulo == "Ver o que vem depois"
        assert resultado.o_que_fazer.link.endswith("/convocacao")
        assert not resultado.provisoria

    @pytest.mark.parametrize("especie", convocacao_nomes.ESPECIES_DE_DESFECHO)
    def test_cada_desfecho_tem_o_rotulo_da_tabela(self, especie):
        resultado = calcular(
            convocacao=convocacao(),
            desfecho=desfecho(especie, atestado=convocacao_nomes.ATESTADO_NAO_ENTREGA_PRESENCIAL),
        )
        assert resultado.rotulo == situacao.DESFECHOS[especie]
        assert resultado.codigo == f"DESFECHO_{especie}"

    @pytest.mark.parametrize("especie", convocacao_nomes.ESPECIES_DE_DESFECHO)
    def test_cada_desfecho_diz_a_frase_simples_e_recolhe_o_fundamento(self, especie):
        """156, FR-6400, FR-6406: a primeira linha do porquê é a frase da espécie."""
        resultado = calcular(
            convocacao=convocacao(),
            desfecho=desfecho(especie, atestado=convocacao_nomes.ATESTADO_NAO_ENTREGA_PRESENCIAL),
        )
        primeira = resultado.porque[0]
        assert primeira.texto.startswith(("A comissão ", "O prazo desta convocação"))
        assert "23/09/2026" in primeira.texto
        assert primeira.fundamento.endswith("Registro da comissão.")

    def test_convocacao_aberta_e_convocado(self):
        resultado = calcular(convocacao=convocacao(), estado=EM_CURSO)
        assert resultado.codigo == situacao.CONVOCADO
        assert resultado.provisoria
        assert "pela lista Ampla concorrência" in textos(resultado)
        assert "1ª chamada" in textos(resultado)

    def test_eliminado_em_etapa(self):
        resultado = calcular(resultados_das_etapas=[eliminada()])
        assert resultado.rotulo == "Eliminado"
        assert "Prova didática" in textos(resultado)
        assert "nota mínima" in textos(resultado)

    def test_classificado_em_definitiva_aguarda_chamada(self):
        resultado = calcular(cartoes=[cartao()])
        assert resultado.rotulo == "Aguardando chamada"
        assert resultado.provisoria
        assert resultado.o_que_fazer.consequencia == situacao.NOVAS_CHAMADAS

    def test_classificado_so_em_preliminar_aguarda_definitivo(self):
        resultado = calcular(cartoes=[cartao(natureza="PRELIMINAR")])
        assert resultado.rotulo == "Aguardando resultado definitivo"
        assert situacao.PRELIMINAR_PODE_MUDAR in textos(resultado)
        assert resultado.o_que_fazer.consequencia == ""

    def test_sem_posicao_em_todas_e_nao_classificado(self):
        resultado = calcular(
            cartoes=[cartao(classificada=False, motivo="não atingiu a nota mínima")]
        )
        assert resultado.rotulo == "Não classificado"
        assert "não atingiu a nota mínima" in textos(resultado)

    def test_nada_divulgado_e_inscricao_enviada(self):
        resultado = calcular()
        assert resultado.rotulo == "Inscrição enviada"
        assert "23/09/2026" in textos(resultado)
        assert resultado.o_que_fazer.principal == situacao.RESULTADO_CONFORME_O_EDITAL


class TestDegrausVizinhos:
    """Os dois se aplicam, e o de cima vence."""

    def test_desfecho_vence_convocacao(self):
        resultado = calcular(
            convocacao=convocacao(),
            desfecho=desfecho(convocacao_nomes.NAO_ATENDIMENTO),
            estado=convocacao_nomes.DESFECHADO,
        )
        assert resultado.rotulo == "Convocação não atendida"

    def test_convocacao_vence_eliminacao(self):
        """A convocação para regularizar existe justamente depois de um indeferimento."""
        resultado = calcular(
            convocacao=convocacao(especie="Para regularizar o indeferimento"),
            estado=EM_CURSO,
            resultados_das_etapas=[eliminada()],
        )
        assert resultado.codigo == situacao.CONVOCADO

    def test_eliminacao_vence_classificacao(self):
        resultado = calcular(resultados_das_etapas=[eliminada()], cartoes=[cartao()])
        assert resultado.codigo == situacao.ELIMINADO

    def test_definitiva_vence_preliminar(self):
        resultado = calcular(
            cartoes=[cartao(), cartao(lista_id=PPI, lista="PPI", natureza="PRELIMINAR")]
        )
        assert resultado.codigo == situacao.AGUARDANDO_CHAMADA

    def test_preliminar_classificada_vence_sem_posicao(self):
        resultado = calcular(
            cartoes=[
                cartao(natureza="PRELIMINAR"),
                cartao(lista_id=PPI, lista="PPI", classificada=False),
            ]
        )
        assert resultado.codigo == situacao.AGUARDANDO_DEFINITIVO

    def test_sem_posicao_vence_inscricao_enviada(self):
        resultado = calcular(cartoes=[cartao(classificada=False)])
        assert resultado.codigo == situacao.NAO_CLASSIFICADO


class TestDuasListas:
    def test_cada_lista_com_a_sua_posicao_oficial(self):
        """O caso do Edital 72/2026: 8º na ampla, 2º na PPI, e nenhuma "melhor classificação"."""
        resultado = calcular(
            cartoes=[
                cartao(posicao=8),
                cartao(lista_id=PPI, lista="Pessoas pretas, pardas e indígenas", posicao=2),
            ]
        )
        texto = textos(resultado)
        assert "Ampla concorrência: 8º lugar" in texto
        assert "Pessoas pretas, pardas e indígenas: 2º lugar" in texto
        assert situacao.MAIS_DE_UMA_LISTA in texto

    def test_classificada_numa_lista_e_sem_posicao_noutra(self):
        resultado = calcular(
            cartoes=[
                cartao(posicao=3),
                cartao(lista_id=PPI, lista="PPI", classificada=False, motivo="sem nota"),
            ]
        )
        assert resultado.codigo == situacao.AGUARDANDO_CHAMADA
        assert "Ampla concorrência: 3º lugar" in textos(resultado)
        assert "PPI: sem posição" in textos(resultado)

    def test_uma_lista_so_nao_ganha_a_frase_das_listas(self):
        assert situacao.MAIS_DE_UMA_LISTA not in textos(calcular(cartoes=[cartao()]))


class TestConsequenciaDoConvocado:
    """Nenhuma perda automática: a frase só existe com o prazo correndo (FR-1177, FR-274)."""

    def test_prazo_em_curso_com_vencimento(self):
        acao = calcular(convocacao=convocacao(), estado=EM_CURSO).o_que_fazer
        assert acao.prazo == INSTANTE
        assert acao.consequencia == situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO
        assert acao.aviso_de_prazo == ""

    def test_sem_envio_ou_com_falha_o_prazo_nao_comecou(self):
        """O envio com falha não conta (`envio_de` ignora a falha), e chega como não iniciado."""
        acao = calcular(
            convocacao=convocacao(), estado=convocacao_nomes.CONVOCADO_PRAZO_NAO_INICIADO
        ).o_que_fazer
        assert acao.aviso_de_prazo == situacao.PRAZO_NAO_INICIADO
        assert acao.consequencia == ""

    def test_vencimento_decorrido_sem_desfecho_continua_convocado(self):
        resultado = calcular(
            convocacao=convocacao(), estado=convocacao_nomes.CONVOCADO_VENCIMENTO_DECORRIDO
        )
        assert resultado.codigo == situacao.CONVOCADO
        acao = resultado.o_que_fazer
        assert "terminou em 23/09/2026" in acao.conclusao
        # O núcleo único do vencido (FR-3748 da `118`): quem registra o resultado é a comissão.
        assert obrigacoes.NUCLEO_DO_PRAZO in acao.conclusao
        assert acao.consequencia == ""
        assert "perd" not in acao.conclusao
        assert (acao.prazo, acao.aviso_de_prazo) == (None, "")

    def test_sem_vencimento_nenhuma_consequencia(self):
        acao = calcular(convocacao=convocacao(vencimento=None), estado=EM_CURSO).o_que_fazer
        assert acao.consequencia == ""
        assert acao.prazo is None

    def test_nenhuma_frase_de_consequencia_diz_perder(self):
        assert all(
            "perder" not in frase and "perderá" not in frase for frase in situacao.CONSEQUENCIAS
        )


class TestAcaoDoConvocado:
    def test_requerimento_disponivel(self):
        acao = calcular(
            convocacao=convocacao(), estado=EM_CURSO, requerimento="preencher"
        ).o_que_fazer
        assert acao.principal == o_que_fazer.PREENCHER_E_ENVIAR
        assert "/requerimento" in acao.link

    def test_requerimento_enviado(self):
        acao = calcular(
            convocacao=convocacao(),
            estado=EM_CURSO,
            requerimento="conferir",
            politica_do_requerimento=TestSemDocumento.disp(status="ENVIADO"),
        ).o_que_fazer
        assert acao.principal == o_que_fazer.AGUARDAR_A_ANALISE
        assert acao.conclusao.startswith("Recebemos o seu Requerimento de Matrícula")
        assert acao.secundaria_rotulo == situacao.CONFERIR_O_ENVIADO

    def test_sem_requerimento_o_que_o_gps_sabe(self):
        acao = calcular(convocacao=convocacao(), estado=EM_CURSO).o_que_fazer
        assert acao.principal == o_que_fazer.VER_NO_EDITAL, "sem canal, o Edital (FR-11820)"
        assert acao.conclusao == f"{o_que_fazer.SEM_PEDIDO} {o_que_fazer.FACA_NO_PRAZO}"
        assert acao.link_rotulo == situacao.VER_COMO_ATENDER
        assert "atrícula" not in acao.principal + acao.conclusao
        assert "contrata" not in acao.principal + acao.conclusao

    def test_lista_da_convocacao_pela_modalidade_do_perfil(self):
        resultado = calcular(convocacao=convocacao(lista_id=PPI), estado=EM_CURSO)
        assert "pela lista Pessoas pretas, pardas e indígenas" in textos(resultado)

    def test_lista_retirada_do_perfil_usa_o_nome_do_cartao(self):
        retirada = uuid.uuid4()
        resultado = calcular(
            convocacao=convocacao(lista_id=retirada),
            estado=EM_CURSO,
            cartoes=[cartao(lista_id=retirada, lista="Pessoas com deficiência")],
        )
        assert "pela lista Pessoas com deficiência" in textos(resultado)


class TestCanalEReserva:
    def test_publicacao(self):
        frase = situacao.frase_do_canal({"callForm": "PUBLICATION"})
        assert "por publicação" in frase
        assert "mensagem" not in frase
        assert "e-mail" not in frase

    def test_sem_forma_declarada_nenhum_canal(self):
        assert situacao.frase_do_canal({"callForm": None}) == ""
        assert situacao.frase_do_canal(None) == ""

    @pytest.mark.parametrize(
        ("tipo", "limite", "esperado"),
        [
            ("LIMITED", 9, "de até 9 pessoas"),
            ("LIMITED", 1, "de até 1 pessoa para"),
            ("UNLIMITED", None, "sem limite de pessoas"),
            ("NONE", None, ""),
        ],
    )
    def test_reserva_do_edital(self, tipo, limite, esperado):
        frase = situacao.frase_da_reserva({"reserveType": tipo, "reserveLimit": limite})
        assert (esperado in frase) if esperado else frase == ""
        assert "você está" not in frase

    def test_perfil_retirado_nenhuma_frase(self):
        resultado = calcular(perfil=None, cartoes=[cartao()])
        assert resultado.o_que_fazer.canal == ""
        assert resultado.o_que_fazer.reserva == ""

    def test_aguardando_chamada_leva_canal_e_reserva(self):
        acao = calcular(cartoes=[cartao()]).o_que_fazer
        assert "mensagem individual" in acao.canal
        assert "de até 9 pessoas" in acao.reserva


class TestRecurso:
    def test_recurso_em_analise_nao_muda_a_situacao(self):
        peca = {
            "recurso": SimpleNamespace(id=uuid.uuid4()),
            "protocolo": "REC-2026-0001",
            "situacao": AGUARDANDO_JULGAMENTO,
            "situacao_rotulo": "Admitido, aguardando julgamento",
        }
        resultado = calcular(cartoes=[cartao()], recursos=[peca])
        assert resultado.codigo == situacao.AGUARDANDO_CHAMADA
        linha = resultado.porque[-1]
        assert "REC-2026-0001 está em análise" in linha.texto
        assert linha.link

    def test_recurso_julgado_nao_entra_no_porque(self):
        peca = {
            "recurso": SimpleNamespace(id=uuid.uuid4()),
            "protocolo": "REC-2026-0002",
            "situacao": DECIDIDO,
            "situacao_rotulo": "Julgado",
        }
        assert "REC-2026-0002" not in textos(calcular(cartoes=[cartao()], recursos=[peca]))

    def test_prazo_aberto_vira_acao_opcional(self):
        alvo = {
            "tipo": "publicacao",
            "id": 1,
            "rotulo": "Classificação final",
            "fecha_em": INSTANTE,
        }
        acao = calcular(cartoes=[cartao()], recorriveis=[alvo]).o_que_fazer
        assert acao.principal == situacao.NADA_POR_ENQUANTO
        assert acao.recurso == ({"rotulo": "Classificação final", "fecha_em": INSTANTE},)


class TestRotulosQueNaoSeConfundem:
    """Achados da revisão de código da 063."""

    def test_o_recurso_de_cada_lista_diz_a_lista(self):
        """Duas listas no mesmo marco davam duas linhas "Classificação final" idênticas."""
        ampla = cartao(posicao=8)
        ppi = cartao(lista_id=PPI, lista="Pessoas pretas, pardas e indígenas", posicao=2)
        recorriveis = [
            {
                "tipo": "publicacao",
                "id": c["publicacao"].id,
                "rotulo": "Classificação final",
                "fecha_em": INSTANTE,
            }
            for c in (ampla, ppi)
        ]
        recurso = calcular(cartoes=[ampla, ppi], recorriveis=recorriveis).o_que_fazer.recurso

        assert [alvo["rotulo"] for alvo in recurso] == [
            "Ampla concorrência — Classificação final",
            "Pessoas pretas, pardas e indígenas — Classificação final",
        ]

    def test_o_recurso_de_etapa_continua_nomeado_pela_etapa(self):
        alvo = {
            "tipo": "resultado",
            "id": uuid.uuid4(),
            "rotulo": "Prova escrita",
            "fecha_em": INSTANTE,
        }
        recurso = calcular(cartoes=[cartao()], recorriveis=[alvo]).o_que_fazer.recurso
        assert recurso[0]["rotulo"] == "Prova escrita"

    def test_sem_natureza_no_cabecalho_usa_a_da_publicacao(self):
        sem_natureza = {**cartao(), "natureza_rotulo": ""}
        texto = textos(calcular(cartoes=[sem_natureza]))
        assert "no resultado definitivo de Classificação final" in texto
        assert "no  de" not in texto


class TestOQueAFuncaoNaoSabe:
    def test_corte_e_apuracao_nao_sao_entradas(self):
        """FR-1169 e FR-1171: sem os dois na assinatura, nada aqui deduz vaga da posição."""
        parametros = set(inspect.signature(situacao.situacao_da_inscricao).parameters)
        assert not {p for p in parametros if "corte" in p or "apuracao" in p or "ocupa" in p}

    def test_nenhum_rotulo_afirma_aprovacao(self):
        rotulos = [*situacao.ROTULOS.values(), *situacao.DESFECHOS.values()]
        proibidos = ("Classificado", "Aprovado", "Dentro das vagas", "atriculado", "ontratado")
        assert not [r for r in rotulos for p in proibidos if p in r]

    def test_ordem_dos_cartoes_marco_e_depois_lista_do_perfil(self):
        ampla_m2 = cartao(codigo="M2", marco="Final")
        ppi_m1 = cartao(lista_id=PPI, lista="PPI", codigo="M1")
        ampla_m1 = cartao(codigo="M1")
        ordenados = situacao.ordenar_cartoes([ampla_m2, ppi_m1, ampla_m1], PERFIL)
        assert ordenados == [ampla_m1, ppi_m1, ampla_m2]


# --- 118: a ação com documento na chamada vem das obrigações (FR-3730 a FR-3732) ----------------


class TestAcaoComDocumento:
    """A tabela da FR-3730 da `118`, linha a linha, sobre a projeção de verdade."""

    @staticmethod
    def projetar(itens, momento=None, **kwargs):
        from tests.unit.portal import test_obrigacoes_da_convocacao as projecao

        return projecao.projetar(itens, momento or obrigacoes.ABERTA, **kwargs)

    @staticmethod
    def lido(*args, **kwargs):
        from tests.unit.portal.test_obrigacoes_da_convocacao import lido

        return lido(*args, **kwargs)

    @staticmethod
    def disp(*args, **kwargs):
        from tests.unit.portal.test_obrigacoes_da_convocacao import disp

        return disp(*args, **kwargs)

    def acao(self, projetada, *, desfecho_=None, estado=EM_CURSO, requerimento=""):
        return calcular(
            convocacao=convocacao(),
            desfecho=desfecho_,
            estado=estado,
            requerimento=requerimento,
            obrigacoes=projetada,
        ).o_que_fazer

    def test_linha_1_decidida_leva_ao_que_foi_enviado(self):
        from processo_seletivo.requerimentos.domain import nomes as req

        projetada = self.projetar(
            [self.lido(convocacao_nomes.ITEM_CONFORME)],
            obrigacoes.DECIDIDA,
            requerimento=self.disp(status=req.ENVIADO, disponivel=False),
        )
        acao = self.acao(
            projetada, desfecho_=desfecho(convocacao_nomes.ACEITE), requerimento="conferir"
        )
        # A vaga confirmada tem o seu próprio caminho (241, FR-14306), para a mesma página.
        assert acao.principal == "Você não precisa enviar mais nada por aqui."
        assert acao.link_rotulo == "Ver o que vem depois"
        assert acao.link.endswith("/convocacao")
        assert acao.secundaria == obrigacoes.REQUERIMENTO_ENVIADO
        assert "ainda não é a matrícula" in acao.aceite

    def test_linha_1_indeferida_leva_ao_que_foi_enviado(self):
        projetada = self.projetar([self.lido(convocacao_nomes.ITEM_CONFORME)], obrigacoes.DECIDIDA)
        acao = self.acao(projetada, desfecho_=desfecho(convocacao_nomes.INDEFERIMENTO))
        assert acao.principal == situacao.NADA_POR_ENQUANTO
        assert acao.link_rotulo == situacao.VER_O_QUE_ENVIOU

    def test_linha_2_processo_sem_prazo_vencido_nem_conferencia(self):
        projetada = self.projetar(
            [self.lido(convocacao_nomes.ITEM_A_APRESENTAR)],
            obrigacoes.ENCERRADA_PELO_PROCESSO,
            requerimento=self.disp(final="ENCERRADO"),
        )
        acao = self.acao(projetada)
        assert acao.conclusao.startswith("Este Processo Seletivo foi encerrado")
        assert "Até o encerramento do Processo, ficaram sem envio:" in acao.conclusao
        assert "Requerimento de Matrícula" in acao.conclusao.split("sem envio:")[1]
        assert acao.link_rotulo == situacao.VER_COMO_FICOU
        assert (acao.prazo, acao.consequencia, acao.aviso_de_prazo) == (None, "", "")
        assert "prazo terminou" not in acao.conclusao and "conferir" not in acao.conclusao

    def test_linha_3_prazo_usa_o_nucleo(self):
        projetada = self.projetar(
            [self.lido(convocacao_nomes.ITEM_A_APRESENTAR)],
            obrigacoes.ENCERRADA_PELO_PRAZO,
            requerimento=self.disp(prazo=True),
        )
        acao = self.acao(projetada, estado=convocacao_nomes.CONVOCADO_VENCIMENTO_DECORRIDO)
        assert obrigacoes.NUCLEO_DO_PRAZO in acao.conclusao
        assert "Até o prazo, ficaram sem envio:" in acao.conclusao
        assert acao.link_rotulo == situacao.VER_COMO_FICOU
        assert acao.consequencia == ""

    @pytest.mark.parametrize(
        ("estados", "rotulo"),
        [
            ((convocacao_nomes.ITEM_PENDENTE,), situacao.VER_E_CORRIGIR),
            ((convocacao_nomes.ITEM_A_APRESENTAR,), situacao.VER_O_QUE_FALTA),
        ],
    )
    def test_linha_4_com_tarefa(self, estados, rotulo):
        projetada = self.projetar([self.lido(e) for e in estados], requerimento=self.disp())
        acao = self.acao(projetada, requerimento="preencher")
        assert acao.principal == projetada.titulo_do_que_falta
        assert acao.principal.endswith("e preencher o Requerimento de Matrícula")
        assert acao.link_rotulo == rotulo
        assert acao.link.endswith("/convocacao"), "mesmo com o Requerimento a preencher (D-008)"
        assert acao.prazo == INSTANTE
        assert acao.consequencia == situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO

    def test_linha_5_sem_tarefa_a_frase_de_conclusao(self):
        from processo_seletivo.requerimentos.domain import nomes as req

        projetada = self.projetar(
            [self.lido(convocacao_nomes.ITEM_RECEBIDO)],
            requerimento=self.disp(status=req.ENVIADO),
        )
        acao = self.acao(projetada, requerimento="conferir")
        assert acao.principal == o_que_fazer.AGUARDAR_A_ANALISE
        assert acao.conclusao == obrigacoes.FRASE_DE_CONCLUSAO
        assert acao.link_rotulo == situacao.VER_A_CONVOCACAO
        assert acao.secundaria == obrigacoes.REQUERIMENTO_ENVIADO, "C2 e H: nunca no lugar dela"

    def test_c2_o_enviado_nunca_e_a_acao_principal(self):
        from processo_seletivo.requerimentos.domain import nomes as req

        projetada = self.projetar(
            [self.lido(convocacao_nomes.ITEM_A_APRESENTAR)] * 4,
            requerimento=self.disp(status=req.ENVIADO),
        )
        acao = self.acao(projetada, requerimento="conferir")
        assert acao.principal == "Enviar 4 documentos"
        assert acao.secundaria_rotulo == situacao.CONFERIR_O_ENVIADO

    def test_prazo_nao_iniciado_diz_que_ja_pode_enviar_sem_data(self):
        projetada = self.projetar(
            [self.lido(convocacao_nomes.ITEM_A_APRESENTAR)],
            estado=convocacao_nomes.CONVOCADO_PRAZO_NAO_INICIADO,
        )
        acao = self.acao(projetada, estado=convocacao_nomes.CONVOCADO_PRAZO_NAO_INICIADO)
        assert acao.aviso_de_prazo == f"{obrigacoes.PRAZO_NAO_INICIADO} {obrigacoes.JA_PODE_ENVIAR}"
        assert acao.prazo is None

    def test_nenhum_rotulo_de_link_que_navega_comeca_por_enviar(self):
        rotulos = [
            situacao.VER_O_QUE_ENVIOU,
            situacao.VER_COMO_FICOU,
            situacao.VER_E_CORRIGIR,
            situacao.VER_O_QUE_FALTA,
            situacao.VER_A_CONVOCACAO,
        ]
        assert not [r for r in rotulos if r.lower().startswith("enviar")], "D-004"


class TestSemDocumento:
    """A ação da chamada sem documento, pela situação da página (214, FR-11812), e a linha do
    Requerimento não enviado, só quando ele já não cabe (D-019 da `118`)."""

    @staticmethod
    def disp(*args, **kwargs):
        from tests.unit.portal.test_obrigacoes_da_convocacao import disp

        return disp(*args, **kwargs)

    def test_b_e_b2_sem_linha_informativa(self):
        from processo_seletivo.requerimentos.domain import nomes as req

        b = calcular(
            convocacao=convocacao(),
            estado=EM_CURSO,
            requerimento="preencher",
            politica_do_requerimento=self.disp(),
        ).o_que_fazer
        b2 = calcular(
            convocacao=convocacao(),
            estado=EM_CURSO,
            requerimento="conferir",
            politica_do_requerimento=self.disp(status=req.ENVIADO),
        ).o_que_fazer
        assert (b.principal, b.informativo) == (o_que_fazer.PREENCHER_E_ENVIAR, "")
        assert (b2.principal, b2.informativo, b2.secundaria) == (
            o_que_fazer.AGUARDAR_A_ANALISE,
            "",
            obrigacoes.REQUERIMENTO_ENVIADO,
        )

    @pytest.mark.parametrize("status", ["", "RASCUNHO"], ids=["sem-rascunho", "com-rascunho"])
    def test_g0_nao_enviado_ate_o_prazo(self, status):
        acao = calcular(
            convocacao=convocacao(),
            estado=convocacao_nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
            requerimento="",
            politica_do_requerimento=self.disp(status=status, prazo=True),
        ).o_que_fazer
        assert obrigacoes.NUCLEO_DO_PRAZO in acao.conclusao
        assert obrigacoes.REQUERIMENTO_NAO_ENVIADO_ATE_O_PRAZO in acao.conclusao
        assert acao.link_rotulo == situacao.VER_COMO_FICOU
        assert "/requerimento" not in acao.link

    @pytest.mark.parametrize("status", ["", "RASCUNHO"], ids=["sem-rascunho", "com-rascunho"])
    def test_n0_nao_enviado_depois_do_resultado(self, status):
        acao = calcular(
            convocacao=convocacao(),
            desfecho=desfecho(convocacao_nomes.INDEFERIMENTO),
            requerimento="",
            politica_do_requerimento=self.disp(status=status, disponivel=False),
        ).o_que_fazer
        assert acao.principal == situacao.NADA_POR_ENQUANTO
        assert acao.link == ""
        assert acao.informativo == obrigacoes.REQUERIMENTO_NAO_ENVIADO
        assert acao.aceite == ""

    def test_m0_processo_encerrado_sem_o_chamado(self):
        acao = calcular(
            convocacao=convocacao(),
            estado=EM_CURSO,
            requerimento="",
            politica_do_requerimento=self.disp(final="CANCELADO"),
        ).o_que_fazer
        assert "foi cancelado" in acao.conclusao, "sem o chamado Preencher (D-020)"
        assert obrigacoes.REQUERIMENTO_NAO_ENVIADO_ENCERRADO in acao.conclusao
        assert (acao.prazo, acao.consequencia) == (None, ""), "ninguém registra mais nada (D-015)"

    def test_m0_vencido_nao_usa_o_nucleo(self):
        acao = calcular(
            convocacao=convocacao(),
            estado=convocacao_nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
            requerimento="",
            politica_do_requerimento=self.disp(final="ENCERRADO", prazo=True),
        ).o_que_fazer
        assert acao.aviso_de_prazo == ""
        assert obrigacoes.NUCLEO_DO_PRAZO not in acao.conclusao, "ninguém registra (D-015)"
        assert obrigacoes.REQUERIMENTO_NAO_ENVIADO_ENCERRADO in acao.conclusao

    @pytest.mark.parametrize(
        ("especie", "tem"),
        [
            (convocacao_nomes.ACEITE, True),
            (convocacao_nomes.REGULARIZACAO, True),
            (convocacao_nomes.INDEFERIMENTO, False),
            (convocacao_nomes.NAO_ATENDIMENTO, False),
        ],
    )
    def test_o_proximo_passo_so_nos_desfechos_que_incluem(self, especie, tem):
        """Sem a seção de recursos no Edital, o indeferimento não fala de recurso (FR-6414)."""
        acao = calcular(convocacao=convocacao(), desfecho=desfecho(especie)).o_que_fazer
        assert bool(acao.aceite) is tem


class TestAConsequenciaSoComProvidencia:
    """154, FR-6208, FR-6209 e FR-6201: a advertência só com providência pendente; o prazo, sempre.

    O achado 20 do estudo da jornada final: quem já tinha enviado tudo lia que a comissão poderia
    registrar o não atendimento. As duas montagens da ação — com documento, pela projeção, e sem
    documento, pela política do Requerimento — perguntam agora se há o que a pessoa deixou de fazer.
    """

    @staticmethod
    def _projetar(itens, **kwargs):
        from tests.unit.portal import test_obrigacoes_da_convocacao as projecao

        return projecao.projetar(itens, obrigacoes.ABERTA, **kwargs)

    @staticmethod
    def _lido(*args, **kwargs):
        from tests.unit.portal.test_obrigacoes_da_convocacao import lido

        return lido(*args, **kwargs)

    @staticmethod
    def _disp(*args, **kwargs):
        from tests.unit.portal.test_obrigacoes_da_convocacao import disp

        return disp(*args, **kwargs)

    def _acao(self, projetada, requerimento=""):
        return calcular(
            convocacao=convocacao(),
            estado=EM_CURSO,
            requerimento=requerimento,
            obrigacoes=projetada,
        ).o_que_fazer

    def test_so_com_condicional_a_advertencia_sai_e_o_prazo_fica(self):
        """214, FR-11819: a mesma condição da página."""
        condicional = self._lido(convocacao_nomes.ITEM_A_APRESENTAR)
        condicional.requisito["requiredWhen"] = "se não apresentou na inscrição"
        acao = self._acao(self._projetar([condicional]))
        assert (acao.prazo, acao.consequencia) == (INSTANTE, "")

    def test_com_documento_sem_tarefa_o_prazo_fica_e_a_advertencia_sai(self):
        from processo_seletivo.requerimentos.domain import nomes as req

        projetada = self._projetar(
            [self._lido(convocacao_nomes.ITEM_RECEBIDO)] * 2,
            requerimento=self._disp(status=req.ENVIADO),
        )
        acao = self._acao(projetada, requerimento="conferir")

        assert acao.principal == o_que_fazer.AGUARDAR_A_ANALISE
        assert acao.conclusao == obrigacoes.FRASE_DE_CONCLUSAO
        assert acao.prazo == INSTANTE, "FR-6208: o prazo continua sem providência"
        assert acao.consequencia == ""

    @pytest.mark.parametrize(
        "estado",
        [convocacao_nomes.ITEM_A_APRESENTAR, convocacao_nomes.ITEM_PENDENTE],
        ids=["a_enviar", "a_corrigir"],
    )
    def test_com_documento_com_tarefa_a_advertencia_continua(self, estado):
        projetada = self._projetar([self._lido(estado), self._lido(convocacao_nomes.ITEM_RECEBIDO)])
        acao = self._acao(projetada)

        assert acao.prazo == INSTANTE
        assert acao.consequencia == situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO

    def test_com_documento_so_o_requerimento_a_preencher_e_providencia(self):
        """Caso-limite *Requerimento como única tarefa restante*."""
        projetada = self._projetar(
            [self._lido(convocacao_nomes.ITEM_RECEBIDO)], requerimento=self._disp()
        )
        acao = self._acao(projetada, requerimento="preencher")

        assert acao.consequencia == situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO

    def test_com_documento_so_opcional_nao_e_providencia(self):
        """Caso-limite *só facultativo*: o opcional não é providência pendente."""
        projetada = self._projetar(
            [self._lido(convocacao_nomes.ITEM_A_APRESENTAR, obrigatorio=False)]
        )
        acao = self._acao(projetada)

        assert acao.prazo == INSTANTE
        assert acao.consequencia == ""

    @pytest.mark.parametrize(
        ("requerimento", "status", "momento", "advertencia"),
        [
            ("preencher", "", None, True),
            ("conferir", "ENVIADO", None, False),
            # O Requerimento da inscrição, enviado: a chamada não pede nada pelo portal (D-006).
            ("conferir", "ENVIADO", "AT_ENROLLMENT", True),
            ("", None, "nada", True),
        ],
        ids=[
            "so_requerimento_nao_enviado",
            "so_requerimento_enviado",
            "requerimento_da_inscricao_enviado",
            "nada_pedido",
        ],
    )
    def test_sem_documento_so_o_requerimento_da_chamada_enviado_tira_a_advertencia(
        self, requerimento, status, momento, advertencia
    ):
        if momento == "nada":
            politica = self._disp(None)
        elif momento is None:
            politica = self._disp(status=status)
        else:
            politica = self._disp(momento, status=status)
        acao = calcular(
            convocacao=convocacao(),
            estado=EM_CURSO,
            requerimento=requerimento,
            politica_do_requerimento=politica,
        ).o_que_fazer

        assert acao.prazo == INSTANTE, "FR-6208: o prazo continua com e sem providência"
        esperada = situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO if advertencia else ""
        assert acao.consequencia == esperada
