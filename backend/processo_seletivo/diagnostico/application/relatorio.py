"""A emissão do relatório do diagnóstico (223, FR-12551 a FR-12556, D-010, D-011).

**O relatório é a leitura da página, no instante em que é gerado** (FR-12554): este módulo chama
`pagina.ler` e entrega o resultado a quem compõe. Gerar não executa verificação, e o resultado
vencido consta como "não verificado".

**O arquivo não é guardado** (FR-12555). Cada emissão tem um identificador, impresso no pé de cada
página; a trilha guarda o identificador, quem gerou, o instante, o veredito e o resumo
criptográfico do arquivo. É o que permite conferir, depois, que o anexo do checklist de entrada em
produção é o que o sistema emitiu — sem criar um acervo de documentos com endereço de servidor.

**Quem compõe vem de fora.** A composição mora em `interface`, ao lado do compositor dos
documentos gerenciais, e este módulo a recebe como função: `diagnostico` não importa `interface`.
"""

import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime

from django.db import transaction
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.diagnostico.application import acesso, pagina

OPERACAO = "ambiente.relatorio_gerado"


@dataclass(frozen=True)
class EmissaoDoRelatorio:
    """O agregado do evento da trilha: a emissão só existe como identificador (D-013)."""

    pk: uuid.UUID


@dataclass(frozen=True)
class Relatorio:
    emissao: uuid.UUID
    gerado_em: datetime
    nome_do_arquivo: str
    conteudo: bytes
    resumo: str


SEM_NOME = "pessoa sem nome informado"


def quem_gerou(pessoa) -> str:
    """O nome de quem gerou o relatório — e nunca o e-mail (FR-12553, contracts/relatorio.md, §3).

    Na tela, quem não tem nome aparece pelo e-mail (`nome_legivel`), e está certo: a tela é de quem
    administra. O relatório sai do sistema, anexado a um checklist, e não leva endereço de e-mail
    de pessoa nenhuma. A trilha guarda quem o gerou, pelo identificador da emissão.
    """
    return (pessoa.first_name or "").strip() or SEM_NOME


def nome_do_arquivo(gerado_em) -> str:
    return f"diagnostico-do-ambiente-{timezone.localtime(gerado_em):%Y%m%d-%H%M}.pdf"


def emitir(ator, compor, *, endereco_publico="", correlation_id="") -> Relatorio:
    """Lê, compõe, registra a emissão na trilha e devolve o arquivo.

    `compor(dados, *, emissao, gerado_em, gerado_por, endereco_publico) -> bytes` é determinística:
    a mesma leitura, com a mesma emissão, dá os mesmos bytes (FR-12556).
    """
    pessoa = acesso.exigir_pessoa(ator)
    gerado_em = timezone.now()
    dados = pagina.ler(ator, endereco_publico=endereco_publico, agora=gerado_em)
    emissao = uuid.uuid4()
    conteudo = compor(
        dados,
        emissao=emissao,
        gerado_em=gerado_em,
        gerado_por=quem_gerou(pessoa),
        endereco_publico=endereco_publico,
    )
    resumo = hashlib.sha256(conteudo).hexdigest()
    with transaction.atomic():
        record_event(
            actor=ator,
            permission=acesso.PERMISSAO,
            operation=OPERACAO,
            aggregate=EmissaoDoRelatorio(emissao),
            now=gerado_em,
            correlation_id=correlation_id,
            new_state=dados["veredito"]["codigo"],
            new_revision=None,
            detalhe={"resumo_sha256": resumo, "veredito": dados["veredito"]["codigo"]},
        )
    return Relatorio(emissao, gerado_em, nome_do_arquivo(gerado_em), conteudo, resumo)
