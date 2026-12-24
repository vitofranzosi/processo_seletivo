"""As duas saídas do diagnóstico: a que uma pessoa lê e a que um programa lê (222, FR-12457).

O contrato está em `specs/222-diagnostico-do-ambiente/contracts/saidas.md`. As duas dizem a mesma
coisa; a legível ordena para quem vai agir — o que está em falha primeiro — e só mostra "o que
depende disso" e "o que fazer" onde há o que fazer.

**Nada aqui calcula**: o veredito e as capacidades chegam prontos da consolidação (FR-12452).
"""

import json
import textwrap
from datetime import datetime

from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.domain import nomes

LARGURA = 78
RECUO = " " * 17

# Dentro do grupo: primeiro o que pede ação, depois o que não tem evidência, depois o resto.
_ORDEM = {
    nomes.FALHA: 0,
    nomes.NAO_VERIFICADO: 1,
    nomes.NAO_CONFIGURADO: 1,
    nomes.ATENCAO: 2,
    nomes.OPERACIONAL: 3,
    nomes.NAO_SE_APLICA: 4,
}
_SEM_ACAO = (nomes.OPERACIONAL, nomes.NAO_SE_APLICA)
# A página e o relatório da 223 apresentam as verificações na mesma ordem e com o mesmo critério do
# "o que fazer": leem daqui, para a tela e o terminal serem a mesma leitura.
ORDEM_DA_APRESENTACAO = _ORDEM
SEM_ACAO = _SEM_ACAO

AVISO_DO_PROCESSO = (
    "A configuração lida é a deste processo. Os processos da aplicação que já estavam no ar "
    "podem ter lido outra: confira que o serviço subiu depois da última mudança do arquivo de "
    "ambiente."
)
AVISO_FORA_DE_PRODUCAO = (
    "Este ambiente não é de produção: o veredito não vale como prontidão de produção."
)
TITULO_DA_INFRAESTRUTURA = (
    "INFRAESTRUTURA — fornecido pela infraestrutura, e não verificado pelo GPS"
)


def estruturada(dados) -> str:
    """A mesma informação, para outro programa (FR-12458)."""
    return json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=False)


def _quebrar(texto, *, primeiro, demais=RECUO):
    return textwrap.fill(
        texto,
        width=LARGURA,
        initial_indent=primeiro,
        subsequent_indent=demais,
        break_long_words=False,
        break_on_hyphens=False,
    )


def _quando(iso):
    return timezone.localtime(datetime.fromisoformat(iso)).strftime("%d/%m/%Y %H:%M:%S %Z")


def _versao(versao):
    if not versao or not versao.get("commit"):
        return "versão não identificada"
    texto = f"versão {versao['commit']}"
    if versao.get("construida_em"):
        texto += f", construída em {versao['construida_em']}"
    return texto


def _resumo_do_veredito(dados):
    """A frase sob o veredito: o que pesou, por criticidade e situação — nunca a contagem do bom."""
    por_codigo = {v["codigo"]: v for v in dados["verificacoes"]}
    partes = {}
    for codigo in dados.get("pesam", []):
        verificacao = por_codigo.get(codigo)
        if verificacao is None:
            continue
        chave = (verificacao["criticidade"], verificacao["situacao"])
        partes[chave] = partes.get(chave, 0) + 1
    frases = []
    for (criticidade, situacao), quantidade in partes.items():
        critica = " crítica" if criticidade == nomes.CRITICA else ""
        plural = "s" if quantidade > 1 else ""
        rotulo = {
            nomes.FALHA: "em falha",
            nomes.ATENCAO: "em atenção",
            nomes.NAO_VERIFICADO: f"não verificada{plural}",
            nomes.NAO_CONFIGURADO: f"não configurada{plural}",
        }[situacao]
        frases.append(
            f"{quantidade} {'verificações' if quantidade > 1 else 'verificação'}"
            f"{critica + plural if critica else ''} {rotulo}"
        )
    return " · ".join(frases)


def _linhas_da_verificacao(verificacao):
    etiqueta = f"[{nomes.ROTULO_DA_SITUACAO[verificacao['situacao']]}]"
    nome = verificacao["nome"]
    if verificacao["criticidade"] == nomes.CRITICA:
        nome += " (crítica)"
    linhas = [f"  {etiqueta:<17}{nome}" if len(etiqueta) < 17 else f"  {etiqueta} {nome}"]
    linhas.append(_quebrar(verificacao["evidencia"], primeiro=RECUO + "  ", demais=RECUO + "  "))
    if verificacao["situacao"] not in _SEM_ACAO:
        responsavel = catalogo.ROTULO_DO_RESPONSAVEL.get(verificacao["responsavel"], "")
        linhas.append(
            _quebrar(
                f"O que depende disso: {verificacao['depende']}",
                primeiro=RECUO + "  ",
                demais=RECUO + "  ",
            )
        )
        fazer = f"O que fazer: {verificacao['o_que_fazer']}"
        if responsavel:
            fazer += f" Quem responde: {responsavel}."
        linhas.append(_quebrar(fazer, primeiro=RECUO + "  ", demais=RECUO + "  "))
    return linhas


def legivel(dados) -> str:
    """A saída para quem implanta, na ordem fixa do contrato (FR-12457, FR-12460)."""
    execucao = dados.get("execucao")
    linhas = []
    if execucao:
        conjunto = "completa" if execucao["conjunto"] == nomes.COMPLETA else "contínua"
        linhas.append(f"Diagnóstico do ambiente — verificação {conjunto}")
    else:
        linhas.append("Diagnóstico do ambiente — o que já foi verificado")
    nome_do_ambiente = "produção" if dados["ambiente"] == nomes.PRODUCAO else "desenvolvimento"
    linhas.append(f"Ambiente: {nome_do_ambiente} · {_versao(dados.get('versao'))}")
    if execucao:
        linhas.append(
            f"Executado em {_quando(execucao['iniciada_em'])}, em "
            f"{execucao['duracao_ms'] / 1000:.1f} s, por este processo."
        )
    linhas.append(_quebrar(AVISO_DO_PROCESSO, primeiro="", demais=""))
    if dados["ambiente"] != nomes.PRODUCAO:
        linhas.append(_quebrar(AVISO_FORA_DE_PRODUCAO, primeiro="", demais=""))

    linhas += ["", f"VEREDITO: {nomes.ROTULO_DO_VEREDITO[dados['veredito']].upper()}"]
    resumo = _resumo_do_veredito(dados)
    if resumo:
        linhas.append(f"  {resumo}")

    linhas += ["", "CAPACIDADES"]
    for capacidade in dados["capacidades"]:
        rotulo = nomes.ROTULO_DA_CAPACIDADE[capacidade["situacao"]]
        if capacidade["situacao"] in (
            nomes.CAPACIDADE_COMPROMETIDA,
            nomes.CAPACIDADE_NAO_COMPROVADA,
        ):
            rotulo = rotulo.upper()
        linhas.append(f"  {capacidade['nome']:<35}{rotulo}")
    # FR-12451: a declaração acompanha toda apresentação das capacidades.
    linhas.append(_quebrar(catalogo.DECLARACAO_DAS_CAPACIDADES, primeiro="  ", demais="  "))

    for grupo in catalogo.GRUPOS:
        do_grupo = [v for v in dados["verificacoes"] if v["grupo"] == grupo]
        if not do_grupo:
            continue
        titulo = TITULO_DA_INFRAESTRUTURA if grupo == catalogo.G_INFRA else grupo.upper()
        linhas += ["", titulo]
        for verificacao in sorted(do_grupo, key=lambda v: _ORDEM[v["situacao"]]):
            linhas += _linhas_da_verificacao(verificacao)
    return "\n".join(linhas) + "\n"
