"""O Requerimento de Matrícula em partes: quais são, em qual a pessoa está e o que dizem (246).

**Cada parte é uma página do servidor**, e não um pedaço de página que um script mostra e esconde
(D-001). É o que faz atualizar, voltar pelo navegador, retomar noutro aparelho e abrir duas abas
funcionarem sem código próprio: o que está na tela veio do que está gravado.

**As partes não são regra.** O que se exige para enviar continua em `requerimentos/application`, e a
parte só pergunta a ela o que falta entre os campos que mostra. Nada aqui é guardado: qual é a parte
em que a pessoa parou sai do que ela já respondeu (D-002).
"""

from dataclasses import dataclass

from processo_seletivo.portal import requerimento as formulario
from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.domain import rotulos

PESSOAIS = "pessoais"
RESPONSAVEL = "responsavel"
CONTATO = "contato"
RENDA = "renda"
# **"Conferir e enviar", e não "Revisão"**: a inscrição já tem uma etapa com esse nome, e as duas
# aparecem na mesma página (UX-4172).
CONFERIR = "conferir"


@dataclass(frozen=True)
class Parte:
    chave: str
    nome: str
    campos: tuple = ()


PARTES = (
    Parte(PESSOAIS, "Dados pessoais", formulario.CAMPOS_PESSOAIS),
    Parte(RESPONSAVEL, "Responsável legal", formulario.CAMPOS_DO_RESPONSAVEL),
    Parte(CONTATO, "Contato e endereço", formulario.CAMPOS_DO_CONTATO),
    Parte(RENDA, "Renda e atendimento", formulario.CAMPOS_DA_RENDA),
    Parte(CONFERIR, "Conferir e enviar"),
)
POR_CHAVE = {parte.chave: parte for parte in PARTES}


def da_pessoa(*, menor: bool) -> tuple[Parte, ...]:
    """As partes que esta pessoa percorre: a do responsável, só quem tem menos de 18 anos."""
    return tuple(parte for parte in PARTES if menor or parte.chave != RESPONSAVEL)


def nomes_dos_campos(parte: Parte) -> frozenset:
    nomes = {campo.nome for campo in parte.campos}
    return frozenset(nomes | {"emancipado"} if parte.chave == RESPONSAVEL else nomes)


def do_campo(nome: str) -> str:
    """A parte em que um campo se responde."""
    return next((p.chave for p in PARTES if nome in nomes_dos_campos(p)), CONFERIR)


def faltas(parte: Parte, requerimento, *, menor: bool) -> list[tuple[str, str]]:
    """O que falta **nesta** parte para enviar, pela regra do envio."""
    desta = nomes_dos_campos(parte)
    return [
        (campo, como_se_diz)
        for campo, como_se_diz in preencher.campos_faltando(requerimento, menor=menor)
        if campo in desta
    ]


def primeira_incompleta(requerimento, *, menor: bool) -> str:
    """Onde a pessoa retoma: a primeira parte em que falta alguma coisa, ou a conferência."""
    for parte in da_pessoa(menor=menor):
        if faltas(parte, requerimento, menor=menor):
            return parte.chave
    return CONFERIR


def resolver(pedida: str, requerimento, *, menor: bool) -> str:
    """A parte a mostrar. **A conferência só abre completa**: nela se envia."""
    if pedida in {parte.chave for parte in da_pessoa(menor=menor)} - {CONFERIR}:
        return pedida
    return primeira_incompleta(requerimento, menor=menor)


def seguinte(chave: str, *, menor: bool) -> str:
    chaves = [parte.chave for parte in da_pessoa(menor=menor)]
    # Quem corrige a data e deixa de ser menor sai de uma parte que já não existe para ele.
    return chaves[chaves.index(chave) + 1] if chave in chaves[:-1] else CONFERIR


def anterior(chave: str, *, menor: bool) -> str:
    chaves = [parte.chave for parte in da_pessoa(menor=menor)]
    return chaves[max(chaves.index(chave) - 1, 0)] if chave in chaves else PESSOAIS


def progresso(chave: str, *, menor: bool) -> dict:
    """O que a barra mostra: cada parte com o estado, e o número de onde se está."""
    partes = da_pessoa(menor=menor)
    atual = [parte.chave for parte in partes].index(chave)
    return {
        "numero": atual + 1,
        "total": len(partes),
        "partes": [
            {
                "nome": parte.nome,
                "estado": "concluida" if i < atual else "atual" if i == atual else "pendente",
            }
            for i, parte in enumerate(partes)
        ],
        "depois": [parte.nome for parte in partes[atual + 1 :]],
    }


# --- A leitura: o que se confere antes de enviar, e o que se consulta depois ---------------------


def _de(requerimento, campo) -> str:
    valor = getattr(requerimento, campo, None)
    return rotulos.legivel(campo, valor) if valor else ""


def _simples(campo):
    return rotulos.ROTULOS[campo], (campo,), lambda r: _de(r, campo)


def _juntos(*campos, separador=", "):
    return lambda r: separador.join(texto for campo in campos if (texto := _de(r, campo)))


def _nacionalidade(r):
    # O nome do país basta a quem o declarou: "Estrangeira: Portugal".
    return _juntos("nacionalidade", "pais_da_nacionalidade", separador=": ")(r)


def _documento(r):
    expedido = _de(r, "rg_expedido_em")
    partes = [_de(r, "rg"), _de(r, "rg_orgao_emissor"), expedido and f"expedido em {expedido}"]
    return ", ".join(parte for parte in partes if parte)


def _titulo(r):
    zona, secao = _de(r, "zona_eleitoral"), _de(r, "secao_eleitoral")
    partes = [_de(r, "titulo_eleitoral"), zona and f"zona {zona}", secao and f"seção {secao}"]
    return ", ".join(parte for parte in partes if parte)


def _renda(r):
    # O enviado antes da `242` diz a soma da família, e se lê na medida em que foi declarado.
    return _de(r, "renda_por_pessoa_faixa") or _de(r, "renda_familiar_faixa")


# Cada linha: o rótulo, os campos de que ela sai — é por eles que se sabe se mudou — e como se lê.
LINHAS = {
    PESSOAIS: (
        _simples("data_de_nascimento"),
        ("Nacionalidade", ("nacionalidade", "pais_da_nacionalidade"), _nacionalidade),
        ("Nasceu em", ("municipio_natal", "uf_natal"), _juntos("municipio_natal", "uf_natal")),
        _simples("sexo"),
        _simples("estado_civil"),
        _simples("cor_raca"),
        _simples("nome_da_mae"),
        _simples("nome_do_pai"),
        ("Documento de identidade", ("rg", "rg_orgao_emissor", "rg_expedido_em"), _documento),
        (
            "Título de eleitor",
            ("titulo_eleitoral", "zona_eleitoral", "secao_eleitoral"),
            _titulo,
        ),
    ),
    RESPONSAVEL: (
        _simples("emancipado"),
        _simples("responsavel_nome"),
        _simples("responsavel_vinculo"),
        _simples("responsavel_cpf"),
        _simples("responsavel_telefone"),
    ),
    CONTATO: (
        _simples("telefone_celular"),
        _simples("cep"),
        (
            "Endereço",
            ("logradouro", "numero", "complemento"),
            _juntos("logradouro", "numero", "complemento"),
        ),
        _simples("bairro"),
        ("Município", ("municipio", "uf"), _juntos("municipio", "uf")),
    ),
    RENDA: (
        ("Renda por pessoa", ("renda_por_pessoa_faixa", "renda_familiar_faixa"), _renda),
        _simples("necessidade_especifica"),
    ),
}


def leitura(requerimento, *, menor: bool, original=None, sabidos=()) -> list[dict]:
    """As partes para ler, com o valor de antes quando alguma coisa mudou (246, FR-14813).

    `original` é o requerimento enviado, na atualização: a pessoa confere **o que mudou**, e não só
    como ficou. `sabidos` são as linhas que não se perguntam — nome, CPF, e-mail —, por parte.
    """
    lidas = []
    for parte in da_pessoa(menor=menor)[:-1]:
        linhas, vazias = list(dict(sabidos).get(parte.chave, ())), []
        for rotulo, campos, ler in LINHAS[parte.chave]:
            if not any(rotulos.cabe(campo, requerimento) for campo in campos):
                continue
            valor = ler(requerimento)
            mudou = original is not None and any(
                (getattr(original, campo) or "") != (getattr(requerimento, campo) or "")
                for campo in campos
            )
            if not valor and not mudou:
                vazias.append(rotulo)
                continue
            linhas.append(
                {
                    "rotulo": rotulo,
                    "valor": valor,
                    "mudou": mudou,
                    "antes": (ler(original) or "não informado") if mudou else "",
                }
            )
        lidas.append({"chave": parte.chave, "nome": parte.nome, "linhas": linhas, "vazias": vazias})
    return lidas
