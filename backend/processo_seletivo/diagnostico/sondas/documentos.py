"""A amostra de integridade e a composição de documentos (222, FR-12423 a FR-12425)."""

import hashlib
import os
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings

from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura

CODIGO_DA_AMOSTRA = "documentos-integridade"
BLOCO = 1024 * 1024


def _origens():
    """As seis origens de arquivo de candidato: `(rótulo, [(caminho, resumo, instante)])`.

    Só os campos de que a conferência precisa. Nenhum identifica pessoa, e nenhum vai ao resultado:
    o que sai é a quantidade por origem (FR-12404).
    """
    from processo_seletivo.coincidencias.models import ConsultaCadastral, EvidenciaDeIdentificacao
    from processo_seletivo.convocacao.models import ApresentacaoDeDocumento
    from processo_seletivo.identidade.models import RecuperacaoDeAcesso
    from processo_seletivo.inscricoes.models import DocumentoSubmetido
    from processo_seletivo.verificacao.models import VideoDaVerificacao

    teto = tolerancias.AMOSTRA_DOCUMENTOS
    return [
        (
            "inscrição",
            DocumentoSubmetido.objects.order_by("-uploaded_at").values_list(
                "arquivo", "content_hash", "uploaded_at"
            )[:teto],
        ),
        (
            "convocação",
            ApresentacaoDeDocumento.objects.exclude(arquivo="")
            .order_by("-apresentado_em")
            .values_list("arquivo", "content_hash", "apresentado_em")[:teto],
        ),
        (
            "evidência de identificação",
            EvidenciaDeIdentificacao.objects.order_by("-enviada_em").values_list(
                "arquivo", "sha256", "enviada_em"
            )[:teto],
        ),
        (
            "consulta cadastral",
            ConsultaCadastral.objects.exclude(comprovante="")
            .exclude(sha256="")
            .order_by("-consultada_em")
            .values_list("comprovante", "sha256", "consultada_em")[:teto],
        ),
        (
            "requerimento de recuperação de acesso",
            RecuperacaoDeAcesso.objects.exclude(arquivo="")
            .order_by("-pedido_em")
            .values_list("arquivo", "content_hash", "pedido_em")[:teto],
        ),
        (
            "vídeo da verificação",
            # O vídeo eliminado pelo prazo de retenção não tem mais arquivo, e é o esperado.
            VideoDaVerificacao.objects.filter(eliminacao__isnull=True)
            .order_by("-recebido_em")
            .values_list("arquivo", "sha256", "recebido_em")[:teto],
        ),
    ]


MARCA_DO_REAPROVEITAMENTO = "Reaproveitado da verificação de"


def _reaproveitado(contexto):
    """A leitura real de menos de uma hora, em vez de reler os mesmos arquivos (FR-12424, D-016).

    Percorre as execuções completas da última hora, da mais recente para a mais antiga, e fica com
    a primeira que **leu** os arquivos. Olhar só a última execução não basta: se ela mesma já era um
    reaproveitamento, o terceiro pedido na mesma hora releria tudo. A hora conta da leitura real.
    """
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico
    from processo_seletivo.diagnostico.sondas.texto import instante

    recentes = ExecucaoDoDiagnostico.objects.filter(
        conjunto=nomes.COMPLETA,
        iniciada_em__gt=contexto.agora - tolerancias.AMOSTRA_REAPROVEITAMENTO,
    ).order_by("-iniciada_em")
    for anterior in recentes:
        for resultado in anterior.resultados:
            if (
                resultado.get("codigo") == CODIGO_DA_AMOSTRA
                and resultado["situacao"] != nomes.NAO_VERIFICADO
                and MARCA_DO_REAPROVEITAMENTO not in resultado["evidencia"]
            ):
                quando = datetime.fromisoformat(resultado["verificado_em"])
                return Leitura(
                    resultado["situacao"],
                    f"{resultado['evidencia']} {MARCA_DO_REAPROVEITAMENTO} {instante(quando)}: "
                    "a amostra não é relida em menos de uma hora.",
                )
    return None


def _resumo_do_arquivo(caminho, contexto, orcamento):
    """SHA-256 do arquivo, ou `None` se o prazo ou o volume acabaram no meio."""
    resumo = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        while bloco := arquivo.read(BLOCO):
            orcamento["bytes"] += len(bloco)
            resumo.update(bloco)
            if contexto.esgotou() or orcamento["bytes"] > tolerancias.AMOSTRA_BYTES:
                return None
    return resumo.hexdigest()


def integridade(contexto) -> Leitura:
    if not settings.ARQUIVOS_CANDIDATOS_RAIZ:
        return Leitura(nomes.NAO_CONFIGURADO, "A raiz dos documentos não está declarada.")
    reaproveitado = _reaproveitado(contexto)
    if reaproveitado is not None:
        return reaproveitado

    raiz = Path(settings.ARQUIVOS_CANDIDATOS_RAIZ)
    amostra = sorted(
        (
            (instante, rotulo, caminho, resumo)
            for rotulo, linhas in _origens()
            for caminho, resumo, instante in linhas
        ),
        key=lambda item: item[0],
        reverse=True,
    )[: tolerancias.AMOSTRA_DOCUMENTOS]
    if not amostra:
        # Um sistema recém-implantado não fica sem prontidão por não ter recebido documento ainda.
        return Leitura(nomes.NAO_SE_APLICA, "Nenhum documento registrado: não há o que conferir.")

    orcamento = {"bytes": 0}
    conferidos, ausentes, divergentes = 0, {}, {}
    interrompida = False
    for _, rotulo, caminho, esperado in amostra:
        if contexto.esgotou() or orcamento["bytes"] > tolerancias.AMOSTRA_BYTES:
            interrompida = True
            break
        alvo = Path(caminho) if os.path.isabs(caminho) else raiz / caminho
        try:
            lido = _resumo_do_arquivo(alvo, contexto, orcamento)
        except OSError:
            ausentes[rotulo] = ausentes.get(rotulo, 0) + 1
            conferidos += 1
            continue
        if lido is None:
            interrompida = True
            break
        conferidos += 1
        if lido != esperado:
            divergentes[rotulo] = divergentes.get(rotulo, 0) + 1

    def _por_origem(contagem):
        return ", ".join(f"{quantidade} de {rotulo}" for rotulo, quantidade in contagem.items())

    lidos = f"{conferidos} conferidos, {orcamento['bytes'] / tolerancias.MIB:.0f} MiB lidos."
    if ausentes or divergentes:
        partes = []
        if ausentes:
            partes.append(f"ausentes: {_por_origem(ausentes)}")
        if divergentes:
            partes.append(f"diferentes do registrado no envio: {_por_origem(divergentes)}")
        return Leitura(nomes.FALHA, f"{lidos} {'; '.join(partes).capitalize()}.")
    if interrompida:
        return Leitura(
            nomes.ATENCAO,
            f"{lidos} A amostra parou no teto de tempo ou de volume, e {len(amostra) - conferidos} "
            "ficaram de fora. Nenhum ausente nem diferente entre os conferidos.",
        )
    return Leitura(
        nomes.OPERACIONAL,
        f"{lidos} Nenhum ausente e nenhum diferente do que foi registrado no envio. A conferência "
        "de todos os documentos é do servidor, depois de uma restauração.",
    )


def composicao(contexto) -> Leitura:
    """Os ativos da release e um documento sintético, composto em memória e descartado.

    **O documento de teste não vira publicação e não é gravado** (FR-12425): `render_documento`
    devolve bytes, e esta função os mede e os solta. As duas conferências dos ativos já existiam e
    só a suíte as chamava (L-08 da auditoria).
    """
    from processo_seletivo.publicacoes.infrastructure import fonte, pdfa
    from processo_seletivo.publicacoes.infrastructure.pdf import (
        CORPO_TEXTO,
        METRICA_DO_EDITAL,
        Composicao,
        render_documento,
    )

    fonte.conferir()
    pdfa.conferir()
    composicao_de_teste = Composicao(metrica=METRICA_DO_EDITAL)
    composicao_de_teste.escrever(
        "Documento de diagnóstico. Não é ato do certame.", tamanho=CORPO_TEXTO
    )
    documento = render_documento(composicao_de_teste, identificacao="Diagnóstico do ambiente")
    if not documento.startswith(b"%PDF-") or b"<pdfaid:part>" not in documento:
        return Leitura(nomes.FALHA, "O documento de teste não saiu como PDF/A.")
    return Leitura(
        nomes.OPERACIONAL,
        "Um documento de teste foi composto em PDF/A e descartado. Fontes e perfil de cor "
        "conferidos.",
    )


#: O CEP do Cefor: resolver o próprio endereço da instituição prova a leitura, e não só o arquivo.
CEP_DE_PROVA = "29040860"


def base_de_cep(contexto) -> Leitura:
    """A base que vem com o sistema abre e responde (222, FR-12432, revista pela 245).

    **Ausente é falha, e não "não se aplica".** Ela não depende mais de ninguém carregá-la: se não
    está, a release foi construída pela metade — e a pessoa que preenche só veria "CEP não
    encontrado", sem ninguém saber por quê.
    """
    from processo_seletivo.requerimentos.infrastructure import referencia_embutida

    try:
        ficha = referencia_embutida.ficha()
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        ficha = None
    if ficha is None or referencia_embutida.buscar(CEP_DE_PROVA) is None:
        return Leitura(nomes.FALHA, "A base de CEP que vem com o sistema não pôde ser lida.")
    dia = datetime.fromisoformat(ficha["instantaneo"])
    total = f"{ficha['ceps']:,}".replace(",", ".")
    return Leitura(
        nomes.OPERACIONAL,
        f"{total} endereços, com dados de {dia:%d/%m/%Y}. Um CEP foi consultado e respondeu.",
    )
