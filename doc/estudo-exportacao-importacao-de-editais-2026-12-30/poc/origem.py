"""A origem: a "homologação". Compõe, anexa, publica, retifica e exporta um Edital.

Uso, a partir de `backend/`:

    POC_BANCO=ps_poc_exp_hml DB_NAME=ps_poc_exp_hml DB_USER=$USER DB_RUNTIME_USER=$USER \\
      uv run python ../doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc/origem.py <chave>

`<chave>` é a de um modelo do GPS (`ingresso-por-titulos-com-reserva`, por exemplo). Grava três
arquivos em `saida/`: `<chave>.rascunho.gps`, exportado antes de submeter; `<chave>.gps`, exportado
do Edital publicado **e retificado**; e `<chave>.origem.json`, com o que a comparação precisa saber
do que aconteceu aqui.
"""

import json
import sys
import zlib
from datetime import datetime, timedelta

import comum
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from processo_seletivo.editais.application import anexos, modelos_de_referencia
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.publicacoes.application import retificacoes
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

UNIDADE = "cefor"
PDF = b"%PDF-1.4\n% Requerimento de Matricula - anexo da prova de conceito\n%%EOF\n"
# O método de demonstração: sem consulta à Caixa, e só fora de produção. É o que uma comissão
# usaria para ensaiar o sorteio em homologação — e o que produção recusa.
FONTE_DE_DEMONSTRACAO = "Fonte de demonstração"


def _extracao(payload):
    ultimo = max(e["endAt"] or e["startAt"] for e in payload["schedule"])
    dia = ultimo.date() + timedelta(days=1)
    while dia.weekday() != 5:
        dia += timedelta(days=1)
    return {"occurrence": "5900", "occurrenceAt": f"{dia.isoformat()}T19:00:00-03:00"}


def main(chave_do_modelo):
    banco = comum.exigir_banco_descartavel()
    comum.SAIDA.mkdir(exist_ok=True)
    autoridade = comum.autoridade(UNIDADE, "Diretora-Geral (fictícia, homologação da prova)")
    numero = str(zlib.crc32(chave_do_modelo.encode()) % 800 + 100)
    edital = comum.criar_edital(
        unidade=UNIDADE,
        codigo=f"HML-{chave_do_modelo}"[:60].upper(),
        numero=numero,
        ano=2027,
        titulo=f"Ensaio em homologação — {chave_do_modelo}"[:255],
        email="selecao.homologacao@exemplo.edu.br",
    )
    elaboradora = comum.ator("poc.elaboracao", UNIDADE)

    # 1. O ponto de partida: um modelo do GPS, com as inscrições abrindo daqui a 20 dias.
    ancora = timezone.localdate() + timedelta(days=20)
    modelos_de_referencia.aplicar_modelo_de_referencia(
        actor=elaboradora,
        edital_id=edital.id,
        chave=chave_do_modelo,
        data_ancora=ancora,
        expected_revision=edital.revision,
        idempotency_key=comum.chave("aplicar", edital.id),
        correlation_id=comum.CORRELACAO,
    )
    edital.refresh_from_db()

    # 2. Um anexo de verdade, ligado ao documento exigido que o cita: os modelos do GPS não trazem
    #    arquivo (201, D-004), e é o anexo que nenhuma origem existente leva entre bancos.
    oferta = catalogo.atual().oferta(chave_do_modelo)
    rotulo = (oferta.arquivo.get("anexos_esperados") or [{"rotulo": "ANEXO II"}])[0]["rotulo"]
    anexo = anexos.anexar(
        actor=elaboradora,
        edital_id=edital.id,
        expected_revision=edital.revision,
        arquivo=SimpleUploadedFile("requerimento-de-matricula.pdf", PDF, "application/pdf"),
        rotulo=f"{rotulo} — REQUERIMENTO DE MATRÍCULA",
        correlation_id=comum.CORRELACAO,
    )
    edital.refresh_from_db()
    payload = comum.rascunho_atual(edital)
    ligado = None
    for documento in payload["documentRequirements"]:
        if "Requerimento" in documento["name"]:
            documento["attachmentId"] = str(anexo.id)
            ligado = documento["name"]
            break

    # 3. O sorteio, quando o modelo sorteia: a fonte de demonstração e a extração.
    if payload.get("drawMethod"):
        payload["drawMethod"] = {
            **payload["drawMethod"],
            "source": FONTE_DE_DEMONSTRACAO,
            **_extracao(payload),
        }
    comum.gravar_rascunho(edital, payload, area="Composição da prova de conceito")

    faltam = comum.impeditivos(edital)
    print(f"[{banco}] impeditivos antes de submeter: {faltam or 'nenhum'}")

    # 4. A exportação do rascunho, antes de submeter.
    (comum.SAIDA / f"{chave_do_modelo}.rascunho.gps").write_bytes(
        comum.exportar(edital, ambiente="homologacao")
    )

    # 5. Publica, e retifica: o término das inscrições anda três dias e o polo P01 ganha vagas.
    #    Depois disto as tabelas do Edital dizem uma coisa e a versão vigente, outra.
    edital = comum.publicar(edital, autoridade.id)
    base = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    inscricoes = next(e for e in base.content["schedule"] if e.get("isRegistrationPeriod"))
    novo_fim = datetime.fromisoformat(inscricoes["endAt"]) + timedelta(days=3)
    perfil = next(p for p in base.content["profiles"] if p["code"] == "P01")
    geral = next(linha for linha in perfil["vacancyTable"] if linha.get("modalityId") is None)
    mudancas = [
        {
            "targetPath": f"/schedule/id={inscricoes['id']}/endAt",
            "operation": "REPLACE",
            "newValue": novo_fim.isoformat(),
        },
        {
            "targetPath": f"/profiles/id={perfil['id']}/vacancyTable/id={geral['id']}"
            "/immediateVacancies",
            "operation": "REPLACE",
            "newValue": geral["immediateVacancies"] + 2,
        },
        {
            "targetPath": f"/profiles/id={perfil['id']}/immediateVacancies",
            "operation": "REPLACE",
            "newValue": perfil["immediateVacancies"] + 2,
        },
    ]
    retificacao, _ = retificacoes.create_retification(
        actor=comum.ator("poc.retificacao", UNIDADE),
        edital_id=edital.id,
        data={
            "baseSnapshotId": str(base.id),
            "justification": "Prova de conceito: o prazo anda e o polo ganha duas vagas.",
            "changes": mudancas,
        },
        idempotency_key=comum.chave("retificar", edital.id),
        correlation_id=comum.CORRELACAO,
    )
    for acao, quem in (("submeter", "poc.retificacao"), ("homologar", "poc.homologacao-r")):
        retificacao.refresh_from_db()
        retificacao, _ = retificacoes.transition_retification(
            actor=comum.ator(quem, UNIDADE),
            retificacao_id=retificacao.id,
            expected_revision=retificacao.revision,
            action=acao,
            reason="Prova de conceito.",
            idempotency_key=comum.chave(acao, retificacao.id),
            correlation_id=comum.CORRELACAO,
        )
    retificacao.refresh_from_db()
    retificacoes.publish_retification(
        actor=comum.ator("poc.publicacao-r", UNIDADE),
        retificacao_id=retificacao.id,
        expected_revision=retificacao.revision,
        autoridade_id=autoridade.id,
        idempotency_key=comum.chave("publicar-r", retificacao.id),
        correlation_id=comum.CORRELACAO,
    )

    # 6. A exportação do publicado: a versão vigente, com a Retificação dentro.
    edital.refresh_from_db()
    arquivo = comum.exportar(edital, ambiente="homologacao")
    (comum.SAIDA / f"{chave_do_modelo}.gps").write_bytes(arquivo)
    vigente = effective_version(edital_id=edital.id, at=timezone.now())
    das_tabelas = comum.snapshot(edital)
    p01_nas_tabelas = next(p for p in das_tabelas["profiles"] if p["code"] == "P01")
    p01_vigente = next(p for p in vigente.content["profiles"] if p["code"] == "P01")
    resumo = {
        "banco": banco,
        "modelo": chave_do_modelo,
        "edital": f"{edital.number}/{edital.year}",
        "unidade": UNIDADE,
        "edital_id": str(edital.id),
        "resumo_da_versao_vigente": vigente.content_hash,
        "bytes_do_arquivo": len(arquivo),
        "documento_ligado_ao_anexo": ligado,
        "vagas_do_P01": {
            "nas_tabelas_do_edital": p01_nas_tabelas["immediateVacancies"],
            "na_versao_vigente": p01_vigente["immediateVacancies"],
        },
        "conteudo_vigente": vigente.content,
    }
    (comum.SAIDA / f"{chave_do_modelo}.origem.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8"
    )
    print(
        f"[{banco}] Edital {resumo['edital']} publicado e retificado; arquivo de "
        f"{len(arquivo)} bytes; vagas do P01: {resumo['vagas_do_P01']}"
    )


if __name__ == "__main__":
    main(sys.argv[1])
