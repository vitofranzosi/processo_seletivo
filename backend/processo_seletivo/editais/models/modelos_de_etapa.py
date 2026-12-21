"""O contexto dos modelos de etapa no rascunho (199, FR-10141).

**Só o mínimo que a decisão do usuário de 20/12 pediu** (`Q-COMP-2`): por Etapa vinda de modelo,
qual modelo e o contexto em que cada decisão crítica foi confirmada. O pendente não se grava:
deriva-se (`editais.domain.modelos_de_etapa.pendentes`).

**Uma linha por Edital, e não uma por Etapa, e sem chave estrangeira para a Etapa** (R-003).
`replace_draft` apaga e recria as Etapas a cada gravação de qualquer passo: com `CASCADE`, gravar os
Perfis apagaria o contexto. A chave do JSON é a identidade da Etapa, que o formulário preserva.

**Fora do conteúdo, por construção.** O `edital_snapshot` lê as tabelas do conteúdo, e esta não é
uma delas: nada daqui chega ao resumo canônico, à `RevisaoEdital` nem ao documento. Não é dado
normativo — é o estado da composição, como o rascunho relacional que `replace_draft` substitui —, e
por isso muda sem trilha própria: a trilha é a da gravação do passo, que já registra o ato.
"""

import uuid

from django.db import models

from processo_seletivo.processos.models import Edital


class ContextoDosModelosDeEtapa(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.OneToOneField(
        Edital, on_delete=models.CASCADE, related_name="contexto_dos_modelos_de_etapa"
    )
    #: `{"<id da Etapa>": {"modelo": "<chave>", "confirmadas": {"<campo>": "<contexto>"}}}`.
    etapas = models.JSONField(default=dict)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "editais_contextodosmodelosdeetapa"

    def __str__(self):
        return f"Contexto dos modelos de etapa do Edital {self.edital_id}"
