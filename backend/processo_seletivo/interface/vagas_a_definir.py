"""Quem ocuparia cada vaga, antes de a definição ser gravada (277, segunda entrega).

**Nada aqui decide.** A conta é a de `conferir_apuracao`, a mesma que a assinatura cobre e que o
comando refaz sob a trava. Este módulo põe nome nas pessoas dela: quem ocupa, quem teria a vaga e
não a ocupa, quem já conta pela ampla e a fila de suplentes.
"""

from django.core import signing

from processo_seletivo.classificacao.application.corte import regra_do_marco
from processo_seletivo.convocacao.application import selectors as convocacao
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import conteudo_da_conferencia, quem_avanca
from processo_seletivo.interface.agora_na_classificacao import AMPLA
from processo_seletivo.interface.templatetags.interface_extras import contagem
from processo_seletivo.interface.vagas_explicadas import SEM_A_REGRA, a_fila
from processo_seletivo.ocupacao.application import selectors as ocupacao
from processo_seletivo.ocupacao.application.efeitos import efeitos_lidos_por
from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.domain.destinacao import chave, excluidos_por_efeito
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.shared.tempo import ZONA

ORIGEM_SORTEIO = quem_avanca.explicacao_da_ordem.ORIGEM_SORTEIO
#: Por que a pessoa deixou a vaga, pelo desfecho registrado para ela.
SAIDAS = {
    da_convocacao.DESISTENCIA_EXPRESSA: "Desistiu",
    da_convocacao.INDEFERIMENTO: "Foi indeferida depois de chamada",
    da_convocacao.NAO_ATENDIMENTO: "Não atendeu à chamada",
    da_convocacao.RECLASSIFICACAO: "Foi para o fim da fila",
    da_convocacao.INERCIA: "Perdeu a vaga por inércia",
}


# --- Uma lista ------------------------------------------------------------------------------------

#: Os grupos de pessoas que a página mostra, e que a assinatura cobre.
GRUPOS = ("ocupam", "fora", "pela_ampla", "suplentes", "chamados", "presos")
#: Os que levam, junto do nome, por que a pessoa não ocupa.
COM_CAUSA = ("fora", "pela_ampla", "chamados")
SEM_RESULTADO = "Sem resultado em"


def da_lista(edital, conta, *, campo="", rotulo=""):
    """O que a conferência mostra de uma lista, e a assinatura disso mesmo."""
    sequencia = [chave(i) for i in conta.progrediram]
    titulares = [chave(i) for i in conta.titulares]
    pela_ampla = {chave(i) for i in conta.ocupantes_da_ampla} & set(sequencia)
    contexto = convocacao.contexto_do_recorte(
        edital=edital,
        perfil_id=conta.ato.perfil_id,
        marco_id=conta.ato.marco_id,
        lista_id=conta.lista,
    )
    suplentes, chamados, presos = a_fila(contexto, ocupam=conta.ocupantes, titulares=titulares)
    causa = _causas(edital, conta, contexto)
    linhas = _linhas(edital, conta, {*sequencia, *conta.ocupantes, *suplentes, *chamados, *presos})
    # Sem dizer quem avança, a conta não tem de onde tirar quem ocupa: não é falta de ninguém.
    sem_corte = conta.corte is None
    grupos = {
        "ocupam": [q for q in linhas if q in conta.ocupantes],
        "fora": [] if sem_corte else [q for q in titulares if q not in conta.ocupantes],
        "pela_ampla": [q for q in sequencia if q in pela_ampla],
        "suplentes": [] if sem_corte else suplentes,
        "chamados": chamados,
        "presos": presos,
    }
    vagas = conta.efetivas - conta.cede
    sem_resultado = {q for q in sequencia if causa(q).startswith(SEM_RESULTADO)}
    lista = {
        "campo": campo,
        "rotulo": AMPLA if conta.lista is None else rotulo,
        # As de agora, e as que ficam depois de passar as que passam.
        "de_hoje": conta.efetivas,
        "vagas": vagas,
        "ocupadas": conta.ocupadas,
        "a_ocupar": calculo.faltando(
            efetivas=vagas, ocupadas=conta.ocupadas, nao_preenchidas=conta.nao_preenchidas
        ),
        "nao_preenchidas": conta.nao_preenchidas,
        "cede": conta.cede,
        "alem": conta.alem,
        **{
            grupo: [
                # Quem ocupa ou está na fila não tem causa a dizer; o chamado para regularizar tem.
                {**linhas[q], "causa": causa(q) if grupo in COM_CAUSA else ""}
                for q in quem
            ]
            for grupo, quem in grupos.items()
        },
        # Só o titular sem resultado muda quem ocupa; os outros mudam a fila.
        "esperam": sem_resultado & set(titulares),
        "esperam_na_fila": sem_resultado - set(titulares) - pela_ampla,
        "sem_corte": sem_corte,
        "sem_regra": sem_corte and not _regra(conta),
        "do_sorteio": (conta.ato.universo or {}).get("origem") == ORIGEM_SORTEIO,
        "tamanho": conta.ocupadas,
    }
    lista["assinatura"] = _assinar(conta, lista)
    return lista


def _assinar(conta, lista):
    """A assinatura **do que a página mostra**, e dos atos de que isso saiu (FR-18222).

    Feita do mesmo objeto que vai à tela, e não de uma segunda leitura: o que mudasse entre as duas
    seria assinado sem ter sido mostrado.
    """
    return canonical_sha256(
        {
            "recorte": chave(conta.lista) if conta.lista else None,
            "atos": [
                str(ato.id) if ato is not None else None
                for ato in (conta.ato, conta.corte, conta.vigente, conta.versao)
            ],
            "numeros": [
                lista[c] for c in ("de_hoje", "cede", "nao_preenchidas", "ocupadas", "alem")
            ],
            "pessoas": {
                grupo: [[p["inscricao_id"], p["posicao"], p["causa"]] for p in lista[grupo]]
                for grupo in GRUPOS
            },
            "esperam": [sorted(lista["esperam"]), sorted(lista["esperam_na_fila"])],
        }
    )


def _linhas(edital, conta, quem):
    """`{inscrição: linha}` na ordem da classificação; no fim, quem não está nela.

    Quem ocupa por ato posterior pode não ter lugar na classificação de hoje: a conta o inclui, e a
    página não pode gravar com alguém que ela não nomeia.
    """
    linhas = {
        chave(linha["inscricao_id"]): linha
        for linha in quem_avanca.linhas_do_ato(conta.ato, quem)[0]
    }
    sem_lugar = quem - set(linhas)
    if sem_lugar:
        for pessoa in Inscricao.objects.filter(edital=edital, pk__in=sem_lugar).order_by(
            "protocolo"
        ):
            linhas[chave(pessoa.pk)] = {
                "inscricao_id": str(pessoa.pk),
                "nome": pessoa.nome,
                "protocolo": pessoa.protocolo,
                "posicao": None,
                "pontuacao": None,
            }
    return linhas


def _regra(conta):
    return regra_do_marco(
        conta.versao.content, perfil_id=conta.ato.perfil_id, marco_id=conta.ato.marco_id
    )


def _causas(edital, conta, contexto):
    """`inscrição → por que não ocupa`, pelo que está registrado."""
    etapas = {
        str(etapa.get("id")): etapa.get("name") or ""
        for etapa in conta.versao.content.get("stages") or []
    }
    habilitadas = {chave(i) for i in conta.habilitadas}
    sairam = excluidos_por_efeito(efeitos_lidos_por(conta.efeitos))
    fora = {
        str(etapa): {chave(i) for i in pessoas}
        for etapa, pessoas in ocupacao.fora_das_vagas_por_etapa(
            edital=edital, corte=conta.corte
        ).items()
    }
    desfechos = _desfechos(contexto) if sairam else {}
    governada = str(conta.etapa or "")

    def causa(quem):
        if quem in sairam:
            # Quem desistiu do curso inteiro por outra lista não tem desfecho nesta (208).
            return SAIDAS.get(desfechos.get(quem), "Deixou a vaga")
        # A Etapa que decide as vagas primeiro: é a razão que a pessoa reconhece.
        for etapa in sorted(fora, key=lambda e: (e != governada, e)):
            if quem in fora[etapa]:
                nome = etapas.get(etapa, "")
                if etapa == governada:
                    return f"Não foi habilitada em {nome}"
                return f"Saiu desta lista pelo resultado em {nome}" if nome else "Saiu desta lista"
        if governada and quem not in habilitadas:
            return f"{SEM_RESULTADO} {etapas.get(governada, '')}".strip()
        return ""

    return causa


def _desfechos(contexto):
    return {
        **{
            chave(chamada.inscricao_id): desfecho.especie
            for chamada in contexto["convocacoes"]
            if (desfecho := convocacao.desfecho_de(chamada)) is not None
        },
        **{chave(i): da_convocacao.DESISTENCIA_EXPRESSA for i in contexto["desistentes"]},
    }


# --- As telas -------------------------------------------------------------------------------------


def das_listas(edital, itens):
    """O conteúdo da conferência, de uma lista ou de todas, na ordem em que se grava."""
    listas = conteudo_da_conferencia.abrir(
        [
            da_lista(edital, item["conta"], campo=item["campo"], rotulo=item["rotulo"])
            for item in itens
        ]
    )
    esperam, na_fila = (
        set().union(*(lista[campo] for lista in listas)) for campo in ("esperam", "esperam_na_fila")
    )
    cedem = [lista for lista in listas if lista["cede"]]
    return {
        "listas": listas,
        "frase": _frase(listas),
        "esperam": len(esperam),
        "esperam_na_fila": len(na_fila - esperam),
        "etapa_id": next((str(i["conta"].etapa) for i in itens if i["conta"].etapa), ""),
        "etapa": next((_nome_da_etapa(i["conta"]) for i in itens if i["conta"].etapa), ""),
        "sem_corte": [x["rotulo"] for x in listas if x["sem_corte"] and not x["sem_regra"]],
        "sem_regra": SEM_A_REGRA if any(x["sem_regra"] for x in listas) else "",
        "cedidas": sum(lista["cede"] for lista in cedem),
        "de_onde": [(lista["cede"], lista["rotulo"]) for lista in cedem],
    }


def _nome_da_etapa(conta):
    return next(
        (
            etapa.get("name") or ""
            for etapa in conta.versao.content.get("stages") or []
            if str(etapa.get("id")) == str(conta.etapa)
        ),
        "",
    )


def _frase(listas):
    """Quantas vagas terão ocupante e quantas ficam abertas, com uma soma que fecha."""
    soma = {c: sum(x[c] for x in listas) for c in ("vagas", "ocupadas", "a_ocupar", "cede")}
    declaradas = sum(lista["nao_preenchidas"] for lista in listas)
    vagas, ocupadas = soma["vagas"] + soma["cede"], soma["ocupadas"]
    if not vagas:
        return (
            "Não há vaga a ocupar."
            if not listas or len(listas) == 1
            else ("Não há vaga a ocupar nestas listas.")
        )
    if ocupadas == vagas:
        return "A vaga terá ocupante." if vagas == 1 else f"As {vagas} vagas terão ocupante."
    if vagas == 1:
        partes = ["A vaga não terá ocupante"]
    elif not ocupadas:
        partes = [f"Nenhuma das {vagas} vagas terá ocupante"]
    else:
        partes = [f"{ocupadas} das {vagas} vagas {'terá' if ocupadas == 1 else 'terão'} ocupante"]
    if vagas > 1:
        if soma["a_ocupar"]:
            partes.append(contagem(soma["a_ocupar"], "ficará a ocupar,ficarão a ocupar"))
        if soma["cede"]:
            partes.append(contagem(soma["cede"], "passa,passam") + " à ampla concorrência")
        if declaradas:
            partes.append(
                contagem(
                    declaradas, "está declarada não preenchida,estão declaradas não preenchidas"
                )
            )
    return (partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} e {partes[-1]}") + "."


# --- O que mudou ----------------------------------------------------------------------------------

SAL = "vagas-a-definir-lido"


def retrato(conta):
    """Quem a página mostrou, e de que atos: para o envio recusado dizer o que mudou desde então."""
    return signing.dumps(
        {
            "ocupam": sorted(chave(i) for i in conta.ocupantes),
            "ato": str(conta.ato.id),
            "versao": str(conta.versao.id),
            "vigente": str(conta.vigente.id) if conta.vigente else "",
            "vagas": conta.efetivas,
            "cede": conta.cede,
        },
        salt=SAL,
        compress=True,
    )


def desde_a_leitura(edital, lido, conta):
    """`{entram, saem, alguem, razoes}` entre o que a pessoa leu e o de agora, ou `None`."""
    try:
        antes = signing.loads(lido or "", salt=SAL)
    except signing.BadSignature:
        return None
    razoes = []
    definida = bool(conta.vigente and str(conta.vigente.id) != antes["vigente"])
    if definida:
        quando = conta.vigente.emitida_em.astimezone(ZONA).strftime("%d/%m/%Y, às %Hh%M")
        razoes.append(f"Esta lista foi definida depois que você abriu a página, em {quando}.")
    if str(conta.ato.id) != antes["ato"]:
        razoes.append("A lista foi classificada de novo.")
    if str(conta.versao.id) != antes["versao"]:
        razoes.append("O Edital foi retificado.")
    if conta.efetivas != antes["vagas"]:
        tinha = contagem(antes["vagas"], "vaga,vagas")
        razoes.append(f"A lista tinha {tinha} e agora tem {conta.efetivas}.")
    if conta.cede != antes["cede"]:
        passam = contagem(conta.cede, "vaga passa,vagas passam") if conta.cede else "nenhuma passa"
        razoes.append(f"Agora {passam} à ampla concorrência. Antes, {antes['cede'] or 'nenhuma'}.")
    mudou = quem_avanca.mudou(edital, antes["ocupam"], conta.ocupantes)
    if not mudou["alguem"]:
        razoes.append(
            "As mesmas pessoas ocupariam as vagas."
            if razoes
            else "As mesmas pessoas ocupariam as vagas; mudou a fila, ou a razão de alguém de fora."
        )
    return {**mudou, "razoes": razoes, "definida": definida}


def em_uma_frase(mudanca):
    """A mudança, para a linha da lista recusada na conferência de todas."""
    if mudanca is None:
        return ""

    def lado(verbo, quem):
        if not quem["pessoas"]:
            return ""
        nomes = "; ".join(f"{p['nome']} ({p['protocolo']})" for p in quem["pessoas"])
        mais = f"; e mais {contagem(quem['outras'], 'pessoa,pessoas')}" if quem["outras"] else ""
        return f"{verbo}: {nomes}{mais}."

    ditas = (
        *mudanca["razoes"],
        lado("Passa a ocupar", mudanca["entram"]),
        lado("Deixa de ocupar", mudanca["saem"]),
    )
    return " ".join(dita for dita in ditas if dita)


__all__ = ["da_lista", "das_listas", "desde_a_leitura", "em_uma_frase", "retrato"]
