"""Os modelos que se podem experimentar sem pôr em uso (253, FR-15707 a FR-15709).

Todo modelo com conferência aprovada e chave ainda guardada. A conversa com ele é a mesma do serviço
vigente; muda o que acontece quando algo dá errado: a configuração em uso não fica sabendo.
"""

from __future__ import annotations

from dataclasses import dataclass

from processo_seletivo.ia.application import servico
from processo_seletivo.ia.domain import nomes
from processo_seletivo.ia.infrastructure.contagem import Contador
from processo_seletivo.ia.models import ConferenciaDoServico, ConfiguracaoDoServico


@dataclass(frozen=True)
class ServicoConferido:
    """Um modelo conferido, no formato do `ServicoVigente`, sem ser o vigente."""

    conferencia: ConferenciaDoServico
    configuracao: ConfiguracaoDoServico
    suspenso: bool = False

    @property
    def contador(self) -> Contador:
        return Contador(
            tokenizer=self.configuracao.tokenizer,
            proporcao=self.configuracao.proporcao,
            por_chamada=self.configuracao.por_chamada,
        )

    def falhou(self, codigo):
        """Nada a anotar: a página do assistente fala do serviço em uso."""

    def respondeu(self):
        """Idem."""

    def estranhou(self, devolucao):
        # Só esta conferência deixa de valer (FR-15708): o modelo sai da lista até ser conferido.
        ConferenciaDoServico.objects.filter(pk=self.conferencia.pk).update(estado=nomes.MUDOU)


def conferidos() -> list[ServicoConferido]:
    """Um por endereço e modelo, da conferência mais recente. Não inclui o que está em uso.

    **Se o que está em uso parou**, a conferência nova dele entra: é o que se quer experimentar
    antes de retomar. A de antes da suspensão, não, porque provou quem já não responde.
    """
    em_uso = servico.ultima()
    suspenso_em = em_uso.estado.suspenso_em if em_uso else None
    atende = em_uso is not None and suspenso_em is None and servico.chave_legivel(em_uso)
    do_em_uso = (em_uso.endereco, em_uso.modelo) if em_uso else None
    vistos = {do_em_uso} if atende else set()
    espera = em_uso.espera if em_uso else nomes.ESPERA_PADRAO
    simultaneas = em_uso.simultaneas if em_uso else nomes.SIMULTANEAS_PADRAO
    achados = []
    for conferencia in (
        ConferenciaDoServico.objects.filter(
            estado__in=(nomes.APROVADA, nomes.MUDOU), chave__apagada_em__isnull=True
        )
        .select_related("chave")
        .order_by("-concluida_em")
    ):
        par = (conferencia.chave.endereco, conferencia.modelo)
        if par in vistos:
            continue
        if par == do_em_uso and suspenso_em is not None and conferencia.criada_em <= suspenso_em:
            continue
        vistos.add(par)
        if conferencia.estado == nomes.APROVADA:
            achados.append(
                ServicoConferido(
                    conferencia,
                    ConfiguracaoDoServico(
                        **servico.da_conferencia(conferencia),
                        espera=espera,
                        simultaneas=simultaneas,
                    ),
                )
            )
    return sorted(achados, key=lambda item: item.configuracao.modelo)
