"""Da extração histórica ao arquivo-modelo: o mesmo contrato, pronto para ser ponto de partida.

Uso:  python3 transformar.py            (gera todos os arquivos de `modelos/`)

**Dois artefatos, uma regra de passagem.** A extração (`extracoes/edital-NNN-AAAA.json`) é o edital
como ele é: datas vencidas, erros de digitação, número e ano. O arquivo-modelo
(`modelos/<modelo>.json`) é a mesma configuração, no mesmo contrato `gps.edital.configuracao/1`,
com o que impediria o reuso retirado — e nada acrescentado.

**O que a passagem faz, e só isto:**

1. *Identificação neutra.* Número e ano ficam `ausente`; o título é o nome do modelo. O GPS só usa
   a identificação para conferir, e nunca muda a do Edital de destino.
2. *Calendário de referência.* Todas as datas andam o mesmo número inteiro de semanas (múltiplo de
   52), até o cronograma cair depois de `REFERENCIA_MINIMA`. Os dias da semana e os intervalos do
   edital de origem se conservam; as datas absolutas são de referência, e **todas** se reveem.
3. *Datas que a fonte errou*, quando a receita as nomeia, são corrigidas antes do deslocamento — a
   extração continua guardando o erro, e a receita diz qual foi a correção.
4. *Eventos que não importariam* (instante incerto na fonte) saem, nomeados pela receita.
5. *Caráter de Etapa que o GPS não publica*, quando a receita o nomeia: o edital chama de
   "eliminatória" a Etapa pontuada sem nota mínima, querendo dizer que só segue quem o corte
   convoca. No GPS essa eliminação é o corte do marco, e a Etapa eliminatória sem nota mínima
   impede a publicação. O arquivo-modelo leva o caráter que publica; a extração guarda o do edital.
6. *Títulos de capítulo do original* ("5. DA INSCRIÇÃO", sozinhos na linha e em maiúsculas) saem do
   texto das seções: o GPS imprime o título de cada seção e numera os itens, e a linha repetida é a
   advertência «numeração a conferir» da composição. Nenhuma outra linha é tocada.
7. *Pendências da edição* (divergências de data e de identificação do edital de origem) saem; as que
   orientam a configuração ficam, e entra uma pendência que diz o que este arquivo é.
8. *Proveniência.* `fonte` continua apontando o PDF de origem, com o resumo dele; cada objeto
   conserva a página e o trecho; `extensoes.biblioteca_de_modelos` registra o modelo, a versão, a
   extração de origem com o resumo dela e as regras aplicadas.

**O que ela não faz.** Não renomeia Perfil, não troca vaga, não reescreve seção, não decide hora:
texto, vagas, cursos, polos e contatos continuam os do edital de referência, e são o que a
biblioteca do GPS lista como "itens a revisar" na aplicação. Hora ausente continua ausente — é
decisão de quem importa (183, D-006).
"""

import copy
import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path

from catalogo import MODELOS, VERSAO_DA_BIBLIOTECA

PASTA = Path(__file__).resolve().parents[1]
REFERENCIA_MINIMA = date(2027, 2, 1)
SEMANAS_POR_PASSO = 52


# "5. DA INSCRIÇÃO", "11 DO CURSO DE FORMAÇÃO – MEDIAÇÃO PEDAGÓGICA": número de capítulo e nenhuma
# letra minúscula. Um item normativo ("5.1 Para realizar a inscrição…") tem minúsculas e fica.
TITULO_DE_CAPITULO = re.compile(r"^\s*\d{1,2}\.?\s+[^a-zà-ÿ]{4,140}$")


def _sem_titulos_de_capitulo(texto):
    linhas, retiradas = [], []
    for linha in texto.split("\n"):
        if TITULO_DE_CAPITULO.match(linha) and sum(c.isalpha() for c in linha) >= 4:
            retiradas.append(linha.strip())
        else:
            linhas.append(linha)
    return "\n".join(linhas).strip(), retiradas


def _instantes(evento):
    for papel in ("inicio", "fim"):
        valor = evento.get(papel)
        if isinstance(valor, dict) and "data" in valor:
            yield papel, valor


def _corrigir_datas(cronograma, correcoes):
    aplicadas = []
    por_ref = {evento["ref"]: evento for evento in cronograma}
    for alvo, nova in (correcoes or {}).items():
        ref, papel = alvo.rsplit(".", 1)
        instante = por_ref[ref][papel]
        aplicadas.append({"evento": ref, "papel": papel, "de": instante["data"], "para": nova})
        instante["data"] = nova
    return aplicadas


def _semanas_de_deslocamento(cronograma):
    datas = [date.fromisoformat(i["data"]) for e in cronograma for _, i in _instantes(e)]
    if not datas:
        return 0
    semanas = 0
    while min(datas) + timedelta(weeks=semanas) < REFERENCIA_MINIMA:
        semanas += SEMANAS_POR_PASSO
    return semanas


def _refs_do_documento(documento):
    refs = set()

    def andar(no):
        if isinstance(no, dict):
            if isinstance(no.get("ref"), str):
                refs.add(no["ref"])
            for valor in no.values():
                andar(valor)
        elif isinstance(no, list):
            for item in no:
                andar(item)

    andar({k: v for k, v in documento.items() if k != "pendencias"})
    return refs


def transformar(modelo):
    caminho = PASTA / modelo["extracao"]
    bruto = caminho.read_bytes()
    extracao = json.loads(bruto)
    receita = modelo.get("transformacao") or {}
    saida = copy.deepcopy(extracao)
    edital = f"{extracao['identificacao']['numero']}/{extracao['identificacao']['ano']}"

    saida["identificacao"] = {
        "numero": {"estado": "ausente"},
        "ano": {"estado": "ausente"},
        "titulo": modelo["nome"],
        "origem": extracao["identificacao"]["origem"],
    }
    saida.pop("contagens", None)

    removidos = set(receita.get("remover_eventos") or [])
    cronograma = [e for e in saida.get("cronograma") or [] if e["ref"] not in removidos]
    correcoes = _corrigir_datas(cronograma, receita.get("corrigir_datas"))
    semanas = _semanas_de_deslocamento(cronograma)
    for evento in cronograma:
        for _, instante in _instantes(evento):
            nova = date.fromisoformat(instante["data"]) + timedelta(weeks=semanas)
            instante["data"] = nova.isoformat()
    saida["cronograma"] = cronograma
    ajustes = []
    for etapa in saida.get("etapas") or []:
        if etapa.get("evento") in removidos:
            etapa.pop("evento")
        for campo, valor in (receita.get("ajustar_etapas") or {}).get(etapa["ref"], {}).items():
            ajustes.append({"etapa": etapa["ref"], "campo": campo, "de": etapa[campo], "para": valor})
            etapa[campo] = valor

    titulos_retirados = []
    secoes = []
    for secao in saida.get("secoes") or []:
        texto, retiradas = _sem_titulos_de_capitulo(secao["texto"])
        titulos_retirados += retiradas
        if texto:
            secoes.append({**secao, "texto": texto})
    saida["secoes"] = secoes

    refs = _refs_do_documento(saida)
    pendencias = []
    for pendencia in saida.get("pendencias") or []:
        da_edicao = pendencia["tipo"] == "divergencia_na_fonte" and pendencia["assunto"] in (
            "cronograma",
            "identificacao",
        )
        if da_edicao:
            continue
        if pendencia.get("refs"):
            pendencia["refs"] = [ref for ref in pendencia["refs"] if ref in refs]
            if not pendencia["refs"]:
                pendencia.pop("refs")
        pendencias.append(pendencia)
    pendencias.insert(
        0,
        {
            "tipo": "ambiguidade",
            "assunto": "outro",
            "texto": (
                f"ARQUIVO-MODELO «{modelo['nome']}», derivado do Edital {edital} do Cefor/Ifes. "
                f"As datas são de referência: as do edital de origem, deslocadas {semanas} semanas. "
                "Vagas, cursos, polos, funções, valores, contatos, normas citadas e o texto das "
                "seções são os do edital de origem. Reveja todos antes de submeter."
            )[:1000],
            "origem": extracao["identificacao"]["origem"],
        },
    )
    saida["pendencias"] = pendencias

    saida["produzido_por"] = {
        "ferramenta": "Biblioteca de modelos do GPS: transformar.py sobre a extração da skill",
        "versao": VERSAO_DA_BIBLIOTECA,
        "em": "2026-12-16",
    }
    observacao = f"Arquivo-modelo. Fonte: o Edital {edital} (o PDF e as páginas das origens são os dele). " + (
        extracao["fonte"].get("observacao") or ""
    )
    saida["fonte"] = {**extracao["fonte"], "observacao": observacao[:1000]}
    saida["extensoes"] = {
        "biblioteca_de_modelos": {
            "modelo": modelo["slug"],
            "nome": modelo["nome"],
            "versao": VERSAO_DA_BIBLIOTECA,
            "familia": modelo["familia"],
            "edital_de_referencia": edital,
            "extracao": modelo["extracao"],
            "sha256_da_extracao": hashlib.sha256(bruto).hexdigest(),
            "semanas_de_deslocamento": semanas,
            "datas_corrigidas": correcoes,
            "eventos_retirados": sorted(removidos),
            "etapas_ajustadas": ajustes,
            "titulos_de_capitulo_retirados": titulos_retirados,
        }
    }
    return saida


def gravar(modelo):
    saida = transformar(modelo)
    destino = PASTA / "modelos" / f"{modelo['slug']}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return destino, saida["extensoes"]["biblioteca_de_modelos"]


if __name__ == "__main__":
    for modelo in MODELOS:
        destino, marca = gravar(modelo)
        print(
            f"{destino.name}: +{marca['semanas_de_deslocamento']} semanas, "
            f"{len(marca['datas_corrigidas'])} data(s) corrigida(s), "
            f"{len(marca['eventos_retirados'])} evento(s) retirado(s), "
            f"{len(marca['titulos_de_capitulo_retirados'])} título(s) de capítulo retirado(s)"
        )
