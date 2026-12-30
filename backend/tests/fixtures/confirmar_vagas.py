"""Convocados de verdade, com documentos e o formulário do Requerimento (251).

Tudo pelos comandos: convocar, enviar, abrir e conferir. O cenário é o do relato de 30/12/2026, em
que o Edital pede o Requerimento como arquivo **e** pelo formulário do GPS.
"""

from datetime import timedelta
from uuid import uuid4

from django.utils import timezone

from processo_seletivo.convocacao.application import confirmar_vagas as nucleo
from processo_seletivo.convocacao.application import fluxo, resposta, selectors
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.interface import quadro_da_convocacao as quadro
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.convocacao import apurar, habilitar_na_etapa_governada
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID, identificador
from tests.fixtures.ocupacao import montar_cenario_da_ocupacao

ARQUIVO = identificador(2511, 0)
IDENTIFICACAO = identificador(2512, 0)
FACULTATIVO = identificador(2513, 0)
QUITACAO = identificador(2514, 0)
RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO}
CONDICAO = "Se homem entre 18 e 45 anos."


def documentos(*, com_condicional=False):
    pedidos = [
        d._documento(d.IDENTIDADE, "identidade", "Documento da inscrição", 1),
        d._documento(ARQUIVO, "requerimento", "Requerimento de Matrícula", 2, momento="AT_CALL"),
        d._documento(
            IDENTIFICACAO,
            "identificacao",
            "Documento de Identificação (frente e verso)",
            3,
            momento="AT_CALL",
        ),
    ]
    if com_condicional:
        pedidos += [
            d._documento(
                FACULTATIVO, "cursos", "Certificados", 4, momento="AT_CALL", obrigatorio=False
            ),
            d._documento(
                QUITACAO,
                "quitacao",
                "Quitação militar",
                5,
                momento="AT_CALL",
                requiredWhen=CONDICAO,
            ),
        ]
    return pedidos


class Turma:
    """`quantas` convocadas, titulares, com o prazo em curso."""

    def __init__(self, fx, quantas, *, com_condicional=False, prefixo="lote-251", dias=5):
        self.gestor = fx.gestor
        self.edital, _, inscricoes = montar_cenario_da_ocupacao(
            fx.gestor,
            fx.api_client,
            fx.manager_headers,
            fx.process_payload,
            prefixo=prefixo,
            geral=quantas,
            cut=regra(targetCount=quantas),
            pontuacoes=tuple(f"{99 - n:.4f}" for n in range(quantas)),
            forma="INDIVIDUAL_MESSAGE",
            documentos=documentos(com_condicional=com_condicional),
            publicar=jornada.publicar_com_requerimento,
        )
        self.pessoas = inscricoes[:quantas]
        habilitar_na_etapa_governada(self.edital, self.pessoas)
        apurar(self.edital, fx.gestor, chave=f"{prefixo}-apurar")
        previa = fluxo.previa_dos_titulares(edital=self.edital, **RECORTE)
        fluxo.convocar_titulares(
            actor=fx.gestor,
            processo_id=self.edital.processo_id,
            edital_id=self.edital.id,
            alcance_confirmado=previa["assinatura"],
            idempotency_key=f"{prefixo}-titulares",
            vencimento=timezone.now() + timedelta(days=dias),
            **RECORTE,
        )
        por_inscricao = {c.inscricao_id: c for c in Convocacao.objects.filter(edital=self.edital)}
        self.chamadas = [por_inscricao[p.id] for p in self.pessoas]

    def enviar(self, n, *itens, formulario=True):
        if formulario:
            jornada.enviar_requerimento(self.pessoas[n])
        for item in itens:
            d.apresentar(self.pessoas[n], self.chamadas[n], item, corpo=f"{n}-{item}".encode())

    def conferir(self, n, item, resultado="CONFORME", **extra):
        return d.conferir(
            self.gestor, self.chamadas[n], item, resultado, chave=uuid4().hex, **extra
        )

    def aprontar(self, *quais):
        for n in quais or range(len(self.pessoas)):
            self.enviar(n, ARQUIVO, IDENTIFICACAO)
            self.conferir(n, ARQUIVO)
            self.conferir(n, IDENTIFICACAO)
        return self

    def linhas(self):
        leitura = selectors.leitura_do_recorte(edital=self.edital, **RECORTE)
        return quadro.classificar(resposta.anotar(leitura["linhas"]))

    def atendimento(self, n):
        return next(
            x["atendimento"] for x in self.linhas() if x["convocacao"].id == self.chamadas[n].id
        )

    def escolhas(self, *quais):
        """O que a página mostraria agora, só das `quais`; sem elas, de todas as prontas."""
        ids = {self.chamadas[n].id for n in quais} if quais else None
        return [
            (x["convocacao"].id, x["resumo_do_aceite"])
            for x in nucleo.previa(edital=self.edital, **RECORTE)["linhas"]
            if ids is None or x["convocacao"].id in ids
        ]

    def confirmar(self, escolhidas=None, *, chave=None, **extra):
        return nucleo.confirmar(
            actor=extra.pop("actor", self.gestor),
            processo_id=self.edital.processo_id,
            edital_id=self.edital.id,
            escolhidas=self.escolhas() if escolhidas is None else escolhidas,
            incluir_no_prazo=extra.pop("incluir_no_prazo", True),
            idempotency_key=chave or uuid4().hex,
            **RECORTE,
            **extra,
        )

    def aceitar(self, n, fundamento="Documentação conferida.", **extra):
        """O aceite individual, pelo comando de sempre."""
        from processo_seletivo.convocacao.application.desfechar import desfechar

        return desfechar(
            actor=self.gestor,
            processo_id=self.edital.processo_id,
            convocacao_id=self.chamadas[n].id,
            especie="ACEITE",
            fundamento=fundamento,
            idempotency_key=uuid4().hex,
            correlation_id="teste-251",
            **extra,
        )
