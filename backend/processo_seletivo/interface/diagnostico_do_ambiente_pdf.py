"""O relatório do diagnóstico do ambiente, em blocos (223, contracts/relatorio.md, D-010).

**Nada aqui consulta banco nem decide situação.** A composição recebe a leitura pronta — a mesma
que a página desenha (`diagnostico/application/pagina.py`) — e a dispõe com o compositor dos
documentos gerenciais (`interface/diagramacao.py`): a abertura com a ficha, o veredito e o que pesa
nele, as oito capacidades, as verificações por grupo, os cinco degraus, a infraestrutura e o que o
diagnóstico não verifica.

**Por que este compositor, e não o do Edital.** O relatório é feito de tabelas, e o escritor do
Edital é um paginador de texto corrido: as verificações sairiam como parágrafos, e a tabela, que é
o que o leitor do relatório procura, se perderia. Este já usa a fonte e a métrica do Edital, já sai
em PDF/A com a estrutura marcada, e já é determinístico.

**Mesma leitura, mesma emissão, mesmos bytes** (FR-12556): nada aqui lê relógio. O instante e o
identificador da emissão chegam como argumento, e vão ao pé de cada página.

**O relatório não pode ser impedido por um caractere** (contracts/relatorio.md, §5). Ele é mais
necessário justamente quando o ambiente tem problema, e a evidência de uma verificação pode trazer
o que um servidor respondeu. O compositor recusa caractere que a fonte não escreve; por isso todo
texto que vem da leitura é normalizado antes, e o que sobrar vira um marcador à vista.

**O único nome de pessoa é o de quem gerou** (FR-12553, `Q-PAG-4`). Quem pediu a verificação e quem
informou o recebimento constam como "pessoa".
"""

from django.utils import timezone

from processo_seletivo.diagnostico.application import pagina
from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.interface.diagramacao import (
    NEGRITO,
    REGULAR,
    TINTA,
    TINTA_3,
    Celula,
    Documento,
    Lista,
    Nota,
    Subtitulo,
    Tabela,
    Texto,
    TituloDeSecao,
    abertura,
)
from processo_seletivo.publicacoes.domain import grafia
from processo_seletivo.publicacoes.infrastructure.pdf import INSTITUICAO

TITULO = "Diagnóstico do ambiente"
SISTEMA = "GPS — Gestão de Processos Seletivos"
NATUREZA = "Relatório técnico. Não é ato do certame."
SEM_GRAFIA = "[?]"
SEM_EXECUCAO = "Nenhuma verificação foi registrada neste ambiente."
PESSOA = "pessoa"


def grafado(texto) -> str:
    """O texto que a fonte do documento consegue escrever, com o resto marcado à vista."""
    normalizado = grafia.normalizar(str(texto or ""))
    faltantes = set(grafia.sem_grafia(normalizado))
    if not faltantes:
        return normalizado
    return "".join(SEM_GRAFIA if caractere in faltantes else caractere for caractere in normalizado)


def _sem_crases(texto) -> str:
    # Na tela, o comando de servidor vai marcado como código; no papel, o nome basta.
    return grafado(texto).replace("`", "")


def _instante(quando) -> str:
    if quando is None:
        return "—"
    return timezone.localtime(quando).strftime("%d/%m/%Y, %H:%M")


def _quando(linha) -> str:
    if linha.get("quando") is None:
        return "—"
    instante = _instante(linha["quando"])
    return f"último resultado em {instante}" if linha.get("vencido") else instante


def _nome(linha) -> str:
    return f"{linha['nome']} (crítica)" if linha.get("critica") else linha["nome"]


def _evidencia(linha, *, com_quem_responde=True):
    """A evidência e, onde há o que fazer, o que depende, o que fazer e quem responde."""
    partes = [(grafado(linha["evidencia"]), None, REGULAR, TINTA, None)]
    if linha.get("limite"):
        partes.append((linha["limite"], 7.8, REGULAR, TINTA_3, None))
    if linha.get("pede_acao"):
        partes.append(
            (f"O que depende disso: {_sem_crases(linha['depende'])}", 7.8, REGULAR, TINTA_3, None)
        )
        partes.append(
            (f"O que fazer: {_sem_crases(linha['o_que_fazer'])}", 7.8, REGULAR, TINTA_3, None)
        )
        if com_quem_responde and linha.get("responsavel"):
            partes.append((f"Quem responde: {linha['responsavel']}.", 7.8, REGULAR, TINTA_3, None))
    return Celula(partes)


def _origem_da_completa(identificacao) -> str:
    if identificacao["completa"] is None:
        return "nenhuma registrada"
    origem = PESSOA if identificacao["completa_de_pessoa"] else identificacao["origem_da_completa"]
    return f"{_instante(identificacao['completa'])}, por {origem}"


def _abertura(dados, *, emissao, gerado_em, gerado_por, endereco_publico):
    identificacao = dados["identificacao"]
    versao = (
        grafado(identificacao["versao"]) if identificacao["versao_verificada"] else "não verificada"
    )
    nota_da_versao = "" if identificacao["versao_verificada"] else grafado(identificacao["versao"])
    return abertura(
        orgao=(INSTITUICAO[0], INSTITUICAO[1], SISTEMA),
        titulo=TITULO,
        subtitulo=dados["veredito"]["titulo"],
        natureza=NATUREZA,
        pares=[
            ("Sistema", SISTEMA, grafado(endereco_publico), False),
            ("Ambiente", "Produção" if identificacao["producao"] else "Desenvolvimento", "", False),
            ("Versão", versao, nota_da_versao, False),
            ("Emissão", str(emissao), "Confere com a trilha de auditoria.", False),
            ("Gerado em", _instante(gerado_em), f"por {grafado(gerado_por)}", False),
            (
                "Verificação contínua",
                _instante(identificacao["continua"])
                if identificacao["continua"]
                else "nenhuma registrada",
                "",
                False,
            ),
            ("Verificação completa", _origem_da_completa(identificacao), "", False),
        ],
        marcador=TITULO,
    )


def _veredito(dados):
    veredito = dados["veredito"]
    blocos = [
        TituloDeSecao("Veredito"),
        Texto(veredito["titulo"], tamanho=11.0, fonte=NEGRITO, antes=6.0),
    ]
    if veredito["sem_execucao"]:
        blocos.append(Texto(pagina.SEM_EXECUCAO))
    if veredito["pesam"]:
        blocos.append(
            Lista(
                [
                    f"{item['especie']} — {grafado(item['nome'])}: {grafado(item['evidencia'])}"
                    for item in veredito["pesam"]
                ]
            )
        )
    if veredito["operacionais"]:
        quantas = veredito["operacionais"]
        blocos.append(
            Texto(
                f"As {quantas} verificações operacionais não mudam esse resultado."
                if quantas > 1
                else "A verificação operacional não muda esse resultado."
            )
        )
    if dados["fora_de_producao"]:
        blocos.append(Texto(pagina.FORA_DE_PRODUCAO))
    if dados["contagem"]:
        blocos.append(Nota(dados["contagem"]))
    return blocos


def _capacidades(dados):
    linhas = []
    for capacidade in dados["capacidades"]:
        determinam = ", ".join(grafado(linha["nome"]) for linha in capacidade["determinam"])
        linhas.append([capacidade["nome"], capacidade["rotulo"], determinam or "—"])
    return [
        TituloDeSecao("O que o GPS consegue fazer agora"),
        Tabela(
            ["Capacidade", "Situação", "Verificações que a determinam"],
            linhas,
            larguras=[2.2, 1.1, 3.4],
            resumo="As oito capacidades do GPS e a situação de cada uma",
        ),
        # FR-12516: a declaração acompanha as capacidades, na tela e no relatório.
        Nota(dados["declaracao"]),
    ]


def _fora_do_veredito(dados):
    fora = dados["veredito"]["fora_do_veredito"]
    blocos = [TituloDeSecao("Fora do veredito")]
    if fora:
        blocos.append(Lista([grafado(item) for item in fora]))
    blocos.append(Texto(pagina.FORA_DO_VEREDITO))
    return blocos


def _tabela_do_grupo(grupo):
    return Tabela(
        ["Verificação", "Situação", "Nível de evidência", "O que foi verificado", "Quando"],
        [
            [
                _nome(linha),
                linha["rotulo"],
                linha["nivel"] or "—",
                _evidencia(linha),
                _quando(linha),
            ]
            for linha in grupo["linhas"]
        ],
        larguras=[1.7, 1.0, 1.0, 3.6, 1.1],
        tamanho=8.2,
        resumo=f"Verificações do grupo {grupo['nome']}",
    )


def _verificacoes(dados):
    blocos = [TituloDeSecao("Verificações do GPS, por grupo")]
    if not dados["grupos"]:
        return [*blocos, Texto(SEM_EXECUCAO)]
    for grupo in dados["grupos"]:
        if not grupo["linhas"]:
            continue
        blocos += [Subtitulo(grupo["nome"]), _tabela_do_grupo(grupo)]
    return blocos


def _degraus(dados):
    linhas = [
        [
            str(degrau["numero"]),
            _nome(degrau),
            degrau["rotulo"],
            _evidencia(degrau),
            _quando(degrau),
        ]
        for degrau in dados["degraus"]["lista"]
    ]
    return [
        TituloDeSecao("Comunicação por e-mail"),
        Texto(pagina.UM_DEGRAU_NAO_PROVA_O_SEGUINTE),
        Tabela(
            ["Nº", "Degrau", "Situação", "O que foi verificado", "Quando"],
            linhas,
            larguras=[0.4, 1.8, 1.0, 3.9, 1.1],
            tamanho=8.2,
            resumo="Os cinco degraus da comunicação por e-mail",
        ),
        Nota(pagina.FORA_DO_VEREDITO),
    ]


def _infraestrutura(dados):
    blocos = [TituloDeSecao("Infraestrutura"), Texto(pagina.AVISO_DE_ORIGEM)]
    if not dados["infraestrutura"]:
        return [*blocos, Texto(SEM_EXECUCAO)]
    blocos.append(
        Tabela(
            ["Evidência", "Situação", "O que foi informado", "Quem responde"],
            [
                [
                    _nome(linha),
                    linha["rotulo"],
                    _evidencia(linha, com_quem_responde=False),
                    linha["responsavel"] or "—",
                ]
                for linha in dados["infraestrutura"]
            ],
            larguras=[1.8, 1.0, 3.9, 1.5],
            tamanho=8.2,
            resumo="Evidências fornecidas pela infraestrutura",
        )
    )
    return blocos


def _nao_verifica(dados):
    return [
        TituloDeSecao("O que o diagnóstico não verifica"),
        Lista(list(dados["nao_verifica"])),
    ]


def documento(dados, *, emissao, gerado_em, gerado_por, endereco_publico="") -> Documento:
    """O documento inteiro, em blocos — é o que os testes de diagramação leem."""
    ambiente = "produção" if dados["identificacao"]["producao"] else "desenvolvimento"
    return Documento(
        blocos=[
            *_abertura(
                dados,
                emissao=emissao,
                gerado_em=gerado_em,
                gerado_por=gerado_por,
                endereco_publico=endereco_publico,
            ),
            *_veredito(dados),
            *_capacidades(dados),
            *_fora_do_veredito(dados),
            *_verificacoes(dados),
            *_degraus(dados),
            *_infraestrutura(dados),
            *_nao_verifica(dados),
        ],
        faixa_esquerda=f"{TITULO} · {ambiente}",
        faixa_direita=f"gerado em {_instante(gerado_em)}",
        # O identificador no pé de cada página: é o que se confere contra a trilha (D-011).
        pe=f"Emissão {emissao}",
        titulo=f"{TITULO} — {nomes.ROTULO_DO_VEREDITO[dados['veredito']['codigo']]}",
        autor=INSTITUICAO[1],
    )


def compor(dados, *, emissao, gerado_em, gerado_por, endereco_publico="") -> bytes:
    return documento(
        dados,
        emissao=emissao,
        gerado_em=gerado_em,
        gerado_por=gerado_por,
        endereco_publico=endereco_publico,
    ).compor()
