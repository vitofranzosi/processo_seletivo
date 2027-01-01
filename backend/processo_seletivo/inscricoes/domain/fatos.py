"""Os dados que o Edital exige de quem se inscreve: o que cabe neles, e o rascunho deles (278, 280).

O valor nasce no envio e não muda mais (015, FR-060), e é ele que ordena e desempata. Até aqui só a
**forma** era conferida: "-5" meses e nascimento no ano 200 entravam, e um número maior que a coluna
derrubava o envio com erro 500.

Os limites são os do **tipo**, e não os de cada Edital: o que é pouco ou muito tempo de experiência
é da comissão. Data futura passa, porque o dado pode ser o de algo que ainda vai acontecer.
"""

from datetime import date

from processo_seletivo.editais.domain.fatos import DATAS, NASCIMENTO

MENOR_DATA = date(1900, 1, 1)
MAIOR_DATA = date(9999, 12, 31)
#: O teto é o da coluna (`ValorDeFato.valor_inteiro`).
MAIOR_INTEIRO = 2_147_483_647


class ForaDoLimite(ValueError):
    """A forma está certa, e o valor não cabe. A mensagem completa a frase "Confira <o dado>:"."""


def ler(tipo, bruto):
    """A data ou o número. `ForaDoLimite` quando se sabe o que há de errado, ou `ValueError`."""
    if tipo in DATAS:
        data = date.fromisoformat(bruto)
        if data < MENOR_DATA:
            raise ForaDoLimite(f"a data precisa ser de {MENOR_DATA.year} em diante.")
        return data
    numero = int(bruto)
    if numero < 0:
        raise ForaDoLimite("o número não pode ser menor que zero.")
    if numero > MAIOR_INTEIRO:
        raise ForaDoLimite("o número é grande demais.")
    return numero


def limites(tipo):
    """Os mesmos limites, como o campo da página os escreve (`min` e `max`)."""
    if tipo in DATAS:
        return {"minimo": MENOR_DATA.isoformat(), "maximo": MAIOR_DATA.isoformat()}
    return {"minimo": "0", "maximo": str(MAIOR_INTEIRO)}


def do_perfil(conteudo, profile_id):
    """Os dados que aquele Perfil exige, na ordem em que o Edital os publicou."""
    perfil = next(
        (p for p in conteudo.get("profiles") or [] if str(p.get("id")) == str(profile_id)), None
    )
    return list((perfil or {}).get("declaredFacts") or [])


def a_perguntar(exigidos):
    """Os que a pessoa responde. O do cadastro não se pergunta, nem se guarda no rascunho (281)."""
    return [fato for fato in exigidos if fato.get("type") != NASCIMENTO]


def recusa(fato, bruto):
    """`(código, frase)` quando o que a pessoa informou não serve, ou `None`."""
    nome = fato.get("label") or "o dado exigido"
    if not bruto:
        return "declared_fact_required", f"Informe {nome}."
    try:
        ler(fato["type"], bruto)
    except ForaDoLimite as exc:
        return "declared_fact_out_of_range", f"Confira {nome}: {exc}"
    except ValueError:
        return "declared_fact_invalid", f"{nome} não está na forma que o Edital declarou."
    return None


def para_guardar(exigidos, informados):
    """O que entra no rascunho: só o que o Edital exige e que passa na conferência (280, D-002)."""
    por_id = {str(fato["id"]): fato for fato in a_perguntar(exigidos)}
    return {
        chave: {"tipo": por_id[chave]["type"], "valor": valor}
        for chave, valor in informados.items()
        if chave in por_id and recusa(por_id[chave], valor) is None
    }


def ainda_valem(exigidos, guardados):
    """O que já estava no rascunho e continua a responder ao que o Edital exige **hoje**.

    Pela identidade do dado e pelo tipo, e nunca pelo nome: a Retificação pode corrigir o nome sem
    mudar a pergunta, e pode trocar a pergunta conservando o nome (015, FR-058).
    """
    tipos = {str(fato["id"]): fato["type"] for fato in a_perguntar(exigidos)}
    return {
        chave: item
        for chave, item in (guardados or {}).items()
        if chave in tipos and item.get("tipo") == tipos[chave]
    }


def em_palavras(item):
    """O valor guardado como a pessoa o lê."""
    valor = ler(item["tipo"], item["valor"])
    return f"{valor:%d/%m/%Y}" if item["tipo"] == "DATA" else str(valor)
