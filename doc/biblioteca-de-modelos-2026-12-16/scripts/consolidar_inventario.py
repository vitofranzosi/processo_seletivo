"""Consolida o inventário: junta ao acervo o perfil do documento, a família e a situação da extração.

Uso:  python3 consolidar_inventario.py

Lê `inventario/acervo.json` (de `classificar_acervo.py`), `inventario/perfil-dos-editais.json` (de
`perfilar_editais.py`) e `matriz/leituras.json` (as fichas de quem leu), e escreve
`inventario/inventario.json`, `inventario/inventario.csv` e `matriz/matriz-comparativa.csv`.

**A família de cada edital tem origem declarada** (`familia_por`):

- `leitura` — o edital foi lido inteiro, e a família é a da ficha (`FAMILIA_LIDA`, abaixo);
- `termos` — o edital não foi lido: a família é a que a contagem de termos do documento sugere, pela
  regra de `familia_pelos_termos`. Serve para dizer quantos editais do acervo têm a forma de cada
  família; não é afirmação sobre aquele edital;
- `titulo` — não há documento legível, e só o título fala.

**O que os termos não distinguem**, e o inventário não finge distinguir: nos editais de bolsistas e
tutores com reserva de vagas, a palavra "entrevista" aparece tanto na entrevista de mérito quanto na
de verificação da autodeclaração. Por isso a regra separa B2 de B1 só nos editais sem reserva.
"""

import csv
import json
from collections import Counter
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1]

FAMILIAS = {
    "E1": "Ingresso por sorteio, sem reserva de vagas",
    "E1b": "Chamada pública com cadastro por sorteio",
    "E2": "Ingresso por sorteio, com reserva de vagas",
    "E3": "Ingresso por análise de títulos",
    "E9": "Outros ingressos de estudantes",
    "B1": "Seleção por títulos e entrevista",
    "B2": "Seleção só por títulos (em regra, cadastro de reserva com reserva por ordem de convocação)",
    "B3": "Seleção por títulos e prova de desempenho didático",
    "B4": "Seleção por carta e entrevista",
    "X1": "Auxílio estudantil",
    "X2": "Eleição ou composição de colegiado",
    "X3": "Seleção de propostas",
    "X4": "Composição de banca por sorteio",
    "?": "Sem documento legível",
}

# (área do portal, número, ano) → (família, observação). De quem leu o edital inteiro.
A, B, T = "alunos", "bolsistas-e-estagiarios", "tutores"
S, O, I = "assistencia-estudantil", "oportunidades-e-acoes-externas", "editais-e-oportunidades-uab"
FAMILIA_LIDA = {
    (A, 58, 2026): ("E1", "edital de referência"),
    (A, 125, 2024): ("E1", ""),
    (A, 59, 2026): ("E1", "curso presencial, duas turmas"),
    (A, 78, 2026): ("E1", "vagas remanescentes"),
    (A, 77, 2026): ("E1", "vagas remanescentes"),
    (A, 158, 2024): ("E1", "vagas remanescentes; 2.719 vagas, sem suplentes analisados"),
    (A, 5, 2026): ("E1", ""),
    (A, 1, 2025): ("E1", "curso x polo, com realocação de polo"),
    (A, 69, 2026): ("E1b", "edital de referência"),
    (A, 76, 2026): ("E1b", "cadastro por polo, sem número de vagas"),
    (A, 28, 2026): ("E2", "edital de referência"),
    (A, 149, 2024): ("E2", "mesmo curso do 28/2026, dois anos antes"),
    (A, 35, 2026): ("E2", "sem polos"),
    (A, 57, 2026): ("E2", "unificado, dois cursos"),
    (A, 102, 2026): ("E2", "unificado, três cursos; reversão entre PPI e PcD antes da ampla"),
    (A, 63, 2022): ("E2", ""),
    (A, 52, 2026): ("E2", "variante: cotas de escola pública e renda em dois níveis, 108 listas"),
    (A, 154, 2025): ("E3", "edital de referência; reserva para professores da SECTI"),
    (A, 56, 2024): ("E3", "reserva para professores da SECTI"),
    (A, 24, 2026): ("E3", "vagas remanescentes, sem reserva"),
    (A, 4, 2026): ("E9", "prova prática de múltipla escolha; único do acervo"),
    (B, 14, 2026): ("B1", "edital de referência"),
    (B, 146, 2025): ("B1", ""),
    (B, 74, 2025): ("B1", ""),
    (B, 59, 2025): ("B1", "barema soma 115"),
    (B, 61, 2026): ("B1", "anexos fora do PDF lido"),
    (B, 67, 2026): ("B1", "com reserva por ordem de convocação"),
    (B, 122, 2022): ("B1", "com reserva por ordem de convocação (21 posições)"),
    (B, 173, 2025): ("B2", ""),
    (B, 94, 2026): ("B2", ""),
    (B, 98, 2026): ("B2", "análise curricular e situação-problema escrita"),
    (B, 114, 2026): ("B3", "edital de referência"),
    (B, 6, 2026): ("B3", "sem reserva de vagas"),
    (T, 89, 2026): ("B2", "edital de referência"),
    (T, 90, 2026): ("B2", ""),
    (T, 140, 2025): ("B2", "dois baremas"),
    (T, 33, 2026): ("B2", ""),
    (T, 161, 2025): ("B2", "barema de 160 pontos"),
    (T, 123, 2022): ("B2", "barema de 130 pontos; tabela de 21 posições"),
    (T, 143, 2025): ("B2", "uma vaga, sem reserva"),
    (O, 47, 2025): ("B4", "edital de referência"),
    (O, 31, 2024): ("B4", ""),
    (O, 1, 2026): ("B4", "só entrevista, sem carta nem recurso"),
    (S, 1, 2026): ("X1", "ordem por renda per capita, sem pontuação"),
    (S, 2, 2026): ("X1", "parecer do Serviço Social"),
    (S, 2, 2024): ("X1", "monitoria: histórico e entrevista, 100 pontos"),
    (I, 55, 2026): ("X3", "propostas de curso e proponentes"),
    (I, 50, 2026): ("X3", "triagem de conformidade, sem ordem"),
    (I, 93, 2026): ("X2", ""),
    (I, 133, 2023): ("X4", ""),
    (I, 44, 2025): ("B1", "coordenador de curso"),
    (I, 36, 2026): ("B1", "coordenador, Pronatec"),
    (I, 45, 2026): ("B2", "professor formador, por disciplina"),
}

REFERENCIAS = {
    (A, 58, 2026): "ingresso-por-sorteio-sem-reserva",
    (A, 69, 2026): "chamada-publica-por-sorteio",
    (A, 28, 2026): "ingresso-por-sorteio-com-reserva",
    (A, 154, 2025): "ingresso-por-titulos-com-reserva",
    (B, 14, 2026): "bolsistas-por-titulos-e-entrevista",
    (T, 89, 2026): "cadastro-de-reserva-por-titulos-com-reserva-de-vagas",
    (B, 114, 2026): "cadastro-de-reserva-com-prova-didatica",
    (O, 47, 2025): "bolsista-por-carta-e-entrevista",
}


def familia_pelos_termos(linha, termos):
    tipo = linha["tipo_de_processo"]
    if tipo == "auxilio_estudantil":
        return "X1"
    if tipo == "eleicao":
        return "X2"
    if tipo == "selecao_de_propostas":
        return "X3"
    if tipo == "composicao_de_banca":
        return "X4"
    sorteio = termos["sorteio"] >= 3
    titulos = termos["barema"] + termos["analise_de_titulos"] >= 2
    reserva = termos["heteroidentificacao"] >= 1 or termos["pcd"] >= 2 or termos["ppi"] >= 2
    entrevista = termos["entrevista"] >= 3
    if linha["area_do_portal"] == "alunos":
        if sorteio and reserva:
            return "E2"
        if sorteio:
            return "E1b" if "chamada p" in linha["titulo"].lower() else "E1"
        return "E3" if titulos else "E9"
    if titulos and termos["prova_didatica"] >= 2:
        return "B3"
    if titulos and reserva:
        return "B2"
    if titulos:
        return "B1" if entrevista else "B2"
    if entrevista or termos["carta_ou_projeto"] >= 2:
        return "B4"
    return "?"


def familia_pelo_titulo(linha):
    tipo = linha["tipo_de_processo"]
    por_tipo = {
        "auxilio_estudantil": "X1",
        "eleicao": "X2",
        "selecao_de_propostas": "X3",
        "composicao_de_banca": "X4",
    }
    return por_tipo.get(tipo, "?")


def consolidar():
    acervo = json.loads((PASTA / "inventario" / "acervo.json").read_text(encoding="utf-8"))
    perfis = json.loads((PASTA / "inventario" / "perfil-dos-editais.json").read_text(encoding="utf-8"))
    linhas = []
    for linha in acervo:
        chave = (linha["area_do_portal"], linha["numero"], linha["ano"])
        perfil = perfis.get(str(linha["id_no_portal"]), {})
        qualidade = perfil.get("qualidade") or perfil.get("disponibilidade", "sem_link_de_edital")
        if chave in FAMILIA_LIDA:
            familia, nota = FAMILIA_LIDA[chave]
            por = "leitura"
        elif qualidade == "texto":
            familia, nota, por = familia_pelos_termos(linha, perfil["termos"]), "", "termos"
        else:
            familia, nota, por = familia_pelo_titulo(linha), "", "titulo"
        if chave in REFERENCIAS:
            situacao = f"extraído e verificado; modelo «{REFERENCIAS[chave]}»"
        elif por == "leitura":
            situacao = "lido para a matriz comparativa; não extraído"
        elif qualidade == "texto":
            situacao = "perfil de termos; não lido"
        elif qualidade == "digitalizado":
            situacao = "PDF de imagem; não lido"
        else:
            situacao = "documento não obtido"
        linhas.append(
            {
                # A lista de documentos de cada publicação está em `publicacoes-do-portal.json`;
                # aqui fica a contagem por espécie.
                **{k: v for k, v in linha.items() if k != "documentos"},
                "qualidade_do_documento": qualidade,
                "paginas": perfil.get("paginas"),
                "sha256_do_edital": perfil.get("sha256"),
                "termos": perfil.get("termos"),
                "familia": familia,
                "familia_nome": FAMILIAS[familia],
                "familia_por": por,
                "observacao": nota,
                "situacao_da_extracao": situacao,
            }
        )
    return linhas


def escrever(linhas):
    destino = PASTA / "inventario"
    (destino / "inventario.json").write_text(
        json.dumps(linhas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    colunas = [
        "ano",
        "numero",
        "titulo",
        "area_do_portal",
        "tipo_de_processo",
        "familia",
        "familia_por",
        "qualidade_do_documento",
        "paginas",
        "situacao_da_extracao",
        "observacao",
        "publicado_em",
        "url_da_publicacao",
        "url_do_edital",
        "sha256_do_edital",
        "documentos_da_publicacao",
    ]
    ordem = sorted(linhas, key=lambda l: (-(l["ano"] or 0), -(l["numero"] or 0), l["area_do_portal"]))
    with (destino / "inventario.csv").open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(colunas)
        for linha in ordem:
            contagem = "; ".join(f"{k}={v}" for k, v in linha["contagem_de_documentos"].items())
            escritor.writerow(
                [linha.get(c, "") if c != "documentos_da_publicacao" else contagem for c in colunas]
            )


def matriz():
    leituras = json.loads((PASTA / "matriz" / "leituras.json").read_text(encoding="utf-8"))
    colunas = [
        "edital",
        "objeto",
        "tipo_de_selecionado",
        "perfis",
        "eixo_dos_perfis",
        "vagas",
        "so_cadastro_de_reserva",
        "forma_de_selecao",
        "etapas",
        "barema",
        "reserva_de_vagas",
        "forma_da_reserva",
        "heteroidentificacao",
        "desempate",
        "recursos",
        "validade",
        "eventos_do_cronograma",
        "horas_no_cronograma",
    ]
    with (PASTA / "matriz" / "matriz-comparativa.csv").open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(colunas)
        for ficha in leituras:
            perfis = ficha.get("perfis") or {}
            acoes = ficha.get("acoes_afirmativas") or {}
            barema = ficha.get("barema") or {}
            cronograma = ficha.get("cronograma") or {}
            etapas = "; ".join(
                f"{e.get('nome', '')} ({e.get('forma') or '?'}"
                + (", eliminatória" if e.get("eliminatoria") else "")
                + (", classificatória" if e.get("classificatoria") else "")
                + (f", máx. {e['nota_maxima']}" if e.get("nota_maxima") else "")
                + ")"
                for e in ficha.get("etapas") or []
            )
            escritor.writerow(
                [
                    ficha.get("edital"),
                    ficha.get("objeto"),
                    ficha.get("tipo_de_selecionado"),
                    perfis.get("quantos"),
                    perfis.get("eixo"),
                    perfis.get("vagas_imediatas_total"),
                    perfis.get("so_cadastro_de_reserva"),
                    ficha.get("forma_de_selecao"),
                    etapas,
                    f"{barema.get('criterios')} critérios, total {barema.get('total')}"
                    if barema.get("tem")
                    else "não há",
                    "; ".join(acoes.get("listas") or []) if acoes.get("tem") else "não há",
                    acoes.get("forma_da_reserva"),
                    (ficha.get("heteroidentificacao") or {}).get("como")
                    if (ficha.get("heteroidentificacao") or {}).get("tem")
                    else "não há",
                    "; ".join(str(d) for d in ficha.get("desempate") or []),
                    "; ".join((ficha.get("recursos") or {}).get("fases_que_admitem") or []),
                    ficha.get("validade"),
                    cronograma.get("eventos"),
                    cronograma.get("horas_declaradas"),
                ]
            )
    return len(leituras)


if __name__ == "__main__":
    linhas = consolidar()
    escrever(linhas)
    lidas = matriz()
    print(f"{len(linhas)} publicações no inventário; {lidas} fichas na matriz")
    por_familia = Counter((l["familia"], l["familia_por"]) for l in linhas)
    for familia, nome in FAMILIAS.items():
        partes = {por: por_familia.get((familia, por), 0) for por in ("leitura", "termos", "titulo")}
        total = sum(partes.values())
        if total:
            print(
                f"  {familia:4s} {total:4d}  (lidos {partes['leitura']}, por termos "
                f"{partes['termos']}, por título {partes['titulo']})  {nome}"
            )
    print(dict(Counter(l["qualidade_do_documento"] for l in linhas)))
    print("por ano:", dict(sorted(Counter(l["ano"] or 0 for l in linhas).items())))
    print("por área:", dict(Counter(l["area_do_portal"] for l in linhas)))
