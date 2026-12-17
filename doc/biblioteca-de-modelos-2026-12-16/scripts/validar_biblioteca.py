"""Valida cada modelo da biblioteca aplicando-o a um Edital novo, de outra Unidade.

Uso, a partir de `backend/` (ver `gps.py`), depois de `construir_biblioteca.py`:

    BIBLIOTECA_BANCO=ps_modelos DB_NAME=ps_modelos DB_RUNTIME_USER=<superusuário local> \\
      uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/validar_biblioteca.py

**Um modelo não está pronto porque o arquivo é JSON válido.** Para cada modelo disponível, este
roteiro cria um Edital vazio na Unidade de teste, confere a aplicabilidade (a aplicação desfeita,
188, D-008), aplica o modelo pelo comando da biblioteca e confere, no Edital derivado:

- **integridade**: as mesmas contagens da versão-base, coleção a coleção;
- **identidades**: nenhuma identidade da versão-base no derivado (SC-3121);
- **referências**: marco → Etapa, corte → Etapa governada, desempate → fato, Etapa → Evento,
  resultado da Etapa → Etapa, critério → documento, documento → Perfil, quadro e sequência de
  convocação → Modalidade do mesmo Perfil;
- **cronograma**: um só período de inscrições, nenhum Evento repetido, um Evento por papel na
  publicação própria de cada Etapa, todos os Eventos planejados;
- **dado operacional**: zero inscrição, sorteio, resultado, convocação ou publicação (SC-3123);
- **o que distingue as duas convocações**: a da Etapa (Evento de convocação da publicação própria,
  corte que governa Etapa) e a das vagas (forma de convocação, sequência, reversão);
- **pendências**: o que a submissão acusaria agora, impeditivo e advertência;
- **prévia**: o documento se compõe; o texto é guardado, e as menções ao edital de origem, contadas;
- **independência e personalização**: o derivado é alterado e gravado, e a versão-base continua com
  o mesmo resumo; uma segunda aplicação entrega os valores da base, e não os alterados.

Grava `evidencias/validacao/<modelo>.json` e `evidencias/validacao/previa-<modelo>.pdf`. Sai com
código 1 se alguma conferência estrutural falhar; pendência legítima não é falha.
"""

import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter

import gps
from catalogo import MODELOS
from django.apps import apps

from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.editais.models.modelos import ModeloDeEdital
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.canonical import canonical_sha256

EVIDENCIAS = gps.PASTA / "evidencias" / "validacao"
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

# O que é configuração do Edital, e por isso existe no derivado. Tudo o mais que aponta o Edital é
# registro de execução, e num derivado recém-aplicado tem de estar vazio.
CONFIGURACAO = {
    "editais.AnexoEdital",
    "editais.Cronograma",
    "editais.DocumentoExigido",
    "editais.EtapaAvaliacao",
    "editais.PerfilVaga",
    "editais.SecaoEdital",
    "coincidencias.RegraDeCpfCoincidente",
}


def identidades(no, achadas=None):
    achadas = set() if achadas is None else achadas
    if isinstance(no, dict):
        for chave, valor in no.items():
            if chave == "editalId":
                continue
            identidades(valor, achadas)
    elif isinstance(no, list):
        for item in no:
            identidades(item, achadas)
    elif isinstance(no, str) and UUID.match(no):
        achadas.add(no)
    return achadas


def contagens(conteudo):
    perfis = conteudo.get("profiles") or []
    etapas = conteudo.get("stages") or []
    return {
        "perfis": len(perfis),
        "modalidades": sum(len(p.get("competitionModalities") or []) for p in perfis),
        "regras_normativas": sum(
            1 for p in perfis for m in p.get("competitionModalities") or [] if m.get("normativeRule")
        ),
        "linhas_do_quadro": sum(len(p.get("vacancyTable") or []) for p in perfis),
        "marcos": sum(len(p.get("classificationMilestones") or []) for p in perfis),
        "desempates": sum(
            len(m.get("tiebreakers") or []) for p in perfis for m in p.get("classificationMilestones") or []
        ),
        "fatos_declarados": sum(len(p.get("declaredFacts") or []) for p in perfis),
        "posicoes_da_sequencia": sum(
            len((p.get("convocationSequence") or {}).get("positions") or []) for p in perfis
        ),
        "eventos": len(conteudo.get("schedule") or []),
        "etapas": len(etapas),
        "criterios": sum(len(e.get("criteria") or []) for e in etapas),
        "documentos": len(conteudo.get("documentRequirements") or []),
        "secoes_redigidas": sum(1 for s in conteudo.get("sections") or [] if s.get("content")),
        "vagas_imediatas": sum(p.get("immediateVacancies") or 0 for p in perfis),
    }


def referencias_quebradas(conteudo):
    problemas = []
    etapas = {str(e["id"]) for e in conteudo.get("stages") or []}
    eventos = {str(e["id"]) for e in conteudo.get("schedule") or []}
    documentos = {str(d["id"]) for d in conteudo.get("documentRequirements") or []}
    perfis = {str(p["id"]) for p in conteudo.get("profiles") or []}
    for etapa in conteudo.get("stages") or []:
        if etapa.get("scheduleEventId") and str(etapa["scheduleEventId"]) not in eventos:
            problemas.append(f"Etapa «{etapa['name']}» aponta Evento que não existe")
        for criterio in etapa.get("criteria") or []:
            alvo = criterio.get("documentRequirementId")
            if alvo and str(alvo) not in documentos:
                problemas.append(f"Critério «{criterio['name']}» aponta documento que não existe")
    for evento in conteudo.get("schedule") or []:
        marca = evento.get("stageResult")
        if marca and str(marca.get("stageId")) not in etapas:
            problemas.append(f"Evento «{evento['description']}» aponta Etapa que não existe")
    for documento in conteudo.get("documentRequirements") or []:
        if documento.get("profileId") and str(documento["profileId"]) not in perfis:
            problemas.append(f"Documento «{documento['name']}» aponta Perfil que não existe")
    for perfil in conteudo.get("profiles") or []:
        modalidades = {str(m["id"]) for m in perfil.get("competitionModalities") or []}
        fatos = {str(f["id"]) for f in perfil.get("declaredFacts") or []}
        ampla = perfil.get("generalCompetitionModalityId")
        if ampla and str(ampla) not in modalidades:
            problemas.append(f"Perfil «{perfil['name']}»: a ampla concorrência não é Modalidade dele")
        for linha in perfil.get("vacancyTable") or []:
            if linha.get("modalityId") and str(linha["modalityId"]) not in modalidades:
                problemas.append(f"Perfil «{perfil['name']}»: linha do quadro de outra Modalidade")
        for posicao in (perfil.get("convocationSequence") or {}).get("positions") or []:
            if posicao is not None and str(posicao) not in modalidades:
                problemas.append(f"Perfil «{perfil['name']}»: posição da sequência de outra lista")
        for marco in perfil.get("classificationMilestones") or []:
            for etapa_id in marco.get("stages") or []:
                if str(etapa_id) not in etapas:
                    problemas.append(f"Marco «{marco['name']}» enumera Etapa que não existe")
            governada = (marco.get("cutRule") or {}).get("governedStage")
            if governada and governada != "NONE" and str(governada) not in etapas:
                problemas.append(f"Marco «{marco['name']}»: o corte governa Etapa que não existe")
            for desempate in marco.get("tiebreakers") or []:
                parametros = desempate.get("parameters") or {}
                if parametros.get("stageId") and str(parametros["stageId"]) not in etapas:
                    problemas.append(f"Marco «{marco['name']}»: desempate por Etapa que não existe")
                if parametros.get("factId") and str(parametros["factId"]) not in fatos:
                    problemas.append(f"Marco «{marco['name']}»: desempate por fato de outro Perfil")
    return problemas


def cronograma(conteudo):
    eventos = conteudo.get("schedule") or []
    repetidos = [
        chave
        for chave, quantas in Counter(
            (e.get("description"), str(e.get("startAt")), str(e.get("endAt"))) for e in eventos
        ).items()
        if quantas > 1
    ]
    papeis = Counter(
        (str(e["stageResult"]["stageId"]), e["stageResult"]["role"]) for e in eventos if e.get("stageResult")
    )
    return {
        "eventos": len(eventos),
        "periodos_de_inscricao": sum(1 for e in eventos if e.get("isRegistrationPeriod")),
        "eventos_repetidos": [list(chave) for chave in repetidos],
        "papeis_repetidos_na_publicacao_propria": [list(k) for k, v in papeis.items() if v > 1],
        "situacoes": dict(Counter(e.get("status") or "PLANEJADO" for e in eventos)),
        "ligados_a_etapa_como_execucao": sum(
            1 for etapa in conteudo.get("stages") or [] if etapa.get("scheduleEventId")
        ),
        "ligados_a_etapa_como_resultado": sum(1 for e in eventos if e.get("stageResult")),
    }


def convocacoes(conteudo):
    etapas = {str(e["id"]): e["name"] for e in conteudo.get("stages") or []}
    para_etapas = []
    for evento in conteudo.get("schedule") or []:
        marca = evento.get("stageResult") or {}
        if marca.get("role") == "CONVOCACAO":
            para_etapas.append(
                f"Evento «{evento['description']}» convoca para a Etapa «{etapas[str(marca['stageId'])]}»"
            )
    for perfil in (conteudo.get("profiles") or [])[:1]:
        for marco in perfil.get("classificationMilestones") or []:
            regra = marco.get("cutRule") or {}
            governada = regra.get("governedStage")
            if governada and governada != "NONE":
                alvo = regra.get("targetCount") if regra.get("targetKind") == "FIXED" else "quadro"
                para_etapas.append(
                    f"O corte do marco «{marco['name']}» (alvo {alvo}, excedente "
                    f"{regra.get('surplusCount')}) leva à Etapa «{etapas[str(governada)]}»"
                )
    para_vagas = Counter()
    for perfil in conteudo.get("profiles") or []:
        para_vagas[f"forma: {perfil.get('callForm')}"] += 1
        sequencia = perfil.get("convocationSequence")
        if sequencia:
            para_vagas[f"sequência de {len(sequencia['positions'])} posições, {sequencia['endRule']}"] += 1
        reversao = perfil.get("vacancyReversion")
        if reversao:
            para_vagas[f"reversão: {reversao['kind']}"] += 1
        para_vagas[f"cadastro de reserva: {perfil.get('reserveType')}"] += 1
    return {"para_etapas": para_etapas, "para_vagas_por_perfil": dict(para_vagas)}


def dado_operacional(edital):
    achado = {}
    for modelo in apps.get_models():
        rotulo = f"{modelo._meta.app_label}.{modelo.__name__}"
        if rotulo in CONFIGURACAO:
            continue
        for campo in modelo._meta.get_fields():
            if getattr(campo, "related_model", None) is Edital and (
                getattr(campo, "many_to_one", False)
                or (getattr(campo, "one_to_one", False) and not campo.auto_created)
            ):
                quantas = modelo.objects.filter(**{campo.name: edital}).count()
                if quantas:
                    achado[rotulo] = quantas
    return achado


def texto_da_previa(pdf: bytes) -> tuple[str, int]:
    with tempfile.NamedTemporaryFile(suffix=".pdf") as arquivo:
        arquivo.write(pdf)
        arquivo.flush()
        texto = subprocess.run(
            ["pdftotext", "-layout", arquivo.name, "-"], capture_output=True, text=True
        ).stdout
        info = subprocess.run(["pdfinfo", arquivo.name], capture_output=True, text=True).stdout
    paginas = re.search(r"Pages:\s+(\d+)", info)
    return texto, int(paginas.group(1)) if paginas else 0


def validar(modelo, registro, ordem):
    elaborador = gps.ator(gps.ELABORACAO, unidade=gps.UNIDADE_DE_TESTE)
    base = elevar(registro.versao.content)
    resumo_da_base = registro.versao.content_hash
    falhas = []

    def conferir(condicao, mensagem):
        if not condicao:
            falhas.append(mensagem)
        return bool(condicao)

    destino = gps.criar_edital(
        codigo=f"VALIDACAO-{ordem:02d}",
        numero=f"V{ordem:02d}",
        ano=2027,
        titulo=f"Edital de validação do modelo «{modelo['nome']}»"[:255],
        descricao=f"{gps.MARCA}. Edital fictício, criado para validar a aplicação do modelo.",
        unidade=gps.UNIDADE_DE_TESTE,
    )
    aplicabilidade = servico.conferir_modelo(
        actor=elaborador,
        edital_id=destino.id,
        modelo_id=registro.id,
        expected_revision=destino.revision,
    )
    destino.refresh_from_db()
    conferir(aplicabilidade.aplicavel, f"não aplicável: {aplicabilidade.motivo}")
    conferir(destino.revision == 1, "a conferência de aplicabilidade avançou a revisão")
    conferir(not gps.conteudo_atual(destino).get("profiles"), "a conferência deixou conteúdo")

    servico.aplicar_modelo(
        actor=elaborador,
        edital_id=destino.id,
        modelo_id=registro.id,
        expected_revision=destino.revision,
        idempotency_key=gps.chave("validar", modelo["slug"]),
        correlation_id=gps.CORRELACAO,
    )
    derivado = gps.conteudo_atual(destino)

    na_base, no_derivado = contagens(base), contagens(derivado)
    conferir(na_base == no_derivado, f"contagens divergem: {na_base} × {no_derivado}")
    comuns = identidades(base) & identidades(derivado)
    conferir(not comuns, f"{len(comuns)} identidade(s) da base no derivado")
    quebradas = referencias_quebradas(derivado)
    conferir(not quebradas, f"referências quebradas: {quebradas[:3]}")
    agenda = cronograma(derivado)
    conferir(agenda["periodos_de_inscricao"] == 1, "período de inscrições não é único")
    conferir(not agenda["eventos_repetidos"], "há Evento repetido")
    conferir(not agenda["papeis_repetidos_na_publicacao_propria"], "papel repetido numa Etapa")
    conferir(set(agenda["situacoes"]) <= {"PLANEJADO"}, "há Evento que não está planejado")
    operacional = dado_operacional(destino)
    conferir(not operacional, f"dado operacional no derivado: {operacional}")
    metodo = derivado.get("drawMethod") or {}
    sorteia = any(
        m.get("orderProduction") == "POR_SORTEIO"
        for p in derivado.get("profiles") or []
        for m in p.get("classificationMilestones") or []
    )
    conferir(not metodo.get("occurrence"), "a extração do sorteio da base veio para o derivado")
    conferir(destino.institution_scope == gps.UNIDADE_DE_TESTE, "o derivado mudou de Unidade")
    conferir(destino.number == f"V{ordem:02d}", "a identificação do derivado mudou")

    achados = [
        {
            "gravidade": getattr(a.severity, "name", str(a.severity)),
            "codigo": a.code,
            "mensagem": a.message,
        }
        for a in gps.achados(destino)
    ]
    impeditivos = [a for a in achados if a["gravidade"] != "WARNING"]
    esperados = {"common_draw_method_invalid", "draw_method_invalid"} if sorteia else set()
    inesperados = [a for a in impeditivos if a["codigo"] not in esperados]
    conferir(not inesperados, f"impeditivo inesperado: {[a['codigo'] for a in inesperados]}")
    if sorteia:
        conferir(impeditivos, "o derivado de sorteio não pediu a extração de novo")

    pdf = gps.previa_do_documento(destino)
    texto, paginas = texto_da_previa(pdf)
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)
    (EVIDENCIAS / f"previa-{modelo['slug']}.pdf").write_bytes(pdf)
    numero, ano = modelo["referencia"].split("/")
    mencoes = re.findall(rf"\b0?{numero}\s*/\s*{ano}\b", texto)
    conferir(paginas > 0 and len(texto) > 2000, "a prévia do documento saiu vazia")
    conferir("PRÉVIA" in texto.upper() or "PREVIA" in texto.upper(), "a prévia não se diz prévia")

    # Independência e personalização: altera o derivado, e a base continua igual.
    rascunho = gps.rascunho_atual(destino)
    perfil = rascunho["profiles"][0]
    nome_da_base = perfil["name"]
    perfil["name"] = "Perfil personalizado na validação"
    perfil["immediateVacancies"] = (perfil["immediateVacancies"] or 0) + 0
    rascunho["schedule"][0]["description"] = "Evento personalizado na validação"
    gps.gravar_rascunho(destino, rascunho, area="Validação da biblioteca de modelos")
    registro.refresh_from_db()
    registro.versao.refresh_from_db()
    conferir(registro.versao.content_hash == resumo_da_base, "a versão-base mudou de resumo")
    conferir(
        canonical_sha256(registro.versao.content) == resumo_da_base,
        "o conteúdo da versão-base não confere mais com o resumo dela",
    )
    personalizado = gps.conteudo_atual(destino)
    conferir(
        personalizado["profiles"][0]["name"] == "Perfil personalizado na validação"
        or any(p["name"] == "Perfil personalizado na validação" for p in personalizado["profiles"]),
        "a personalização não foi gravada",
    )
    segundo = gps.criar_edital(
        codigo=f"VALIDACAO-{ordem:02d}-B",
        numero=f"V{ordem:02d}B",
        ano=2027,
        titulo=f"Segunda aplicação do modelo «{modelo['nome']}»"[:255],
        descricao=f"{gps.MARCA}. Edital fictício da validação.",
        unidade=gps.UNIDADE_DE_TESTE,
    )
    servico.aplicar_modelo(
        actor=elaborador,
        edital_id=segundo.id,
        modelo_id=registro.id,
        expected_revision=segundo.revision,
        idempotency_key=gps.chave("validar-b", modelo["slug"]),
        correlation_id=gps.CORRELACAO,
    )
    nomes = {p["name"] for p in gps.conteudo_atual(segundo)["profiles"]}
    conferir(nome_da_base in nomes, "a segunda aplicação não trouxe o Perfil da base")
    conferir("Perfil personalizado na validação" not in nomes, "a personalização vazou")

    evento = servico.origem_por_modelo(destino)
    por_categoria = Counter(item["categoria"] for item in evento.detalhe.get("revisar") or [])
    evidencia = {
        "modelo": modelo["slug"],
        "nome": registro.nome,
        "versao_base": {"id": str(registro.versao_id), "sha256": resumo_da_base},
        "edital_derivado": {
            "numero": destino.number,
            "ano": destino.year,
            "unidade": destino.institution_scope,
        },
        "aplicabilidade": {
            "aplicavel": aplicabilidade.aplicavel,
            "segundos": aplicabilidade.segundos,
        },
        "contagens": {"base": na_base, "derivado": no_derivado, "iguais": na_base == no_derivado},
        "identidades": {
            "na_base": len(identidades(base)),
            "no_derivado": len(identidades(derivado)),
            "em_comum": len(comuns),
        },
        "referencias_quebradas": quebradas,
        "cronograma": agenda,
        "convocacoes": convocacoes(derivado),
        "dado_operacional": operacional,
        "extracao_do_sorteio_no_derivado": metodo.get("occurrence"),
        "pendencias_do_derivado": {
            "impeditivos": impeditivos,
            "advertencias_por_codigo": dict(
                Counter(a["codigo"] for a in achados if a["gravidade"] == "WARNING")
            ),
        },
        "itens_a_revisar_no_banner": dict(por_categoria),
        "previa": {
            "arquivo": f"previa-{modelo['slug']}.pdf",
            "paginas": paginas,
            "bytes": len(pdf),
            "sha256": hashlib.sha256(pdf).hexdigest(),
            "mencoes_ao_edital_de_origem": len(mencoes),
        },
        "independencia": {
            "versao_base_inalterada": registro.versao.content_hash == resumo_da_base,
            "segunda_aplicacao_traz_a_base": nome_da_base in nomes,
        },
        "falhas": falhas,
        "veredito": "aprovado" if not falhas else "reprovado",
    }
    (EVIDENCIAS / f"{modelo['slug']}.json").write_text(
        json.dumps(evidencia, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8"
    )
    print(
        f"{'✓' if not falhas else '✗'} {modelo['slug']}: {paginas} pág. de prévia; "
        f"{len(impeditivos)} impeditivo(s) esperado(s); "
        f"{sum(1 for a in achados if a['gravidade'] == 'WARNING')} advertência(s); "
        f"{len(mencoes)} menção(ões) ao edital de origem" + ("" if not falhas else f"\n    FALHAS: {falhas}")
    )
    return not falhas


def main():
    gps.exigir_banco_local()
    escolhidos = set(sys.argv[1:])
    tudo_certo = True
    for ordem, modelo in enumerate(MODELOS, start=1):
        if escolhidos and modelo["slug"] not in escolhidos:
            continue
        registro = ModeloDeEdital.objects.filter(nome__iexact=modelo["nome"]).first()
        if registro is None:
            print(f"! {modelo['slug']}: modelo não disponível neste banco")
            tudo_certo = False
            continue
        tudo_certo = validar(modelo, registro, ordem) and tudo_certo
    raise SystemExit(0 if tudo_certo else 1)


if __name__ == "__main__":
    main()
