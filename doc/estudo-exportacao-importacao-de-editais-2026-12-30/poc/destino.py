"""O destino: a "produção". Outro banco, outra Unidade, outra autoridade, outros identificadores.

Uso, a partir de `backend/`:

    POC_BANCO=ps_poc_exp_prd DB_NAME=ps_poc_exp_prd DB_USER=$USER DB_RUNTIME_USER=$USER \\
      uv run python ../doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc/destino.py <chave>

Lê `saida/<chave>.gps` e `saida/<chave>.rascunho.gps`, importa cada um num Edital novo, publica o
primeiro e grava `saida/<chave>.destino.json`. Antes, tenta o que não deve passar: o arquivo
adulterado, o de esquema mais novo e o que não é do GPS.
"""

import io
import json
import sys
import zipfile
import zlib
from datetime import timedelta

import comum
import pacote
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.models.anexos import AnexoEdital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.application import registro
from processo_seletivo.unidades.domain import nomes

UNIDADE = "campus-poc"


def registrar_unidade():
    institucional = Actor("poc.institucional", "institucional", frozenset({nomes.ADMINISTRAR}))
    try:
        registro.registrar(
            institucional,
            campos={
                "codigo": UNIDADE,
                "sigla": "Campus PoC",
                "nome": "Campus fictício da prova de conceito",
                "cabecalho": ["Campus fictício da prova de conceito"],
                "local": "Serra (ES)",
                "atendimento": "selecao@campus-poc.exemplo.edu.br",
            },
            motivo="Unidade fictícia do banco de destino da prova de conceito.",
            correlation_id=comum.CORRELACAO,
        )
    except DomainError as recusa:
        if recusa.code != nomes.CODIGO_JA_REGISTRADO:
            raise


def _regravar(dados, *, manifesto=None, conteudo=None):
    """O mesmo zip com o manifesto ou o conteúdo trocados — para as recusas."""
    origem = zipfile.ZipFile(io.BytesIO(dados))
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as novo:
        for info in origem.infolist():
            corpo = origem.read(info.filename)
            if info.filename == "manifesto.json" and manifesto is not None:
                corpo = json.dumps(manifesto).encode()
            if info.filename == "conteudo.json" and conteudo is not None:
                corpo = json.dumps(conteudo).encode()
            novo.writestr(info.filename, corpo)
    return memoria.getvalue()


def recusas(dados):
    """O que o destino recusa antes de gravar qualquer coisa: `{caso: código da recusa}`."""
    from processo_seletivo.shared.canonical import canonical_sha256

    manifesto, conteudo, _ = comum.abrir(dados)
    casos = {}

    def tentar(nome, arquivo):
        try:
            comum.abrir(arquivo)
            casos[nome] = "ACEITO (defeito)"
        except pacote.Recusa as recusa:
            casos[nome] = recusa.codigo

    # Uma vaga a mais, sem refazer o resumo: adulteração simples.
    mexido = json.loads(json.dumps(conteudo))
    mexido["profiles"][0]["immediateVacancies"] += 1
    tentar("vaga alterada sem refazer o resumo", _regravar(dados, conteudo=mexido))
    # O esquema de uma versão do GPS que este destino ainda não tem, com o resumo refeito.
    futuro = {**json.loads(json.dumps(conteudo)), "schemaVersion": conteudo["schemaVersion"] + 5}
    tentar(
        "exportado por GPS mais novo",
        _regravar(
            dados,
            conteudo=futuro,
            manifesto={
                **manifesto,
                "esquema": futuro["schemaVersion"],
                "resumo_do_conteudo": canonical_sha256(futuro),
            },
        ),
    )
    tentar("arquivo qualquer", b"%PDF-1.4 isto nao e uma exportacao")
    sem_anexo = io.BytesIO()
    with zipfile.ZipFile(sem_anexo, "w") as novo:
        origem = zipfile.ZipFile(io.BytesIO(dados))
        for info in origem.infolist():
            if not info.filename.startswith("anexos/"):
                novo.writestr(info.filename, origem.read(info.filename))
    tentar("anexo retirado do arquivo", sem_anexo.getvalue())
    return casos


def _numero(chave_do_modelo, sufixo):
    return str(zlib.crc32(f"{chave_do_modelo}{sufixo}".encode()) % 800 + 100)


def main(chave_do_modelo):
    banco = comum.exigir_banco_descartavel()
    registrar_unidade()
    autoridade = comum.autoridade(UNIDADE, "Diretor-Geral (fictício, produção da prova)")
    dados = (comum.SAIDA / f"{chave_do_modelo}.gps").read_bytes()
    do_rascunho = (comum.SAIDA / f"{chave_do_modelo}.rascunho.gps").read_bytes()

    casos = recusas(dados)
    print(f"[{banco}] recusas: {casos}")

    # 1. O Edital de destino nasce como todo Edital: número, título e contato são dele.
    edital = comum.criar_edital(
        unidade=UNIDADE,
        codigo=f"PRD-{chave_do_modelo}"[:60].upper(),
        numero=_numero(chave_do_modelo, "p"),
        ano=2027,
        titulo=f"Processo seletivo em produção — {chave_do_modelo}"[:255],
        email="selecao@campus-poc.exemplo.edu.br",
    )
    inicio = timezone.now()
    edital, manifesto = comum.importar(edital, dados, nome_do_arquivo=f"{chave_do_modelo}.gps")
    segundos = (timezone.now() - inicio).total_seconds()

    # 2. O que o GPS cobra do rascunho importado antes de submeter.
    faltam = comum.impeditivos(edital)
    print(f"[{banco}] impeditivos depois de importar: {faltam or 'nenhum'}")
    payload = comum.rascunho_atual(edital)
    if payload.get("drawMethod"):
        # A extração é de cada certame, e não veio: declara-se a deste.
        ultimo = max(e["endAt"] or e["startAt"] for e in payload["schedule"])
        dia = ultimo.date() + timedelta(days=1)
        while dia.weekday() != 5:
            dia += timedelta(days=1)
        payload["drawMethod"] = {
            **payload["drawMethod"],
            "occurrence": "5901",
            "occurrenceAt": f"{dia.isoformat()}T19:00:00-03:00",
        }
        comum.gravar_rascunho(edital, payload, area="Extração do sorteio do certame de destino")
    depois = comum.impeditivos(edital)

    # 3. Publica no destino, pela autoridade do destino.
    edital = comum.publicar(edital, autoridade.id)
    vigente = effective_version(edital_id=edital.id, at=timezone.now())
    anexos = [
        {
            "rotulo": a.rotulo,
            "nome": a.artefato.nome_original,
            "sha256": a.artefato.document_hash,
            "bytes": a.artefato.tamanho,
            "congelado": a.artefato.congelado_em is not None,
        }
        for a in AnexoEdital.objects.filter(edital=edital).select_related("artefato")
    ]
    evento = RegistroAuditoria.objects.filter(
        aggregate_id=edital.id, operation="IMPORTAR_EDITAL_EXPORTADO_POC"
    ).first()

    # 4. O arquivo exportado do rascunho, em outro Edital: só importa e lê os impeditivos.
    segundo = comum.criar_edital(
        unidade=UNIDADE,
        codigo=f"PRD-R-{chave_do_modelo}"[:60].upper(),
        numero=_numero(chave_do_modelo, "r"),
        ano=2027,
        titulo=f"Do rascunho — {chave_do_modelo}"[:255],
        email="selecao@campus-poc.exemplo.edu.br",
    )
    segundo, manifesto_do_rascunho = comum.importar(
        segundo, do_rascunho, nome_do_arquivo=f"{chave_do_modelo}.rascunho.gps"
    )

    resumo = {
        "banco": banco,
        "modelo": chave_do_modelo,
        "edital": f"{edital.number}/{edital.year}",
        "unidade": UNIDADE,
        "edital_id": str(edital.id),
        "segundos_da_importacao": round(segundos, 3),
        "recusas": casos,
        "impeditivos_depois_de_importar": faltam,
        "impeditivos_depois_de_declarar_a_extracao": depois,
        "manifesto": manifesto,
        "anexos_no_destino": anexos,
        "evento_de_trilha": evento.detalhe if evento else None,
        "do_rascunho": {
            "origem": manifesto_do_rascunho["origem"],
            "impeditivos": comum.impeditivos(segundo),
            "conteudo": comum.snapshot(segundo),
        },
        "conteudo_vigente": vigente.content,
    }
    (comum.SAIDA / f"{chave_do_modelo}.destino.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8"
    )
    print(
        f"[{banco}] Edital {resumo['edital']} importado em {segundos:.2f}s e publicado; "
        f"anexos: {[(a['rotulo'], a['bytes']) for a in anexos]}"
    )


if __name__ == "__main__":
    main(sys.argv[1])
