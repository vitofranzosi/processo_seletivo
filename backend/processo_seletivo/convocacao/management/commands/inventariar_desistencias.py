"""As desistências que valem só na lista em que foram registradas (208, FR-11207, D-005).

A regra do curso inteiro vale daqui em diante, e o acervo não é relido. Quem implanta precisa saber
quantas pessoas ainda podem ser chamadas por outra lista de um curso de que já desistiram: a
conferência da convocação avisa caso a caso, e este comando mostra o conjunto.

**Só lê.** Não grava, não corrige e não sugere correção: estender um ato antigo é decisão da
comissão. **E não imprime nome nem CPF** — a saída de um comando vai para o registro do servidor, e
o protocolo da inscrição basta para encontrar a pessoa na tela.
"""

from django.core.management.base import BaseCommand
from django.utils import timezone

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.editais.domain.recortes import recortes_do_perfil
from processo_seletivo.ocupacao.domain.nomes import ALCANCE_RECORTE
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.publicacoes.application.selectors import effective_version


class Command(BaseCommand):
    help = "Lista as desistências que valem só na própria lista, nos Processos em andamento."

    def handle(self, *args, **options):
        desfechos = (
            DesfechoDaConvocacao.objects.filter(
                especie=nomes.DESISTENCIA_EXPRESSA,
                efeito__alcance=ALCANCE_RECORTE,
                sucessores__isnull=True,
            )
            # Processo encerrado não convoca mais ninguém: o caso não é trabalho.
            .exclude(convocacao__edital__processo__status__in=PROCESSO_FINAL)
            .select_related("convocacao__inscricao", "convocacao__edital")
            .order_by("convocacao__edital__year", "convocacao__edital__number", "registrado_em")
        )
        conteudos, quantas = {}, 0
        for desfecho in desfechos:
            convocacao = desfecho.convocacao
            edital = convocacao.edital
            if edital.id not in conteudos:
                conteudos[edital.id] = effective_version(edital_id=edital.id).content
            listas = {
                str(lista or ""): rotulo
                for lista, rotulo in recortes_do_perfil(
                    conteudos[edital.id], perfil_id=convocacao.perfil_id
                )
            }
            if len(listas) < 2:
                # Curso de uma lista só: não há outra por onde chamar a pessoa.
                continue
            quantas += 1
            self.stdout.write(
                f"Edital {edital.number}/{edital.year} · inscrição "
                f"{convocacao.inscricao.protocolo} · "
                f"{listas.get(str(convocacao.lista_id or ''), 'lista fora do Edital vigente')} · "
                f"{timezone.localtime(desfecho.registrado_em):%d/%m/%Y}"
            )
        self.stdout.write(f"Desistências que valem só na própria lista: {quantas}.")
