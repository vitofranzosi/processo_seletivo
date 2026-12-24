"""O Requerimento de Matrícula como mais um documento da pessoa apta (221, FR-12330 a FR-12336).

**Não há arquivo**: a fonte gera o PDF quando alguém a abre. Quem lê os documentos — a página, a
verificação e o pacote — só pede `fonte.arquivo.open("rb")`, e por isso nada mais precisa saber que
este é diferente.

**Só o enviado** (`FR-434` da `031`): rascunho não é declaração. Vale o enviado mais recente, e o
rascunho de atualização que a `189` ainda pode encontrar no legado não o esconde.
"""

import io
from dataclasses import dataclass

from django.utils import timezone

from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

#: O tamanho que se conta antes de gerar, para o limite da exportação (FR-12334). Folgado sobre o
#: medido: depois da leitura vale o real.
TAMANHO_PREVISTO = 96 * 1024


def _instante(valor):
    if valor is None:
        return ""
    return f"{timezone.localtime(valor):%d/%m/%Y, às %Hh%M}"


@dataclass(frozen=True)
class Fonte:
    """O PDF de um requerimento, gerado a cada abertura e descartado com ela (FR-12324)."""

    requerimento: object
    inscricao: object
    edital: object
    perfil_nome: str

    @property
    def pk(self):
        return self.requerimento.pk

    @property
    def arquivo(self):
        return self

    def open(self, modo="rb"):
        from processo_seletivo.requerimentos.infrastructure.documento import render_pdf

        return io.BytesIO(
            render_pdf(
                self.requerimento,
                protocolo=self.inscricao.protocolo,
                identificacao=[
                    ("Edital", f"{self.edital.number}/{self.edital.year}"),
                    ("Perfil", self.perfil_nome),
                    ("Nome", self.inscricao.nome),
                    ("Inscrição", self.inscricao.protocolo),
                    ("CPF", self.inscricao.cpf),
                ],
                envio=[
                    ("Enviado em", _instante(self.requerimento.enviado_em)),
                    (
                        "Declaração de veracidade aceita em",
                        _instante(self.requerimento.declaracao_aceita_em),
                    ),
                ],
                fora=nomes.CAMPOS_FORA_DO_SETOR,
            )
        )


def enviados(inscricao_ids):
    """`{inscricao_id: o requerimento enviado mais recente}`, numa consulta (SC-5964)."""
    encontrados = {}
    for requerimento in RequerimentoDeMatricula.objects.filter(
        inscricao_id__in=list(inscricao_ids), status=nomes_do_requerimento.ENVIADO
    ).order_by("-enviado_em", "-created_at"):
        encontrados.setdefault(requerimento.inscricao_id, requerimento)
    return encontrados


__all__ = ["TAMANHO_PREVISTO", "Fonte", "enviados"]
