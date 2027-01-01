"""As vagas reservadas cedidas cedo demais, e as classificações vazias com gente à espera (265).

São os dois registros que a `265` passou a recusar, e que nenhum ato desfaz sozinho. **Só lê, e a
transação o garante** (`SET TRANSACTION READ ONLY`): o que fazer com cada caso é decisão da
instituição. **Não imprime nome, CPF nem protocolo** — a saída vai para o registro do servidor.

**A leitura é do dia do ato.** O resultado que chegou depois não muda o que se sabia quando a vaga
passou; por isso a data de cada resultado é comparada com a do ato. O que sai daqui é **a
conferir**: parte das pessoas pode já ocupar vaga pela ampla, ou ter ficado fora por um corte
anterior.
"""

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from processo_seletivo.classificacao.models import AtoDeOrdenacao, ItemDoCorte
from processo_seletivo.editais.domain.recortes import rotulo_do_recorte
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import MovimentoDeVaga
from processo_seletivo.recursos.models import (
    DecisaoRecurso,
    JuizoDeAdmissibilidade,
    Recurso,
)
from processo_seletivo.resultados.models import ResultadoEtapa


def cessoes_antes_da_hora():
    """`[(movimento, por quê)]` das cessões por saldo feitas com gente da lista por decidir."""
    achados = []
    for movimento in (
        MovimentoDeVaga.objects.filter(
            apuracao__universo__vacancyReversion=nomes.REVERSAO_POR_SALDO
        )
        .exclude(origem_lista_id=None)
        .select_related("apuracao__edital", "apuracao__versao", "apuracao__ato", "apuracao__corte")
        .order_by("apuracao__edital__year", "apuracao__edital__number", "registrado_em", "id")
    ):
        por_que = _da_apuracao(movimento.apuracao)
        if por_que:
            achados.append((movimento, por_que))
    return achados


def _da_apuracao(apuracao):
    motivos = [_de_quem_avancava(apuracao), _dos_recursos(apuracao, apuracao.emitida_em)]
    return "; ".join(motivo for motivo in motivos if motivo)


def _dos_recursos(ato, quando):
    """Quem da lista tinha recurso sem decisão no dia. A decisão que veio depois não o desfaz."""
    pecas = Recurso.objects.filter(
        inscricao__edital=ato.edital,
        inscricao__profile_id=ato.perfil_id,
        interposto_em__lte=quando,
    )
    if ato.lista_id is not None:
        pecas = pecas.filter(inscricao__modality_id=ato.lista_id)
    quantas = (
        pecas.exclude(
            pk__in=DecisaoRecurso.objects.filter(decidido_em__lte=quando).values("recurso_id")
        )
        .exclude(
            pk__in=JuizoDeAdmissibilidade.objects.filter(
                admitido=False, decidido_em__lte=quando
            ).values("recurso_id")
        )
        .values("inscricao_id")
        .distinct()
        .count()
    )
    return f"{quantas} com recurso sem resposta" if quantas else ""


def _de_quem_avancava(apuracao):
    if apuracao.corte_id is None:
        classificadas = apuracao.ato.posicoes.filter(posicao__isnull=False).count()
        return (
            f"{classificadas} na classificação, sem definição de até quem podia ser convocado"
            if classificadas
            else ""
        )
    corte = apuracao.corte
    if corte.etapa_governada_id is None:
        return ""
    raiz = corte.raiz_id or corte.id
    da_geracao = type(corte).objects.filter(Q(pk=raiz) | Q(raiz=raiz))
    chamadas = set(
        ItemDoCorte.objects.filter(
            corte__emitido_em__lte=apuracao.emitida_em,
            consequencia=ItemDoCorte.Consequencia.PROGREDIU,
        )
        .filter(corte__in=da_geracao)
        .values_list("inscricao_id", flat=True)
    )
    decididas = set(
        ResultadoEtapa.objects.filter(
            inscricao_id__in=chamadas,
            etapa_id=corte.etapa_governada_id,
            consolidado_em__lte=apuracao.emitida_em,
        ).values_list("inscricao_id", flat=True)
    )
    esperavam = len(chamadas - decididas)
    return f"{esperavam} chamadas à Etapa seguinte, ainda sem resultado nela" if esperavam else ""


def classificacoes_vazias_antes_da_hora():
    """`[(ato, por quê)]` das classificações vigentes e vazias, com inscrição não eliminada na data
    ou com recurso sem resposta."""
    achados = []
    for ato in (
        AtoDeOrdenacao.objects.filter(sucessores__isnull=True, posicoes__isnull=True)
        .select_related("edital", "versao")
        .order_by("edital__year", "edital__number", "emitido_em", "id")
    ):
        inscritas = Inscricao.objects.filter(
            edital=ato.edital, profile_id=ato.perfil_id, status=Inscricao.Status.SUBMETIDA
        )
        saida = [ResultadoEtapa.Consequencia.ELIMINADA]
        if ato.lista_id is not None:
            inscritas = inscritas.filter(modality_id=ato.lista_id)
            saida.append(ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA)
        # **A eliminação que valia no dia**: a que um recurso já tinha desfeito não conta.
        ate_o_ato = ResultadoEtapa.objects.filter(
            edital=ato.edital, consolidado_em__lte=ato.emitido_em
        )
        sairam = (
            ate_o_ato.filter(consequencia__in=saida)
            .exclude(
                pk__in=ate_o_ato.filter(resultado_anterior__isnull=False).values(
                    "resultado_anterior_id"
                )
            )
            .values("inscricao_id")
        )
        quantas = inscritas.exclude(pk__in=sairam).count()
        por_que = [
            f"{quantas} inscrição(ões) sem eliminação na data" if quantas else "",
            _dos_recursos(ato, ato.emitido_em),
        ]
        if any(por_que):
            achados.append((ato, "; ".join(motivo for motivo in por_que if motivo)))
    return achados


class Command(BaseCommand):
    help = (
        "Lista, sem gravar nada, as vagas reservadas que passaram à ampla concorrência com gente "
        "por decidir, e as classificações vazias de lista que tinha inscrição à espera."
    )

    def handle(self, *args, **options):
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute("SET TRANSACTION READ ONLY")
            cessoes = cessoes_antes_da_hora()
            vazias = classificacoes_vazias_antes_da_hora()
            self.stdout.write("Vagas reservadas que passaram à ampla concorrência, a conferir")
            for movimento, por_que in cessoes:
                self._linha(
                    movimento.apuracao,
                    movimento.apuracao.emitida_em,
                    f"{movimento.quantidade} vaga(s)",
                    por_que,
                )
            self.stdout.write(f"Total: {len(cessoes)}.")
            self.stdout.write("Classificações vazias de lista com inscrição à espera, a conferir")
            for ato, por_que in vazias:
                self._linha(ato, ato.emitido_em, por_que)
            self.stdout.write(f"Total: {len(vazias)}.")
            self.stdout.write(
                "Não procura: classificação ou sorteio desatualizado no dia, quem ainda esperava "
                "avaliação antes de classificar, e reavaliação determinada. Total zero não prova "
                "que nada houve."
            )

    def _linha(self, ato, quando, *partes):
        conteudo = ato.versao.content
        perfil = next(
            (p for p in conteudo.get("profiles") or [] if str(p.get("id")) == str(ato.perfil_id)),
            {},
        )
        lista = rotulo_do_recorte(conteudo, perfil_id=ato.perfil_id, lista_id=ato.lista_id)
        self.stdout.write(
            " · ".join(
                [
                    f"Edital {ato.edital.number}/{ato.edital.year}",
                    perfil.get("name") or perfil.get("code") or "",
                    lista,
                    f"{timezone.localtime(quando):%d/%m/%Y %H:%M}",
                    *partes,
                ]
            )
        )
