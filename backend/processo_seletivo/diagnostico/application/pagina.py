"""O que a página "Diagnóstico do ambiente" mostra (223, FR-12506 a FR-12524, FR-12532 a FR-12536).

**Só lê** (FR-12506). Abrir a página não executa verificação, não envia mensagem, não grava
registro e não grava evento na trilha: tudo aqui é leitura do que a `222` já gravou e do registro
das mensagens de teste.

**Nada daqui calcula o veredito nem as capacidades** (FR-12507, `FR-12452` da `222`). Os dois
chegam prontos da leitura consolidada, com a lista das verificações que os determinam. O que este
módulo faz é dar nome a essa lista, pôr as verificações na ordem da saída do comando e escrever as
frases da tela. O template não filtra por criticidade nem por situação (D-003).

**A página e o relatório leem a mesma coisa** (FR-12554): o relatório chama `ler` e compõe o que
recebe, de modo que os dois não têm como divergir sobre uma verificação.
"""

from datetime import datetime

from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import (
    acesso,
    executar,
    historico,
    leitura,
    mensagem_de_teste,
    saida,
)
from processo_seletivo.diagnostico.domain import consolidacao, degraus, limites, nomes, tolerancias
from processo_seletivo.diagnostico.sondas.texto import duracao
from processo_seletivo.seguranca.application.acessos import nome_legivel

TITULO_DO_VEREDITO = {
    nomes.PRONTO: "Ambiente pronto",
    nomes.PRONTO_COM_RESSALVAS: "Ambiente pronto, com ressalvas",
    nomes.NAO_COMPROVADO: "Prontidão não comprovada",
    nomes.COMPROMETIDO: "Ambiente comprometido",
}
# A classe do bloco de veredito na folha comum da gestão; "sem-evidencia" é da folha da tela.
CLASSE_DO_VEREDITO = {
    nomes.PRONTO: "cabe",
    nomes.PRONTO_COM_RESSALVAS: "falta",
    nomes.NAO_COMPROVADO: "sem-evidencia",
    nomes.COMPROMETIDO: "invalido",
}
# "Peça…" não: nas telas da gestão a palavra é de pedir a alguém (`FR-486`), e aqui é um botão.
SEM_EXECUCAO = (
    "Nenhuma verificação foi registrada neste ambiente. O primeiro passo é “Verificar tudo agora”."
)
FORA_DE_PRODUCAO = (
    "Este ambiente não é de produção. O veredito não vale como prontidão de produção."
)

ROTULO_DO_NIVEL = {
    nomes.CONFIGURADO: "configurado",
    nomes.DISPONIVEL: "disponível",
    nomes.TESTADO: "testado",
    nomes.CONFIRMADO_POR_PESSOA: "confirmado por pessoa",
}

SEM_NIVEL = (nomes.NAO_VERIFICADO, nomes.NAO_CONFIGURADO, nomes.NAO_SE_APLICA)

# O que pesa no veredito, dito pela espécie (FR-12512).
EM_FALHA = "Crítica em falha"
SEM_EVIDENCIA = "Crítica sem evidência"
RESSALVA = "Ressalva"

DECLARACAO_DAS_CAPACIDADES = (
    f"{catalogo.DECLARACAO_DAS_CAPACIDADES} Um certame inteiro se ensaia em homologação."
)
NOTA_DO_PEDIDO = (
    "Verificar tudo não envia mensagem nem grava dado de certame. Consulta o correio, o diretório "
    "e os documentos guardados, e leva até "
    f"{tolerancias.TEMPO_DA_EXECUCAO.total_seconds():.0f} segundos."
)
UM_DEGRAU_NAO_PROVA_O_SEGUINTE = (
    "A comunicação por e-mail tem cinco degraus. Um degrau não prova o seguinte."
)
FORA_DO_VEREDITO = "Estes dois degraus dependem de um gesto de pessoa e não entram no veredito."
AVISO_DE_ORIGEM = (
    "Fornecido pela infraestrutura. O GPS só lê estas evidências: ele não executa backup, não "
    "restaura e não consulta nada fora dele. Sem evidência confiável, a situação é “não "
    "verificado”."
)
#: O que a página não verifica (FR-12522). Dito na tela e no relatório, com as mesmas palavras.
NAO_VERIFICA = (
    "A entrega de e-mail a todo provedor, e não ao lixo eletrônico.",
    "O comportamento no último dia de inscrições, com muita gente ao mesmo tempo.",
    "O tamanho máximo de envio que o servidor web aceita.",
    "Um certame inteiro, que se ensaia em homologação, com a mesma versão.",
)

# As três verificações da `222` que são os degraus um, dois e cinco (FR-12534). Na tabela do grupo
# do correio elas não aparecem de novo: dizer a mesma coisa duas vezes é o jeito de as duas
# divergirem na tela (D-015).
DEGRAU_UM = "correio-configuracao"
DEGRAU_DOIS = "correio-conexao"
DEGRAU_CINCO = "entrada-dos-candidatos"
DOS_DEGRAUS = (DEGRAU_UM, DEGRAU_DOIS, DEGRAU_CINCO)

_CLASSE_DA_CAPACIDADE = {
    nomes.CAPACIDADE_OPERACIONAL: nomes.OPERACIONAL,
    nomes.CAPACIDADE_ATENCAO: nomes.ATENCAO,
    nomes.CAPACIDADE_NAO_COMPROVADA: nomes.NAO_VERIFICADO,
    nomes.CAPACIDADE_COMPROMETIDA: nomes.FALHA,
}
_CONTAGEM = (
    (nomes.OPERACIONAL, "operacional", "operacionais"),
    (nomes.ATENCAO, "de atenção", "de atenção"),
    (nomes.FALHA, "em falha", "em falha"),
    (nomes.NAO_VERIFICADO, "não verificada", "não verificadas"),
    (nomes.NAO_CONFIGURADO, "não configurada", "não configuradas"),
    (nomes.NAO_SE_APLICA, "que não se aplica", "que não se aplicam"),
)


def _instante(iso):
    return timezone.localtime(datetime.fromisoformat(iso)) if iso else None


def _linha(resultado, agora):
    """Uma verificação, como a tela e o relatório a escrevem. Nenhuma regra: só nomes."""
    situacao = resultado["situacao"]
    quando = _instante(resultado.get("verificado_em"))
    vale_ate = _instante(resultado.get("vale_ate"))
    return {
        "codigo": resultado["codigo"],
        "ancora": f"v-{resultado['codigo']}",
        "nome": resultado["nome"],
        "grupo": resultado["grupo"],
        "critica": resultado["criticidade"] == nomes.CRITICA,
        "situacao": situacao,
        "rotulo": nomes.ROTULO_DA_SITUACAO[situacao].capitalize(),
        # O catálogo diz o nível mais alto que a verificação alcança. Ele só é dito onde ela
        # chegou a uma conclusão: "não verificado" com nível "testado" afirmaria o que não houve.
        "nivel": (
            "" if situacao in SEM_NIVEL else ROTULO_DO_NIVEL.get(resultado.get("nivel") or "", "")
        ),
        "evidencia": resultado["evidencia"],
        # FR-12520: o que depende, o que fazer e quem responde, só onde há o que fazer.
        "pede_acao": situacao not in saida.SEM_ACAO,
        "depende": resultado["depende"],
        "o_que_fazer": resultado["o_que_fazer"],
        "responsavel": catalogo.ROTULO_DO_RESPONSAVEL.get(resultado["responsavel"], ""),
        "quando": quando,
        # FR-12521: o vencido é "não verificado", e a coluna diz de quando é o último resultado.
        "vencido": (situacao != nomes.NAO_SE_APLICA and vale_ate is not None and vale_ate < agora),
    }


def _contagem(linhas) -> str:
    """A linha de texto abaixo do veredito (FR-12513). É informação, e nunca a conclusão."""
    total = len(linhas)
    partes = []
    for situacao, singular, plural in _CONTAGEM:
        quantas = sum(1 for linha in linhas if linha["situacao"] == situacao)
        if quantas:
            partes.append(f"{quantas} {singular if quantas == 1 else plural}")
    if not partes:
        return ""
    lista = partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} e {partes[-1]}"
    return f"{total} {'verificação' if total == 1 else 'verificações'}: {lista}."


def _veredito(lido, por_codigo, linhas, fora_do_veredito):
    if lido is None:
        codigo = nomes.NAO_COMPROVADO
        pesam, encobertas = [], []
    else:
        codigo = lido["veredito"]
        especie = {
            nomes.COMPROMETIDO: EM_FALHA,
            nomes.NAO_COMPROVADO: SEM_EVIDENCIA,
            nomes.PRONTO_COM_RESSALVAS: RESSALVA,
        }.get(codigo, "")
        pesam = [{**por_codigo[c], "especie": especie} for c in lido["pesam"] if c in por_codigo]
        # FR-12512: no "comprometido", depois das falhas, as críticas sem evidência. A lista vem
        # da consolidação, com o predicado da regra, e não de um filtro daqui.
        itens = [(v["codigo"], v["criticidade"], v["situacao"]) for v in lido["verificacoes"]]
        encobertas = [
            {**por_codigo[c], "especie": SEM_EVIDENCIA}
            for c in consolidacao.encobertas(itens)
            if c in por_codigo
        ]
    operacionais = sum(1 for linha in linhas if linha["situacao"] == nomes.OPERACIONAL)
    return {
        "codigo": codigo,
        "rotulo": nomes.ROTULO_DO_VEREDITO[codigo],
        "titulo": TITULO_DO_VEREDITO[codigo],
        "classe": CLASSE_DO_VEREDITO[codigo],
        "pesam": [*pesam, *encobertas],
        "sem_execucao": lido is None,
        # FR-12513: com falha crítica, a página diz que o que está bom não muda o resultado.
        "operacionais": operacionais if codigo == nomes.COMPROMETIDO else 0,
        "fora_do_veredito": fora_do_veredito,
    }


def _capacidades(lido, por_codigo):
    """Sempre as oito, na ordem da `222` (FR-12515). Sem execução, nenhuma está comprovada."""
    if lido is None:
        return [
            {
                "codigo": codigo,
                "nome": nome,
                "situacao": nomes.NAO_VERIFICADO,
                "rotulo": nomes.ROTULO_DA_CAPACIDADE[nomes.CAPACIDADE_NAO_COMPROVADA].capitalize(),
                "pede_acao": False,
                "determinam": [],
            }
            for codigo, nome, _ in catalogo.CAPACIDADES
        ]
    capacidades = []
    for capacidade in lido["capacidades"]:
        determinam = [por_codigo[c] for c in capacidade["pesam"] if c in por_codigo]
        capacidades.append(
            {
                "codigo": capacidade["codigo"],
                "nome": capacidade["nome"],
                "situacao": _CLASSE_DA_CAPACIDADE[capacidade["situacao"]],
                "rotulo": nomes.ROTULO_DA_CAPACIDADE[capacidade["situacao"]].capitalize(),
                "pede_acao": capacidade["situacao"] == nomes.CAPACIDADE_COMPROMETIDA,
                # FR-12517: as verificações que a determinam, com a ligação para a linha de cada.
                "determinam": determinam,
            }
        )
    return capacidades


def _identificacao(lido, por_codigo, agora, endereco_publico):
    producao = (lido["ambiente"] if lido else executar.ambiente()) == nomes.PRODUCAO
    nome = "Produção" if producao else "Desenvolvimento"
    versao = por_codigo.get("versao")
    continua = leitura.ultima(nomes.CONTINUA) if lido else None
    completa = leitura.ultima(nomes.COMPLETA) if lido else None
    return {
        "producao": producao,
        "ambiente": f"{nome} — {endereco_publico}" if endereco_publico else nome,
        # FR-12511: a versão é a que a verificação leu. "Não verificada" é dita como tal, com o
        # motivo, e a página não a deduz de outra fonte.
        "versao_verificada": versao is not None and versao["situacao"] == nomes.OPERACIONAL,
        "versao": versao["evidencia"] if versao is not None else "",
        "continua": continua.iniciada_em if continua else None,
        "idade_da_continua": (
            f"há {duracao(agora - continua.iniciada_em)}" if continua is not None else ""
        ),
        "intervalo_da_continua": "O servidor a repete a cada 5 minutos.",
        "completa": completa.iniciada_em if completa else None,
        "origem_da_completa": (
            historico.quem_originou(completa.origem, completa.autor) if completa else ""
        ),
        "completa_de_pessoa": completa is not None and completa.origem == nomes.DE_PESSOA,
    }


def _degrau_da_222(numero, nome, linha):
    if linha is None:
        return {
            "numero": numero,
            "nome": nome,
            "critica": False,
            "situacao": nomes.NAO_VERIFICADO,
            "rotulo": nomes.ROTULO_DA_SITUACAO[nomes.NAO_VERIFICADO].capitalize(),
            "evidencia": "Ainda não verificado neste ambiente.",
            "quando": None,
            "vencido": False,
            "pede_acao": False,
            "de_pessoa": False,
            "nivel": "",
        }
    return {**linha, "numero": numero, "nome": nome, "de_pessoa": False}


def _degrau_de_pessoa(numero, nome, degrau, limite):
    return {
        "numero": numero,
        "nome": nome,
        "critica": False,
        "situacao": degrau.situacao,
        "rotulo": nomes.ROTULO_DA_SITUACAO[degrau.situacao].capitalize(),
        "nivel": ROTULO_DO_NIVEL.get(degrau.nivel, ""),
        "evidencia": degrau.evidencia,
        "quando": degrau.quando,
        "vencido": False,
        "pede_acao": False,
        "de_pessoa": True,
        # FR-12549: o que este degrau não prova, dito junto dele.
        "limite": limite,
    }


def _teste(mensagem):
    if mensagem is None:
        return None
    return degraus.Teste(
        pedida_em=timezone.localtime(mensagem.pedida_em),
        envio=mensagem.envio,
        recusa=mensagem.recusa,
        recebimento=mensagem.recebimento,
        recebimento_em=(
            timezone.localtime(mensagem.recebimento_em) if mensagem.recebimento_em else None
        ),
    )


def _degraus(por_codigo, agora, pessoa):
    """Os cinco degraus, na ordem (FR-12532). Três são da `222`; dois, da mensagem de teste."""
    mensagem = mensagem_de_teste.mais_recente()
    teste = _teste(mensagem)
    entrega = mensagem_de_teste.correio_entrega()
    terceiro, quarto = degraus.dos_testes(teste, agora=agora, correio_entrega=entrega)
    valida = teste is not None and degraus.vale(teste, agora)
    aceita = valida and mensagem.envio == degraus.ACEITA
    lista = [
        _degrau_da_222(1, degraus.CONFIGURADO, por_codigo.get(DEGRAU_UM)),
        _degrau_da_222(2, degraus.CONEXAO_E_AUTENTICACAO, por_codigo.get(DEGRAU_DOIS)),
        _degrau_de_pessoa(3, degraus.MENSAGEM_ACEITA, terceiro, degraus.LIMITE_DO_TERCEIRO),
        _degrau_de_pessoa(4, degraus.RECEBIMENTO_CONFIRMADO, quarto, degraus.LIMITE_DO_QUARTO),
        _degrau_da_222(5, degraus.ENTRADA_CONCLUIDA, por_codigo.get(DEGRAU_CINCO)),
    ]
    # FR-12536: a falha de um degrau de pessoa é dita junto do veredito, como ressalva que ele não
    # considera.
    fora_do_veredito = [
        f"{degrau['nome']}: {degrau['evidencia']}"
        for degrau in lista
        if degrau["de_pessoa"] and degrau["situacao"] == nomes.FALHA
    ]
    return {
        "lista": lista,
        "fora_do_veredito": fora_do_veredito,
        # FR-12539: onde o correio não entrega, o teste não é oferecido.
        "oferece_o_teste": entrega,
        "mensagem": mensagem if valida else None,
        "referencia": mensagem.referencia if valida else "",
        # FR-12547: as três respostas, só para quem pediu, só de mensagem aceita e válida.
        "pode_informar": bool(aceita and pessoa is not None and mensagem.autor_id == pessoa.id),
        "aguarda_quem_pediu": bool(aceita and not mensagem.recebimento),
        "quem_pediu": nome_legivel(mensagem.autor) if valida else "",
        "respostas": [
            (codigo, degraus.ROTULO_DO_RECEBIMENTO[codigo]) for codigo in degraus.RECEBIMENTOS
        ],
    }


def _grupos(linhas):
    """Os grupos do GPS, na ordem da saída do comando (FR-12518). A infraestrutura fica à parte."""
    grupos = []
    for grupo in catalogo.GRUPOS:
        if grupo == catalogo.G_INFRA:
            continue
        do_grupo = [
            linha
            for linha in linhas
            if linha["grupo"] == grupo
            and not (grupo == catalogo.G_CORREIO and linha["codigo"] in DOS_DEGRAUS)
        ]
        do_grupo.sort(key=lambda linha: saida.ORDEM_DA_APRESENTACAO[linha["situacao"]])
        grupos.append(
            {
                "nome": grupo,
                "ancora": f"g-{catalogo.GRUPOS.index(grupo)}",
                "do_correio": grupo == catalogo.G_CORREIO,
                "linhas": do_grupo,
            }
        )
    return grupos


def ler(ator, *, endereco_publico="", agora=None) -> dict:
    """Tudo o que a página e o relatório mostram. Não executa, não envia e não grava."""
    acesso.exigir_permissao(ator)
    agora = agora or timezone.now()
    lido = leitura.consolidada(agora=agora)
    linhas = [_linha(resultado, agora) for resultado in (lido["verificacoes"] if lido else [])]
    por_codigo = {linha["codigo"]: linha for linha in linhas}
    os_degraus = _degraus(por_codigo, agora, acesso.pessoa_de(ator))
    identificacao = _identificacao(lido, por_codigo, agora, endereco_publico)
    infraestrutura = [linha for linha in linhas if linha["grupo"] == catalogo.G_INFRA]
    infraestrutura.sort(key=lambda linha: saida.ORDEM_DA_APRESENTACAO[linha["situacao"]])
    return {
        "veredito": _veredito(lido, por_codigo, linhas, os_degraus["fora_do_veredito"]),
        "identificacao": identificacao,
        "fora_de_producao": not identificacao["producao"],
        "capacidades": _capacidades(lido, por_codigo),
        "declaracao": DECLARACAO_DAS_CAPACIDADES,
        "contagem": _contagem(linhas),
        # Sem execução, só o grupo do correio: os degraus da mensagem de teste não dependem dela.
        "grupos": [g for g in _grupos(linhas) if lido is not None or g["do_correio"]],
        "nota_do_pedido": NOTA_DO_PEDIDO,
        "degraus": os_degraus,
        "infraestrutura": infraestrutura,
        "nao_verifica": NAO_VERIFICA,
        "historico": historico.ler(agora=agora),
        "limites": {
            "validade_em_dias": limites.VALIDADE_DO_TESTE.days,
            "mensagens_por_hora": limites.MENSAGENS_POR_JANELA,
        },
    }


def resposta_do_gesto(ator, feito):
    """`(frase, deu_certo)` de quando a página chega de um gesto, ou `None` (UX-3808).

    O parâmetro vem do endereço, e por isso a frase é sempre montada **do registro**: um endereço
    forjado só consegue fazer a página repetir o que de fato aconteceu por último com aquela pessoa.
    Lê, e não grava.
    """
    acesso.exigir_permissao(ator)
    pessoa = acesso.pessoa_de(ator)
    if pessoa is None:
        return None
    if feito == "verificado":
        completa = leitura.ultima(nomes.COMPLETA)
        if completa is None or completa.autor_id != pessoa.id:
            return None
        quando = timezone.localtime(completa.iniciada_em)
        segundos = max(round(completa.duracao_ms / 1000), 1)
        return (
            f"Verificação completa concluída às {quando:%H:%M}, em {segundos} "
            f"segundo{'s' if segundos != 1 else ''}.",
            True,
        )
    mensagem = mensagem_de_teste.mais_recente()
    if mensagem is None or mensagem.autor_id != pessoa.id:
        return None
    if feito == "mensagem":
        if mensagem.envio == degraus.ACEITA:
            return (
                "O servidor de correio aceitou a mensagem de teste. Quando ela chegar, informe o "
                "recebimento.",
                True,
            )
        frase = degraus.FRASE_DA_RECUSA.get(mensagem.recusa, degraus.FRASE_DA_RECUSA[degraus.OUTRA])
        return f"O servidor de correio não aceitou a mensagem de teste: {frase}.", False
    if feito == "recebimento" and mensagem.recebimento:
        return "Recebimento registrado.", True
    return None
