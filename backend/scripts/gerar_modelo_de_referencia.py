"""Gera a versão de um modelo de referência do GPS a partir do estudo de 16/12 (201, T042).

**Roteiro de desenvolvimento, e só de desenvolvimento.** Recusa ambiente de produção e exige
`REFERENCIA_BANCO` igual ao banco conectado, como os roteiros de 16/12. **Não submete nem publica**
(FR-10439): o modelo de referência é conteúdo canônico, e não Edital publicado em ambiente nenhum.

Uso, a partir de `backend/`, num banco descartável já preparado (`make preparar DB_NAME=…` e
`../doc/biblioteca-de-modelos-2026-12-16/scripts/preparar_banco.py`, que registra a Unidade de
teste):

    REFERENCIA_BANCO=ps_x BIBLIOTECA_BANCO=ps_x DB_NAME=ps_x DB_RUNTIME_USER=<superusuário> \\
      uv run python scripts/gerar_modelo_de_referencia.py <chave> [--reescrever ARQ] [--exportar]
      [--previa PASTA]

Os quatro passos, cada um pelo comando que a tela chama:

1. **compor** (sem opção, ou na primeira chamada): cria Processo e Edital da Unidade de teste,
   importa o arquivo-modelo de `doc/biblioteca-de-modelos-2026-12-16/modelos/<chave>.json` com as
   respostas do catálogo de 16/12 e completa a Classificação pelo `replace_draft` — os passos 2 e 3
   de `construir_biblioteca.py`. O método do sorteio entra **sem a extração**: ela é de cada
   certame (FR-10407), e o modelo não a traz;
2. **`--reescrever ARQ`**: aplica ao rascunho a reescrita do texto — o que só valia para o Cefor e
   as remissões ao Anexo I —, pelo mesmo `replace_draft` da tela Conteúdo. `ARQ` é uma lista JSON de
   `{"elemento", "de", "para"}`, com o caminho do conteúdo canônico (`sections/key=…/content`); cada
   `de` tem de aparecer **uma vez** no elemento, para que a troca não alcance o que não devia. Uma
   entrada `{"elemento": "schedule/order=N/startAt", "dias": D}` move o instante D dias corridos
   sobre a hora de parede — a resposta da revisão que muda uma distância do Cronograma (C-2) —, uma
   entrada `{"quadro": "<code do Perfil>", "de": {...}, "para": {...}}` troca as vagas do quadro
   pelo código da Modalidade (`AMPLA` para a ampla) e as do Perfil pela soma, uma entrada
   `{"elemento", "de", "valor"}` troca um valor que não é texto (a reversão do Perfil, por
   exemplo) quando o atual é `de`, e uma marca `"motivo"` diz por quê;
3. **`--exportar`**: grava `processo_seletivo/editais/referencia/modelos/<chave>/v<N>.json` (chaves
   ordenadas, indentação 2) com o `edital_snapshot` do rascunho e os esqueletos de
   `origem_das_secoes`, `trechos`, `anexos_esperados` e `verificacao` — os anexos esperados já com
   os rótulos que a advertência `attachment_cited_without_label` acusa —, e imprime os dois
   resumos. Se o arquivo já existe, **os metadados escritos à mão ficam**: só o conteúdo se regrava,
   e a origem ganha esqueleto para a seção nova;
4. **`--previa PASTA`**: aplica o arquivo exportado a um Edital novo, pelo serviço da aplicação
   (com um catálogo de uma entrada, montado do arquivo), e grava a prévia do documento do derivado
   (PDF e texto) — a evidência que o roteiro da revisão de domínio pede.

**Versão lançada não se regrava**: `--exportar` recusa a versão que já está na `main`. Mudar uma
versão lançada é lançar `v<N+1>`, com `--versao`.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ESTUDO = BACKEND.parent / "doc" / "biblioteca-de-modelos-2026-12-16"
sys.path.insert(0, str(ESTUDO / "scripts"))

import gps  # noqa: E402  (faz o django.setup, como nos roteiros de 16/12)
from catalogo import MODELOS as FICHAS_DE_16_12  # noqa: E402
from composicao import COMPOSICOES, Contexto  # noqa: E402
from construir_biblioteca import decisoes_da_conferencia  # noqa: E402
from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402

from processo_seletivo.editais.domain import referencia  # noqa: E402
from processo_seletivo.editais.importacao import leitura  # noqa: E402
from processo_seletivo.editais.referencia import catalogo  # noqa: E402
from processo_seletivo.processos.models import Edital  # noqa: E402
from processo_seletivo.shared.canonical import canonical_sha256  # noqa: E402

DESTINO = BACKEND / "processo_seletivo" / "editais" / "referencia" / "modelos"
CORRELACAO = "201-gerar-modelo-de-referencia"
# A extração é de cada certame (FR-10407): sai do método antes de o rascunho ser gravado.
CAMPOS_DA_EXTRACAO = ("occurrence", "occurrenceAt")


def exigir_banco_de_desenvolvimento():
    nome = connection.settings_dict["NAME"]
    if getattr(settings, "AMBIENTE_DE_PRODUCAO", False):
        raise SystemExit("Recusado: este roteiro não roda em ambiente de produção.")
    if os.environ.get("REFERENCIA_BANCO", "") != nome:
        raise SystemExit(f"Recusado: declare REFERENCIA_BANCO={nome} para confirmar o banco.")
    return nome


def ficha(chave):
    achada = next((f for f in FICHAS_DE_16_12 if f["slug"] == chave), None)
    if achada is None:
        raise SystemExit(f"O catálogo de 16/12 não tem o modelo «{chave}».")
    return achada


def codigo_do_processo(chave):
    return f"REFERENCIA-{chave}"[:60].upper()


def rascunho_da_chave(chave):
    """O rascunho deste modelo no banco, ou `None` — o roteiro o reencontra pelo código."""
    return (
        Edital.objects.filter(processo__institutional_code=codigo_do_processo(chave))
        .order_by("created_at")
        .first()
    )


def _sem_extracao(metodo):
    if isinstance(metodo, dict):
        for campo in CAMPOS_DA_EXTRACAO:
            metodo.pop(campo, None)
    return metodo


def importar(edital, conteudo, decisoes, nome_do_arquivo):
    """A importação oficial (183), pelo Elaborador da Unidade do Edital — a de teste."""
    from processo_seletivo.editais.application.importacao import importar_configuracao

    edital.refresh_from_db()
    return importar_configuracao(
        actor=gps.ator(gps.ELABORACAO, unidade=edital.institution_scope),
        edital_id=edital.id,
        expected_revision=edital.revision,
        conteudo=conteudo,
        decisoes=decisoes,
        nome_do_arquivo=nome_do_arquivo,
        idempotency_key=gps.chave("referencia-importar", edital.id),
        correlation_id=CORRELACAO,
    )


def compor(chave):
    if rascunho_da_chave(chave) is not None:
        print(f"= {chave}: o rascunho já existe neste banco; siga com --reescrever ou --exportar")
        return rascunho_da_chave(chave)
    modelo = ficha(chave)
    arquivo = ESTUDO / "modelos" / f"{chave}.json"
    conteudo = arquivo.read_bytes()
    documento = leitura.ler(conteudo, limite_bytes=1024 * 1024, profundidade=32)
    decisoes = decisoes_da_conferencia(documento, modelo["decisoes"])
    titulo = f"Rascunho do modelo de referência «{modelo['nome']}»"
    edital = gps.criar_edital(
        codigo=codigo_do_processo(chave),
        numero=modelo["base"]["numero"],
        ano=date.today().year + 1,
        titulo=titulo,
        descricao=(
            "Rascunho de desenvolvimento do modelo de referência do GPS (201). Não se submete nem "
            "se publica."
        ),
        unidade=gps.UNIDADE_DE_TESTE,
    )
    edital, preparo = importar(edital, conteudo, decisoes, arquivo.name)
    payload = COMPOSICOES[modelo["composicao"]](
        gps.rascunho_atual(edital),
        # O número do concurso não importa: a extração sai antes da gravação.
        Contexto(preparo.traducao.mapa, lambda dia: 0),
    )
    _sem_extracao(payload.get("drawMethod"))
    for perfil in payload["profiles"]:
        for marco in perfil.get("classificationMilestones") or []:
            _sem_extracao(marco.get("drawMethod"))
    gps.gravar_rascunho(edital, payload, area="Modelo de referência do GPS")
    print(f"+ {chave}: rascunho composto no Edital {edital.id}")
    return edital


def _alvo(payload, elemento):
    """O objeto que guarda o campo do `elemento`, e o nome do campo, no payload do rascunho."""
    *caminho, campo = elemento.split("/")
    dono = referencia.resolver(payload, "/".join(caminho)) if caminho else payload
    if not isinstance(dono, dict) or campo not in dono:
        raise SystemExit(f"Reescrita: o rascunho não tem {elemento}")
    return dono, campo


def _trocar_quadro(payload, troca):
    """As vagas do quadro de um Perfil, linha a linha, e as do Perfil pela soma. `0` se já feita."""
    perfil = referencia.resolver(payload, f"profiles/code={troca['quadro']}")
    codigos = {str(m["id"]): m["code"] for m in perfil["competitionModalities"]}
    linhas = {
        codigos.get(str(linha["modalityId"]), "AMPLA") if linha["modalityId"] else "AMPLA": linha
        for linha in perfil["vacancyTable"]
    }
    atual = {codigo: linha["immediateVacancies"] for codigo, linha in linhas.items()}
    if atual == troca["para"]:
        return 0
    if atual != troca["de"]:
        raise SystemExit(f"Quadro de {troca['quadro']}: é {atual}, e a troca espera {troca['de']}")
    for codigo, vagas in troca["para"].items():
        linhas[codigo]["immediateVacancies"] = vagas
    perfil["immediateVacancies"] = sum(troca["para"].values())
    return 1


def reescrever(chave, arquivo):
    edital = rascunho_da_chave(chave)
    if edital is None:
        raise SystemExit("Componha o rascunho antes de reescrever.")
    trocas = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    payload = gps.rascunho_atual(edital)
    feitas = 0
    feito = gps.conteudo_atual(edital)
    for troca in trocas:
        if "quadro" in troca:
            feitas += _trocar_quadro(payload, troca)
            continue
        dono, campo = _alvo(payload, troca["elemento"])
        if "valor" in troca:
            if dono[campo] == troca["valor"]:
                continue  # já trocado numa chamada anterior
            if dono[campo] != troca.get("de"):
                raise SystemExit(
                    f"Troca de valor: {troca['elemento']} é {dono[campo]!r}, e a troca espera "
                    f"{troca.get('de')!r}"
                )
            dono[campo] = troca["valor"]
            feitas += 1
            continue
        if "dias" in troca:
            # A troca de data se mede contra o rascunho gravado, para que a segunda chamada não
            # mova de novo: o instante esperado depois da troca é o do arquivo de 16/12 mais D dias.
            original = referencia.resolver(feito, troca["elemento"])
            if str(original) != str(troca.get("de")):
                continue  # já movido numa chamada anterior
            # O rascunho recebe o instante como `datetime`, como a tela o entrega a `replace_draft`.
            dono[campo] = datetime.fromisoformat(referencia._mover(original, troca["dias"]))
            feitas += 1
            continue
        texto = str(dono[campo] or "")
        vezes = texto.count(troca["de"])
        if vezes == 0 and troca["para"] in texto:
            continue  # já reescrito numa chamada anterior
        if vezes != 1:
            raise SystemExit(
                f"Reescrita: «{troca['de'][:60]}» aparece {vezes} vez(es) em {troca['elemento']}; "
                "a troca precisa de um trecho que apareça uma vez só"
            )
        dono[campo] = texto.replace(troca["de"], troca["para"])
        feitas += 1
    gps.gravar_rascunho(edital, payload, area="Modelo de referência do GPS — reescrita do texto")
    print(f"~ {chave}: {feitas} reescrita(s) aplicada(s), {len(trocas) - feitas} já estavam")


def _conteudo(edital):
    snapshot = gps.conteudo_atual(edital)
    return {k: v for k, v in snapshot.items() if k not in referencia.CHAVES_DE_IDENTIFICACAO}


def _esqueleto(conteudo, modelo, achados):
    rotulos = sorted(
        {
            rotulo
            for _, texto in referencia.textos_livres(conteudo)
            for rotulo in referencia.rotulos_de_anexo(texto)
        }
    )
    impeditivos = sorted({a.code for a in achados if getattr(a.severity, "name", "") != "WARNING"})
    return {
        "origem_das_secoes": {
            secao["key"]: f"Adaptado do Edital {modelo['referencia']} do Cefor/Ifes"
            for secao in referencia.secoes_redigidas(conteudo)
        },
        "trechos": [],
        "anexos_esperados": [
            {"rotulo": f"ANEXO {rotulo}", "conteudo": "", "por_que_nao_vem": ""}
            for rotulo in rotulos
        ],
        "verificacao": {
            "impedimentos_esperados": impeditivos,
            "perfis": {
                perfil["code"]: {"forma": "", "efeito": "", "clausula": ""}
                for perfil in conteudo.get("profiles") or []
                if perfil.get("classificationMilestones")
            },
        },
    }


def gravar(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(dados, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    caminho.write_text(texto, encoding="utf-8")
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def lancada(chave, numero):
    """A versão está na `main`? É o que a torna lançada: o registro desta branch ainda se edita.

    Enquanto o PR que traz a versão não foi mergeado, o arquivo ainda se regrava — é a revisão de
    domínio que o termina (roteiro, evidência 2). Depois do merge, mudar um byte é versão nova, e a
    suíte o acusa pelo resumo (regra 1).
    """
    caminho = (DESTINO / chave / f"v{numero}.json").relative_to(BACKEND.parent)
    pergunta = subprocess.run(
        ["git", "-C", str(BACKEND), "cat-file", "-e", f"origin/main:{caminho}"],
        capture_output=True,
    )
    return pergunta.returncode == 0


def exportar(chave, numero):
    if lancada(chave, numero):
        raise SystemExit(
            f"Recusado: {chave}, versão {numero}, já foi lançada (está na main). Mudar uma versão "
            f"lançada é lançar v{numero + 1}.json (--versao {numero + 1})."
        )
    edital = rascunho_da_chave(chave)
    if edital is None:
        raise SystemExit("Componha o rascunho antes de exportar.")
    conteudo = _conteudo(edital)
    esqueleto = _esqueleto(conteudo, ficha(chave), gps.achados(edital))
    caminho = DESTINO / chave / f"v{numero}.json"
    if caminho.is_file():
        anterior = json.loads(caminho.read_text(encoding="utf-8"))
        metadados = {chave_: anterior.get(chave_, valor) for chave_, valor in esqueleto.items()}
        origem = metadados["origem_das_secoes"]
        for secao, texto in esqueleto["origem_das_secoes"].items():
            origem.setdefault(secao, texto)
    else:
        metadados = esqueleto
    resumo_do_arquivo = gravar(caminho, {"conteudo": conteudo, **metadados})
    print(f"> {caminho.relative_to(BACKEND)}")
    print(f"resumo_do_conteudo={canonical_sha256(conteudo)}")
    print(f"resumo_do_arquivo={resumo_do_arquivo}")
    print(f"ancora={referencia_da_ancora(conteudo)}")


def referencia_da_ancora(conteudo):
    """O Evento das inscrições: a âncora dos cinco modelos da primeira leva (FR-10442)."""
    periodos = [e for e in conteudo.get("schedule") or [] if e.get("isRegistrationPeriod")]
    if len(periodos) != 1:
        raise SystemExit("O conteúdo não tem um período de inscrições, e a âncora é ele.")
    return periodos[0]["id"]


def previa(chave, numero, pasta, data_ancora):
    """A prévia do documento de um derivado, pelo serviço da aplicação (FR-10458)."""
    from processo_seletivo.editais.application import modelos_de_referencia as servico
    from processo_seletivo.seguranca.domain import Actor

    caminho = DESTINO / chave / f"v{numero}.json"
    bytes_ = caminho.read_bytes()
    arquivo = json.loads(bytes_)
    modelo_de_16_12 = ficha(chave)
    versao = catalogo.VersaoDeReferencia(
        numero=numero,
        lancada_em=date.today(),
        resumo_do_conteudo=canonical_sha256(arquivo["conteudo"]),
        resumo_do_arquivo=hashlib.sha256(bytes_).hexdigest(),
        revisao_de_dominio=None,
    )
    registrado = catalogo.do_pacote().modelo(chave)
    modelo = registrado or catalogo.ModeloDeReferencia(
        chave=chave,
        nome=modelo_de_16_12["nome"],
        finalidade=modelo_de_16_12["finalidade"][:300],
        categoria=modelo_de_16_12["categoria"],
        edital_de_referencia=f"Edital {modelo_de_16_12['referencia']} do Cefor/Ifes",
        limitacoes=(),
        ancora=referencia_da_ancora(arquivo["conteudo"]),
        pergunta_da_ancora="Quando abrem as inscrições?",
        da_ancora="do início das inscrições",
        atual=numero,
    )
    modelo = replace(modelo, versoes=(versao,), atual=numero)
    um_so = catalogo.Catalogo((modelo,), DESTINO)
    catalogo.atual = lambda: um_so

    # **Um derivado novo a cada prévia.** O código do Processo é também a chave de idempotência
    # da criação, e a aplicação se repete pela chave dela: com o mesmo código, a segunda prévia
    # devolvia o derivado da primeira — o arquivo de antes, e não o exportado agora.
    seguinte = Edital.objects.filter(institution_scope=gps.UNIDADE_DE_TESTE).count() + 1
    derivado = gps.criar_edital(
        codigo=f"PREVIA-{seguinte}-{chave}"[:60].upper(),
        numero=str(seguinte),
        ano=data_ancora.year,
        titulo=f"Derivado de prévia do modelo «{modelo.nome}»",
        descricao="Edital de desenvolvimento, para a prévia do documento do derivado (201).",
        unidade=gps.UNIDADE_DE_TESTE,
    )
    servico.aplicar_modelo_de_referencia(
        actor=Actor(gps.ELABORACAO, gps.UNIDADE_DE_TESTE, frozenset({"edital:elaborar"})),
        edital_id=derivado.id,
        chave=chave,
        data_ancora=data_ancora,
        expected_revision=derivado.revision,
        idempotency_key=gps.chave("previa", chave, derivado.id),
        correlation_id=CORRELACAO,
    )
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    pdf = pasta / f"previa-{chave}-v{numero}.pdf"
    pdf.write_bytes(gps.previa_do_documento(derivado))
    texto = pasta / f"previa-{chave}-v{numero}.txt"
    subprocess.run(["pdftotext", "-layout", str(pdf), str(texto)], check=True)
    print(f"> {pdf}\n> {texto}")


def main():
    exigir_banco_de_desenvolvimento()
    partes = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    partes.add_argument("chave")
    partes.add_argument("--reescrever", metavar="ARQ")
    partes.add_argument("--exportar", action="store_true")
    partes.add_argument("--versao", type=int, default=1)
    partes.add_argument("--previa", metavar="PASTA")
    partes.add_argument("--ancora", type=date.fromisoformat, default=date(2027, 6, 1))
    opcoes = partes.parse_args()
    compor(opcoes.chave)
    if opcoes.reescrever:
        reescrever(opcoes.chave, opcoes.reescrever)
    if opcoes.exportar:
        exportar(opcoes.chave, opcoes.versao)
    if opcoes.previa:
        previa(opcoes.chave, opcoes.versao, opcoes.previa, opcoes.ancora)


if __name__ == "__main__":
    main()
