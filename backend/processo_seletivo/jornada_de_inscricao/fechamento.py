"""O fechamento: a jornada parada perde tudo o que leva a alguém (266, FR-17012 a FR-17016).

**O prazo conta do último movimento, e não do clique nem do fim das inscrições.** É isso que serve
ao Edital que fica aberto por meses, ao prorrogado e ao retomado sem uma regra para cada um: quem
continua andando continua ligado, e quem parou há trinta dias, não.

**A inscrição em rascunho espera o Edital parar de receber.** A ligação ali não diz nada que a
própria inscrição já não diga, e fechada cedo a jornada constaria como não enviada para sempre.

**Apagar e somar são um ato só**, sob uma trava: duas limpezas ao mesmo tempo não contam em dobro, e
a que cai no meio não muda nada.
"""

import uuid
from datetime import timedelta

from django.db import connection, transaction
from django.utils import timezone

from processo_seletivo.inscricoes.application.suspensao import suspensoes_abertas
from processo_seletivo.inscricoes.domain.periodo import ENCERRADO, periodo_de_inscricoes
from processo_seletivo.jornada_de_inscricao.leitura import VOLTA, das_inscricoes, juntar
from processo_seletivo.jornada_de_inscricao.models import JornadaDeInscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import cronogramas_vigentes

#: Um lugar só: a limpeza, a spec e o parecer de privacidade saem daqui.
PRAZO = timedelta(days=30)
_TRAVA = 0x266_0001


def _pararam_de_receber(edital_ids, agora):
    """Os Editais em que nenhum rascunho ainda pode virar envio."""
    publicados = set(
        Edital.objects.filter(pk__in=edital_ids, status=Edital.Status.PUBLICADO).values_list(
            "pk", flat=True
        )
    )
    cronogramas = cronogramas_vigentes(edital_ids=publicados, at=agora)
    suspensoes = suspensoes_abertas(publicados)
    ainda = {
        pk
        for pk in publicados
        if periodo_de_inscricoes(
            {"schedule": cronogramas.get(pk) or []}, agora, suspensao=suspensoes.get(pk)
        ).estado
        != ENCERRADO
    }
    return set(edital_ids) - ainda


def fechar_as_paradas(agora=None) -> int:
    """Fecha o que passou do prazo. Devolve quantas linhas deixaram de levar a alguém."""
    agora = agora or timezone.now()
    corte = agora - PRAZO
    with transaction.atomic():
        if connection.vendor == "postgresql":
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_TRAVA])
        editais = list(
            JornadaDeInscricao.objects.filter(fechada=False, clicou_em__lt=corte)
            .values_list("edital_id", flat=True)
            .distinct()
        )
        if not editais:
            return 0
        encerrados = _pararam_de_receber(editais, agora)
        juntadas = juntar(editais, das_inscricoes(editais))
        fechadas, apagar = [], []
        for edital_id, jornadas in juntadas.items():
            for jornada in jornadas:
                if jornada.ultimo_movimento >= corte:
                    continue
                if jornada.em_rascunho and edital_id not in encerrados:
                    continue
                apagar.extend(jornada.linhas)
                if jornada.etapa == VOLTA:
                    continue
                fechadas.append(
                    JornadaDeInscricao(
                        # Outra identidade: a antiga pode estar guardada na sessão da pessoa.
                        id=uuid.uuid4(),
                        edital_id=edital_id,
                        perfil_id=jornada.perfil_id,
                        ja_identificada=jornada.ja_identificada,
                        comeco=jornada.comeco,
                        fechada=True,
                        etapa=jornada.etapa,
                        minutos_ate_abrir=jornada.minutos_ate_abrir,
                        minutos_ate_enviar=jornada.minutos_ate_enviar,
                    )
                )
        # Pela identidade nova, que é sorteada: a ordem de gravação repetiria a dos cliques.
        fechadas.sort(key=lambda jornada: jornada.pk)
        JornadaDeInscricao.objects.filter(pk__in=apagar).delete()
        JornadaDeInscricao.objects.bulk_create(fechadas, batch_size=1000)
        return len(apagar)


__all__ = ["PRAZO", "fechar_as_paradas"]
