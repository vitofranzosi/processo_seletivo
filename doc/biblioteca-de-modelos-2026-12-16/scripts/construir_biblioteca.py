"""Constrói a biblioteca no banco local: de cada arquivo-modelo a um Modelo de Edital disponível.

Uso, a partir de `backend/` (ver `gps.py`):

    BIBLIOTECA_BANCO=ps_modelos DB_NAME=ps_modelos DB_RUNTIME_USER=<superusuário local> \\
      uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/construir_biblioteca.py [slug…]

**O caminho de cada modelo é o que uma pessoa faria nas telas**, e nenhum outro:

1. o Gestor cria o Processo e o Edital-base, marcado como base de modelo;
2. o Elaborador importa o arquivo-modelo pela importação oficial (183), respondendo às decisões
   que a conferência pede — as respostas são as do catálogo;
3. o Elaborador completa a Classificação e o que mais a importação não traz (`composicao.py`), pela
   mesma gravação de rascunho da tela;
4. submissão, homologação e publicação, por três atores, com a autoridade fictícia do banco local;
5. o curador disponibiliza o modelo (188), que fixa a versão publicada.

**Nenhuma regra é contornada.** Se a publicação recusa, o roteiro para e mostra a recusa do
domínio. As advertências que restam ficam gravadas na evidência do modelo, e o catálogo as explica.

Um modelo já disponível com o mesmo nome é pulado: para reconstruir, recrie o banco.
"""

import json
import sys
from datetime import date, timedelta

import gps
from catalogo import MODELOS
from composicao import COMPOSICOES, Contexto

from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.editais.domain import modelos as dominio
from processo_seletivo.editais.importacao import leitura
from processo_seletivo.editais.importacao.leitura import Recusa
from processo_seletivo.editais.importacao.traducao import traduzir
from processo_seletivo.editais.models.modelos import ModeloDeEdital
from processo_seletivo.shared.api.problems import DomainError

ANO_DA_BASE = 2027
EVIDENCIAS = gps.PASTA / "evidencias" / "construcao"


def decisoes_da_conferencia(documento, regras):
    """As respostas às decisões que a conferência da importação pede, pelas regras do catálogo."""
    traducao = traduzir(documento, {}, provisorio=True)
    respostas, sem_resposta = {}, []
    for pedida in traducao.pedidas:
        partes = pedida.chave.split(":")
        if pedida.tipo == "hora":
            respostas[pedida.chave] = regras["horas"][partes[2]]
        elif pedida.tipo == "reserva":
            por_perfil = regras.get("reserva_por_perfil") or {}
            respostas[pedida.chave] = por_perfil.get(pedida.ref, regras.get("reserva"))
        elif pedida.tipo in ("eliminatoria", "classificatoria", "forma"):
            valor = (regras.get("etapas") or {}).get(pedida.ref, {}).get(pedida.tipo)
            respostas[pedida.chave] = valor
        elif pedida.tipo == "fundamento":
            respostas[pedida.chave] = (regras.get("fundamentos") or {}).get(pedida.ref)
        elif pedida.tipo == "omitir" and pedida.ref in (regras.get("omitir") or ()):
            respostas[pedida.chave] = "sim"
        if pedida.obrigatoria and not respostas.get(pedida.chave):
            sem_resposta.append(pedida.chave)
    if sem_resposta:
        raise SystemExit(f"O catálogo não responde a: {', '.join(sem_resposta)}")
    return {chave: valor for chave, valor in respostas.items() if valor}


def estimador_de_concurso():
    """Estima o concurso da Loteria Federal de um dia futuro, a partir do último publicado."""
    from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import LoteriaFederal

    consulta = LoteriaFederal().consultar_ultimo()
    if consulta.ultimo is None:
        raise SystemExit(f"A Caixa não informou o último concurso: {consulta.motivo}.")
    numero, em = consulta.ultimo.numero, consulta.ultimo.em

    def concurso_para(dia: date) -> int:
        extracoes, cursor = 0, em
        while cursor < dia:
            cursor += timedelta(days=1)
            extracoes += cursor.weekday() in (2, 5)
        return numero + extracoes

    return concurso_para


def _achados(edital):
    return [
        {
            "gravidade": getattr(a.severity, "name", str(a.severity)),
            "codigo": a.code,
            "mensagem": a.message,
            "caminho": a.path,
        }
        for a in gps.achados(edital)
    ]


def construir(modelo, autoridade, concurso_para):
    if ModeloDeEdital.objects.filter(nome__iexact=modelo["nome"]).exists():
        print(f"= {modelo['slug']}: já disponível, pulado")
        return None
    arquivo = gps.PASTA / "modelos" / f"{modelo['slug']}.json"
    conteudo = arquivo.read_bytes()
    documento = leitura.ler(conteudo, limite_bytes=1024 * 1024, profundidade=32)
    decisoes = decisoes_da_conferencia(documento, modelo["decisoes"])

    titulo = f"Base do modelo «{modelo['nome']}»"
    edital = gps.criar_edital(
        codigo=modelo["base"]["codigo"],
        numero=modelo["base"]["numero"],
        ano=ANO_DA_BASE,
        titulo=titulo,
        descricao=(
            f"{gps.MARCA}. Edital-base da biblioteca de modelos, composto a partir do arquivo "
            f"{arquivo.name} (referência: Edital {modelo['referencia']} do Cefor/Ifes), com "
            "calendário de referência. Serve de ponto de partida para novos Editais."
        ),
    )
    try:
        edital, preparo = gps.importar(edital, conteudo, decisoes, arquivo.name)
    except Recusa as recusa:
        for problema in recusa.problemas:
            print(f"  RECUSA ({recusa.camada}) {problema.onde}: {problema.mensagem}")
        raise SystemExit(1) from recusa
    traducao = preparo.traducao
    importado = gps.rascunho_atual(edital)

    payload = COMPOSICOES[modelo["composicao"]](importado, Contexto(traducao.mapa, concurso_para))
    try:
        gps.gravar_rascunho(edital, payload)
    except DomainError as recusa:
        print(f"  RECUSA na composição: {recusa.code}: {recusa.detail} [{recusa.campo}]")
        raise SystemExit(1) from recusa

    antes = _achados(edital)
    impeditivos = [a for a in antes if a["gravidade"] != "WARNING"]
    if impeditivos:
        for achado in impeditivos:
            print(f"  IMPEDE {achado['codigo']}: {achado['mensagem']}")
        raise SystemExit(1)

    try:
        edital = gps.publicar(edital, autoridade.id, motivo=f"Base de modelo da biblioteca. {gps.MARCA}.")
    except DomainError as recusa:
        print(f"  RECUSA na publicação: {recusa.code}: {recusa.detail}")
        raise SystemExit(1) from recusa

    registro = servico.disponibilizar(
        actor=gps.curador(),
        edital_id=edital.id,
        nome=modelo["nome"],
        finalidade=modelo["finalidade"],
        categoria=modelo["categoria"],
        idempotency_key=gps.chave("disponibilizar", modelo["slug"]),
        correlation_id=gps.CORRELACAO,
    )
    ficha = servico.ficha(registro)
    evidencia = {
        "modelo": modelo["slug"],
        "nome": registro.nome,
        "categoria": registro.categoria,
        "arquivo_importado": {
            "nome": arquivo.name,
            "sha256": preparo.sha256,
            "bytes": preparo.bytes,
        },
        "edital_base": {
            "numero": edital.number,
            "ano": edital.year,
            "titulo": edital.title,
            "situacao": edital.status,
        },
        "importacao": {
            "resumo": traducao.resumo,
            "decisoes_respondidas": len(traducao.decisoes),
            "decisoes": traducao.decisoes,
            "nao_importados": traducao.nao_importados,
            "derivados": traducao.derivados,
            "avisos": traducao.avisos,
            "validade": traducao.validade,
        },
        "advertencias_na_publicacao": antes,
        "versao_base": {"id": str(registro.versao_id), "sha256": registro.versao.content_hash},
        "caracteristicas": [c.rotulo for c in dominio.caracteristicas(ficha.conteudo)],
        "resumo_do_que_vem": dominio.resumo_do_conteudo(ficha.conteudo),
        "sintese_das_etapas": dominio.sintese_das_etapas(ficha.conteudo),
        "itens_a_revisar": dominio.itens_a_revisar(ficha.conteudo),
    }
    EVIDENCIAS.mkdir(parents=True, exist_ok=True)
    (EVIDENCIAS / f"{modelo['slug']}.json").write_text(
        json.dumps(evidencia, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8"
    )
    print(
        f"+ {modelo['slug']}: {traducao.resumo['perfis']} Perfis, {traducao.resumo['eventos']} "
        f"Eventos, {traducao.resumo['etapas']} Etapas; {len(traducao.nao_importados)} não "
        f"importado(s); {len(antes)} advertência(s); características: "
        + ", ".join(evidencia["caracteristicas"])
    )
    return registro


def main():
    banco = gps.exigir_banco_local()
    escolhidos = set(sys.argv[1:])
    autoridade = gps.autoridade_da_unidade()
    concurso_para = estimador_de_concurso()
    print(f"Banco {banco}; autoridade: {autoridade.cargo}")
    falhas = []
    for modelo in MODELOS:
        if escolhidos and modelo["slug"] not in escolhidos:
            continue
        try:
            construir(modelo, autoridade, concurso_para)
        except SystemExit as parada:
            # Um modelo recusado não impede os outros: a recusa já foi impressa, e o código de
            # saída do roteiro a carrega.
            falhas.append(modelo["slug"])
            print(f"! {modelo['slug']}: não construído ({parada.code})")
    if falhas:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
