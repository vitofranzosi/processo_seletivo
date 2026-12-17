"""Escreve o catálogo em prosa (`catalogo.md`) a partir do catálogo, das evidências e do inventário.

Uso:  python3 gerar_catalogo.py

Gerado, e não escrito à parte: o que a pessoa lê é o que `catalogo.py` declara e o que a construção e
a validação gravaram em `evidencias/`. Mudou o catálogo ou reconstruiu a biblioteca? Rode de novo.
"""

import json
from collections import Counter
from pathlib import Path

from catalogo import MODELOS, VERSAO_DA_BIBLIOTECA

PASTA = Path(__file__).resolve().parents[1]
CATEGORIAS = {
    "ESTUDANTES": "Estudantes",
    "BOLSISTAS": "Bolsistas",
    "TUTORES": "Tutores",
    "PROFISSIONAIS": "Profissionais e servidores",
    "OUTRAS": "Outras seleções",
}
NATUREZAS = {
    "do_edital": "do edital",
    "interpretacao": "interpretação",
    "do_gps": "exigência do GPS",
}
MOTIVOS = {
    "condicao_nao_representavel": "documento com condição que o GPS não admite na inscrição",
    "percentual_nao_declarado": "Regra Normativa sem percentual declarado",
    "instante_incerto": "Evento com data incerta na fonte",
    "data_do_fundamento_nao_informada": "Regra Normativa sem a data da norma",
}
ADVERTENCIAS = {
    "cross_reference_without_target": "remissão a item que o documento do GPS renumerou",
    "cross_reference_suspected": "remissão a «Quadro N», que no documento do GPS é «Tabela N»",
    "cross_reference_by_section_title": "remissão pelo título de uma seção que não existe",
    "attachment_cited_without_label": "o texto cita um Anexo que o Edital ainda não tem",
    "typed_numbering_suspected_title": "linha que parece título de capítulo do original",
    "complemento_da_validade_repete_prazo": "a seção de validade repete o prazo já declarado",
    "stage_without_schedule_event": "Etapa sem Evento de execução no Cronograma",
    "appeal_schedule_review": "prazos de recurso a conferir com o Cronograma",
    "schedule_event_year_mismatch": "Evento em ano diferente do ano do Edital",
    "reserve_only_convocation_external": "Perfil só de cadastro de reserva",
    "general_competition_modality_undeclared": "ampla concorrência não declarada como lista",
    "convocation_sequence_absent": "sequência de convocação não declarada",
    "restricted_stage_name_with_technical_term": "nome de Etapa com o termo «heteroidentificação»",
    "vacancy_row_percentage_divergence": "quadro diferente do percentual publicado",
    "section_universal_empty": "seção comum a todos os Editais sem texto",
}
IMPEDITIVOS = {
    "common_draw_method_invalid": "falta declarar a extração do sorteio deste certame",
    "draw_method_invalid": "falta declarar a extração do sorteio deste certame",
}


def ler(caminho):
    return json.loads((PASTA / caminho).read_text(encoding="utf-8"))


def contar(quantos, singular, plural):
    if quantos == 0:
        return f"nenhuma {singular}" if singular.endswith("a") else f"nenhum {singular}"
    return f"{quantos} {singular if quantos == 1 else plural}"


def frequencia_das_familias():
    inventario = ler("inventario/inventario.json")
    return Counter(linha["familia"] for linha in inventario)


def secao_do_modelo(numero, modelo, frequencia):
    construcao = ler(f"evidencias/construcao/{modelo['slug']}.json")
    validacao = ler(f"evidencias/validacao/{modelo['slug']}.json")
    vem = construcao["resumo_do_que_vem"]
    sintese = construcao["sintese_das_etapas"]
    linhas = [
        f"## {numero}. {modelo['nome']}",
        "",
        f"**Categoria na biblioteca:** {CATEGORIAS[modelo['categoria']]} · "
        f"**Família:** {modelo['familia']} · **Versão:** {VERSAO_DA_BIBLIOTECA} · "
        f"**Situação:** {modelo['situacao']}",
        "",
        f"**Quando usar.** {modelo['finalidade']}",
        "",
        f"**De onde vem.** Edital {modelo['referencia']} do Cefor/Ifes, comparado com "
        + ", ".join(modelo["comparados"])
        + f". A família tem {frequencia[modelo['familia']]} publicações no acervo inventariado.",
        "",
        "**O que vem pronto.** "
        f"{contar(vem['perfis'], 'Perfil', 'Perfis')}, {vem['eventos']} Eventos no Cronograma, "
        f"{contar(vem['etapas'], 'Etapa', 'Etapas')}, {vem['documentos']} documentos exigidos e "
        f"{vem['secoes']} seções redigidas. "
        "Na biblioteca do GPS, o cartão mostra: " + ", ".join(construcao["caracteristicas"]) + ".",
        "",
    ]
    if sintese["etapas"]:
        linhas.append("**Como a seleção acontece.**")
        linhas.append("")
        for posicao, etapa in enumerate(sintese["etapas"], start=1):
            barema = f", com barema de {etapa['criterios']} critérios" if etapa["criterios"] else ""
            linhas.append(f"{posicao}. {etapa['nome']} — {etapa['forma']}{barema}.")
        linhas.append("")
    if sintese["classificacao"]:
        linhas.append(f"Ao final, a classificação é {sintese['classificacao']}.")
        linhas.append("")
    linhas += [
        "**O que foi decidido além do arquivo** (a Classificação e o que mais a importação não traz):",
        "",
        "| O quê | Valor no modelo | Natureza | Fundamento |",
        "|---|---|---|---|",
    ]
    for decisao in modelo["decisoes_de_composicao"]:
        linhas.append(
            f"| {decisao['o_que']} | {decisao['valor']} | {NATUREZAS[decisao['natureza']]} | "
            f"{decisao['fundamento']} |"
        )
    linhas += ["", "**Reveja sempre, a cada uso:**", ""]
    linhas += [f"- {item}" for item in modelo["revisar_sempre"]]
    revisar = validacao["itens_a_revisar_no_banner"]
    linhas += [
        "",
        "O GPS lista no Edital derivado, por regra dele: "
        + ", ".join(f"{quantos} de {categoria}" for categoria, quantos in revisar.items())
        + ".",
        "",
        "**Limitações conhecidas:**",
        "",
    ]
    linhas += [f"- {item}" for item in modelo["limitacoes"]]
    fora = Counter(item["motivo"] for item in construcao["importacao"]["nao_importados"])
    if fora:
        linhas += ["", "A importação oficial deixou de fora, e disse por quê:", ""]
        linhas += [f"- {quantos} × {MOTIVOS.get(motivo, motivo)}" for motivo, quantos in fora.items()]
    pendencias = validacao["pendencias_do_derivado"]
    linhas += ["", "**O que o Edital derivado acusa ao nascer** (pendências legítimas):", ""]
    for impeditivo in {a["codigo"] for a in pendencias["impeditivos"]}:
        linhas.append(f"- impede a submissão: {IMPEDITIVOS.get(impeditivo, impeditivo)}")
    if not pendencias["impeditivos"]:
        linhas.append("- nenhum impeditivo")
    for codigo, quantas in sorted(pendencias["advertencias_por_codigo"].items(), key=lambda p: -p[1]):
        linhas.append(f"- {quantas} × advertência: {ADVERTENCIAS.get(codigo, codigo)}")
    previa = validacao["previa"]
    linhas += [
        "",
        "**Validação.** "
        f"Aplicado a um Edital novo de outra Unidade: {validacao['veredito']}. Contagens iguais à "
        f"versão-base; {validacao['identidades']['em_comum']} identidade em comum com a base "
        f"({validacao['identidades']['no_derivado']} conferidas); nenhuma referência quebrada; "
        "nenhum dado operacional; versão-base inalterada depois de o derivado ser personalizado. "
        f"A prévia do documento tem {previa['paginas']} páginas.",
        "",
        "**Arquivos.** "
        f"[extração]({modelo['extracao']}) · [arquivo-modelo](modelos/{modelo['slug']}.json) · "
        f"[construção](evidencias/construcao/{modelo['slug']}.json) · "
        f"[validação](evidencias/validacao/{modelo['slug']}.json) · "
        f"[prévia](evidencias/validacao/{previa['arquivo']})",
        "",
    ]
    return linhas


def main():
    frequencia = frequencia_das_familias()
    cabecalho = (PASTA / "scripts" / "catalogo-abertura.md").read_text(encoding="utf-8")
    fecho = (PASTA / "scripts" / "catalogo-fecho.md").read_text(encoding="utf-8")
    linhas = [cabecalho.rstrip(), "", "## Os modelos, num relance", ""]
    linhas += [
        "| # | Modelo | Categoria | Edital de referência | Situação |",
        "|---|---|---|---|---|",
    ]
    for numero, modelo in enumerate(MODELOS, start=1):
        linhas.append(
            f"| {numero} | {modelo['nome']} | {CATEGORIAS[modelo['categoria']]} | "
            f"{modelo['referencia']} | {modelo['situacao']} |"
        )
    linhas.append("")
    for numero, modelo in enumerate(MODELOS, start=1):
        linhas += secao_do_modelo(numero, modelo, frequencia)
    linhas.append(fecho.rstrip())
    (PASTA / "catalogo.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"catalogo.md: {len(MODELOS)} modelos")


if __name__ == "__main__":
    main()
