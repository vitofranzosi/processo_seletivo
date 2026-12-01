"""Prepara os dois Editais sintéticos do aceite manual da feature 182.

É deliberadamente um comando local: ele publica atos fictícios e, por isso, recusa produção. A
massa percorre os mesmos comandos da interface; não escreve publicação, versão ou auditoria por
uma porta lateral.
"""

from copy import deepcopy
from datetime import datetime, time, timedelta
from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from processo_seletivo.coincidencias.application.regra import atualizar_regra
from processo_seletivo.editais.application.draft import replace_draft
from processo_seletivo.editais.application.teto import atualizar_teto_de_inscricoes
from processo_seletivo.processos.application.commands import (
    add_edital,
    create_process_with_first_edital,
)
from processo_seletivo.processos.management.commands.seed_demo import (
    Command as ComandoDaDemonstracao,
)
from processo_seletivo.processos.management.commands.seed_demo import (
    ator,
    etapas,
    metodo_comum_do_edital,
    perfil_de_sorteio,
    perfis,
)
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.shared.tempo import ZONA

CODIGO = "PS-CPF-182-2026"
ANO = 2026
NUMERO_A = "82"
NUMERO_B = "83"
CORRELACAO = "validacao-local-182"


def _instante(data, hora):
    return datetime.combine(data, hora, tzinfo=ZONA)


def _codigo_da_rodada(rodada):
    return CODIGO if rodada == 1 else f"{CODIGO}-R{rodada}"


def _numeros_da_rodada(rodada):
    deslocamento = (rodada - 1) * 2
    return str(int(NUMERO_A) + deslocamento), str(int(NUMERO_B) + deslocamento)


def _cronograma(numero, *, sorteio, dias_inscricoes=0):
    hoje = timezone.now().astimezone(ZONA).date()
    inicio = _instante(hoje - timedelta(days=6), time.min)
    fim_das_inscricoes = hoje + timedelta(days=dias_inscricoes)
    fim_inscricoes = _instante(fim_das_inscricoes, time(23, 59))
    fim_evidencia = _instante(fim_das_inscricoes + timedelta(days=1), time(23, 59))
    inicio_revisao = _instante(fim_das_inscricoes + timedelta(days=2), time.min)
    fim_revisao = _instante(fim_das_inscricoes + timedelta(days=3), time(23, 59))
    vantagem = _instante(fim_das_inscricoes + timedelta(days=4), time(9))
    resultado = _instante(fim_das_inscricoes + timedelta(days=10), time(9))
    prefixo = f"00000000-0000-0000-00{numero}-0000000000c"
    return [
        {
            "id": f"{prefixo}1",
            "type": "Inscrições",
            "description": "Período de inscrições da validação local da feature 182.",
            "startAt": inicio,
            "endAt": fim_inscricoes,
            "order": 1,
            "isRegistrationPeriod": True,
        },
        {
            "id": f"{prefixo}4",
            "type": "Evidência de identidade",
            "description": "Prazo para apresentar identificação em caso de CPF coincidente.",
            "startAt": inicio,
            "endAt": fim_evidencia,
            "order": 2,
            "isRegistrationPeriod": False,
        },
        {
            "id": f"{prefixo}5",
            "type": "Manifestação e revisão",
            "description": "Prazo para manifestação e revisão da decisão institucional.",
            "startAt": inicio_revisao,
            "endAt": fim_revisao,
            "order": 3,
            "isRegistrationPeriod": False,
        },
        {
            "id": f"{prefixo}2",
            "type": "Sorteio público" if sorteio else "Prova objetiva",
            "description": (
                "Primeiro sorteio da seleção."
                if sorteio
                else "Primeira etapa de avaliação por pontuação."
            ),
            "startAt": vantagem,
            "endAt": None,
            "order": 4,
            "isRegistrationPeriod": False,
        },
        {
            "id": f"{prefixo}3",
            "type": "Resultado final",
            "description": "Resultado final da validação local.",
            "startAt": resultado,
            "endAt": None,
            "order": 5,
            "isRegistrationPeriod": False,
        },
    ]


def _trocar_identidades(valor, mapa):
    if isinstance(valor, dict):
        return {chave: _trocar_identidades(item, mapa) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_trocar_identidades(item, mapa) for item in valor]
    return mapa.get(valor, valor)


def _perfis_do_edital_a(numero):
    original = perfil_de_sorteio(numero)[0]
    identidades = {
        original["id"],
        original["generalCompetitionModalityId"],
        original["vacancyTable"][0]["id"],
        original["classificationMilestones"][0]["id"],
    }
    preparados = []
    for indice in range(1, 4):
        mapa = {
            identidade: str(uuid5(NAMESPACE_URL, f"cpf-182-{numero}-a-p{indice}-{identidade}"))
            for identidade in identidades
        }
        perfil = _trocar_identidades(deepcopy(original), mapa)
        perfil["code"] = f"P{indice}"
        perfil["name"] = f"Perfil P{indice} — sorteio"
        perfil["description"] = "Perfil sintético da validação local de CPF coincidente."
        perfil["immediateVacancies"] = 2
        perfil["competitionModalities"] = [perfil["competitionModalities"][0]]
        perfil["vacancyTable"] = [perfil["vacancyTable"][0]]
        perfil["vacancyTable"][0]["immediateVacancies"] = 2
        perfil["classificationMilestones"][0]["cutRule"]["targetCount"] = 2
        preparados.append(perfil)
    return preparados


def _perfis_do_edital_b(numero):
    preparados = perfis(numero, janela_recursal="declarada")
    for indice, perfil in enumerate(preparados, start=1):
        perfil["code"] = f"P{indice}"
        perfil["name"] = f"Perfil P{indice} — avaliação por pontuação"
    return preparados


def _documento_de_identidade_do_edital_b(numero):
    return [
        {
            "id": str(uuid5(NAMESPACE_URL, f"cpf-182-{numero}-b-documento-identificacao")),
            "key": "identificacao",
            "name": "Documento oficial com foto e CPF",
            "instructions": "Envie frente e verso em um único arquivo PDF legível.",
            "required": True,
            "order": 1,
            "identityEvidenceKind": "PHOTO_ID_WITH_CPF",
        }
    ]


def _declarar_regra(elaborador, edital, numero, *, correlation_id):
    atualizar_regra(
        actor=elaborador,
        edital_id=edital.id,
        expected_revision=edital.revision,
        ativa=True,
        evento_de_evidencia_id=f"00000000-0000-0000-00{numero}-0000000000c4",
        evento_de_revisao_id=f"00000000-0000-0000-00{numero}-0000000000c5",
        email_institucional="comissao@example.test",
        instrucoes=(
            "Em caso de coincidência de CPF, acompanhe a Área do Candidato e use o canal "
            "institucional para manifestação ou revisão."
        ),
        prazo_de_guarda_dias=90,
        correlation_id=correlation_id,
    )
    edital.refresh_from_db()


class Command(BaseCommand):
    help = "Publica os Editais A e B usados na validação local da feature 182."

    def add_arguments(self, parser):
        parser.add_argument(
            "--rodada",
            type=int,
            default=1,
            help="Rodada local append-only; a primeira usa o código original.",
        )
        parser.add_argument(
            "--dias-inscricoes",
            type=int,
            default=0,
            help="Dias, contados de hoje, durante os quais as inscrições ficam abertas.",
        )

    def handle(self, *args, **options):
        if settings.AMBIENTE_DE_PRODUCAO:
            raise CommandError(
                "A massa da validação 182 publica Editais fictícios e não roda em produção."
            )

        rodada = options["rodada"]
        dias_inscricoes = options["dias_inscricoes"]
        if not 1 <= rodada <= 9:
            raise CommandError("A rodada deve ser um número inteiro entre 1 e 9.")
        if not 0 <= dias_inscricoes <= 30:
            raise CommandError("Os dias de inscrições devem estar entre 0 e 30.")
        codigo = _codigo_da_rodada(rodada)
        numero_a, numero_b = _numeros_da_rodada(rodada)
        correlation_id = f"{CORRELACAO}-r{rodada}"

        existente = ProcessoSeletivo.objects.filter(
            institution_scope="cefor", institutional_code=codigo
        ).first()
        if existente is not None:
            editais = list(existente.editais.order_by("number"))
            if len(editais) == 2 and all(
                edital.status == Edital.Status.PUBLICADO for edital in editais
            ):
                self._resumo(existente, editais)
                return
            raise CommandError(
                f"O Processo {codigo} já existe, mas a massa está incompleta; confira-o pela "
                "interface antes de tentar novamente."
            )

        demonstracao = ComandoDaDemonstracao()
        demonstracao.stdout = self.stdout
        demonstracao._unidade_e_autoridades()
        elaborador = ator("ana.elaboradora", "processo:criar", "edital:elaborar", "edital:submeter")
        homologador = ator("bruno.homologador", "edital:homologar")
        publicador = ator("carla.publicadora", "edital:publicar")

        with transaction.atomic():
            processo, _ = create_process_with_first_edital(
                actor=elaborador,
                data={
                    "institutionalCode": codigo,
                    "title": (
                        "Validação local — CPF coincidente"
                        if rodada == 1
                        else f"Validação local — CPF coincidente — rodada {rodada}"
                    ),
                    "firstEdital": {
                        "number": numero_a,
                        "year": ANO,
                        "title": "Edital A — sorteio e teto de duas inscrições",
                        "description": "Massa sintética para o aceite manual da feature 182.",
                    },
                },
                idempotency_key=f"validacao-182-r{rodada}-processo",
                correlation_id=correlation_id,
            )
            edital_a = Edital.objects.get(processo=processo, number=numero_a)
            replace_draft(
                actor=elaborador,
                edital_id=edital_a.id,
                expected_revision=edital_a.revision,
                profiles=_perfis_do_edital_a(numero_a),
                schedule=_cronograma(
                    numero_a,
                    sorteio=True,
                    dias_inscricoes=dias_inscricoes,
                ),
                stages=etapas(numero_a),
                document_requirements=[],
                draw_method=metodo_comum_do_edital(numero_a),
                area="Validação local de CPF coincidente por sorteio",
                correlation_id=correlation_id,
            )
            edital_a.refresh_from_db()
            atualizar_teto_de_inscricoes(
                actor=elaborador,
                edital_id=edital_a.id,
                expected_revision=edital_a.revision,
                teto=2,
                correlation_id=correlation_id,
            )
            edital_a.refresh_from_db()
            _declarar_regra(
                elaborador,
                edital_a,
                numero_a,
                correlation_id=correlation_id,
            )
            demonstracao._publicar(elaborador, homologador, publicador, edital_a)

            edital_b, _ = add_edital(
                actor=ator("gustavo.gestor", "edital:criar"),
                processo_id=processo.id,
                data={
                    "number": numero_b,
                    "year": ANO,
                    "title": "Edital B — avaliação por pontuação",
                    "description": "Massa sintética para o aceite manual da feature 182.",
                },
                idempotency_key=f"validacao-182-r{rodada}-edital-b",
                correlation_id=correlation_id,
            )
            replace_draft(
                actor=elaborador,
                edital_id=edital_b.id,
                expected_revision=edital_b.revision,
                profiles=_perfis_do_edital_b(numero_b),
                schedule=_cronograma(
                    numero_b,
                    sorteio=False,
                    dias_inscricoes=dias_inscricoes,
                ),
                stages=etapas(numero_b),
                document_requirements=_documento_de_identidade_do_edital_b(numero_b),
                area="Validação local de CPF coincidente por pontuação",
                correlation_id=correlation_id,
            )
            edital_b.refresh_from_db()
            _declarar_regra(
                elaborador,
                edital_b,
                numero_b,
                correlation_id=correlation_id,
            )
            demonstracao._publicar(elaborador, homologador, publicador, edital_b)

        processo.refresh_from_db()
        self._resumo(processo, list(processo.editais.order_by("number")))

    def _resumo(self, processo, editais):
        self.stdout.write(self.style.SUCCESS("Massa local da feature 182 pronta."))
        self.stdout.write(f"Processo: {processo.institutional_code} — {processo.id}")
        for edital in editais:
            self.stdout.write(
                f"Edital {edital.number}/{edital.year}: {edital.title} — {edital.status} — "
                f"http://localhost:8000/gestao/editais/{edital.id}/"
            )
