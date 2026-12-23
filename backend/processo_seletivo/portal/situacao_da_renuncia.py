"""A renúncia à vaga como o portal a diz: a situação, o rótulo e a frase (208, FR-11235).

**Um lugar só para quatro telas** — a da renúncia, a da convocação, "Minhas inscrições" e o
acompanhamento. Duas redações do mesmo estado fariam a pessoa achar que são dois.

**"Confirmada" e "registrada" são palavras diferentes de propósito**: a primeira é o ato da pessoa,
a segunda o da comissão, e é entre as duas que quem renunciou pergunta se falta alguma coisa. Falta,
e não é dela. As mesmas duas palavras estão no recibo e no comprovante (UX-2909).

A `frase` é a do acompanhamento, que diz tudo num porquê só. A página da renúncia e a da convocação
separam os mesmos fatos em blocos (`_situacao_da_renuncia.html`, UX-2907).
"""

from dataclasses import dataclass

from django.utils import timezone

from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.convocacao.domain import renuncia as dominio
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.publicacoes.infrastructure import humano

CONFIRMADA = "Renúncia à vaga confirmada"
REGISTRADA = "Renúncia à vaga registrada"


@dataclass(frozen=True)
class RenunciaNaTela:
    ato: object
    situacao: str

    @property
    def valida(self):
        """A que a comissão não tornou sem efeito: com ela, nada se oferece nem se recebe."""
        return self.situacao != dominio.SEM_EFEITO

    @property
    def sem_efeito(self):
        return self.situacao == dominio.SEM_EFEITO

    @property
    def registrada(self):
        return self.situacao == dominio.REGISTRADA

    @property
    def sem_registro(self):
        """O Processo se encerrou com a renúncia à espera: nada mais se registra."""
        return self.situacao == dominio.SEM_REGISTRO

    @property
    def codigo(self):
        """O código da situação da inscrição (063)."""
        return "RENUNCIA_REGISTRADA" if self.registrada else "RENUNCIA_CONFIRMADA"

    @property
    def rotulo(self):
        return REGISTRADA if self.registrada else CONFIRMADA

    @property
    def titulo(self):
        if self.sem_efeito:
            return "A sua convocação voltou a valer"
        return "Renúncia registrada" if self.registrada else "Você renunciou a esta vaga"

    @property
    def confirmada_em(self):
        return _instante(self.ato.confirmada_em)

    @property
    def registrada_em(self):
        """O dia do registro. A renúncia encerra uma chamada por lista, todas no mesmo ato."""
        return _data(min(d.registrado_em for d in self.ato.desfechos.all()))

    @property
    def frase(self):
        """O que aconteceu e o que falta, em texto corrido (contrato das telas, §4)."""
        protocolo = self.ato.protocolo
        if self.sem_efeito:
            return (
                f"A comissão decidiu, em {_data(self.ato.sem_efeito.decidida_em)}, que a renúncia "
                f"de protocolo {protocolo} não tem efeito."
            )
        if self.registrada:
            return (
                f"Você confirmou a renúncia em {self.confirmada_em}, protocolo {protocolo}. A "
                f"comissão a registrou em {self.registrada_em}."
            )
        if self.sem_registro:
            return (
                f"Você confirmou a renúncia em {self.confirmada_em}, protocolo {protocolo}. O "
                "processo seletivo foi encerrado antes do registro pela comissão."
            )
        # "Nada a fazer." vem logo abaixo, no acompanhamento: dizê-lo aqui também era repetir.
        return (
            f"Você confirmou a renúncia em {self.confirmada_em}, protocolo {protocolo}. Falta o "
            "registro pela comissão, que não depende de você."
        )


def _instante(valor):
    return humano.instante(timezone.localtime(valor))


def _data(valor):
    return f"{timezone.localtime(valor):%d/%m/%Y}"


def da_inscricao(registro):
    """A renúncia mais recente desta inscrição, como as telas a dizem, ou `None`."""
    ato = nucleo.ultima(registro)
    return None if ato is None else _para_a_tela(ato, registro)


def das_inscricoes(registros):
    """`{inscricao_id: RenunciaNaTela}` das válidas, em consulta fixa, para a lista."""
    por_id = {registro.id: registro for registro in registros}
    return {
        inscricao_id: _para_a_tela(ato, por_id[inscricao_id])
        for inscricao_id, ato in nucleo.validas_por_inscricao(list(por_id)).items()
    }


def _para_a_tela(ato, registro):
    final = registro.edital.processo.status in PROCESSO_FINAL
    return RenunciaNaTela(ato, nucleo.situacao_de(ato, processo_final=final))


__all__ = ["CONFIRMADA", "REGISTRADA", "RenunciaNaTela", "da_inscricao", "das_inscricoes"]
