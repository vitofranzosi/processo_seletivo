"""O comprovante de inscrição como documento gerado pelo servidor.

**Por que deixou de ser página impressa.** O comprovante nasceu como tela: "imprimível pelo
navegador, e não PDF gerado" era decisão registrada, e fazia sentido enquanto ele era entendido
como a última tela de um fluxo. Ele não é. É a única prova que o candidato leva, e é o papel que a
comissão recebe — apresentado numa banca, anexado a um recurso, guardado por um ano.

Três coisas que a impressão pelo navegador não entrega e um documento precisa:

- **um arquivo com nome próprio**, e não o título da aba salvo na pasta de downloads;
- **a página limpa**, sem o endereço `localhost:8009/...` que o navegador escreve no alto da folha
  e que nenhuma regra de CSS alcança;
- **bytes determinísticos** — o mesmo comprovante gera sempre o mesmo arquivo, e é isso que permite
  publicar o resumo do próprio documento e esperar que ele confira.

A infraestrutura é a mesma do Edital (`publicacoes/infrastructure/pdf.py`): sem dependência nova,
sem biblioteca de layout. O que os dois documentos dizem é diferente em tudo; como viram arquivo,
é idêntico.

**Determinismo.** Nada aqui lê o relógio. A data que o documento carrega é a do envio, que é um
fato passado — usar o instante da emissão faria o mesmo comprovante gerar arquivos diferentes a
cada download, e o resumo publicado deixaria de conferir na segunda vez.
"""

from django.utils import timezone

from processo_seletivo.publicacoes.infrastructure import humano
from processo_seletivo.publicacoes.infrastructure.pdf import (
    ALTURA_DO_BRASAO,
    ANTES_DE_LINHA,
    CENTRO,
    CORPO_ATO,
    CORPO_NOTA,
    CORPO_SECAO,
    CORPO_TEXTO,
    METRICA_DO_EDITAL,
    NEGRITO,
    Composicao,
    UnidadeDoAto,
    linhas_do_orgao,
    render_documento,
)

CORPO_PROTOCOLO = 15.0
RECUO_DO_VALOR = 118.0
# O valor sobe para a linha do rótulo. É o preço de compor um par sem tabela: a moldura de uma
# grade traria fios que este documento não precisa, e duas colunas de texto alinhadas resolvem.
SUBIR_PARA_A_LINHA = -11.5
# Uma página é o alvo: um comprovante de duas folhas se separa, e o que ia na segunda era
# justamente o que diz o que ele atesta. Os espaçamentos abaixo são menores que os do Edital
# porque este documento não é lido em sequência — é conferido de relance.
ENTRE_SECOES = 10.0
ENTRE_DOCUMENTOS = 6.0


def render_comprovante_pdf(dados: dict, *, pdfa: bool) -> bytes:
    """Um documento de uma página, com o que se confere e o que se prova.

    `dados` é o que a aplicação já reuniu para a tela — nenhuma consulta acontece aqui. O
    renderizador não sabe de banco, de requisição nem de sessão: recebe fatos e devolve bytes, que
    é o que torna o resultado testável byte a byte.

    `pdfa` diz qual escritor (178, D-002): o PDF/A, com a fonte do Edital embutida e medida, para a
    inscrição enviada depois da `178`; o de antes, byte a byte, para a enviada antes — a página dela
    já mostrou ao candidato o resumo do arquivo. Quem decide é o que a inscrição registrou no envio
    (`Inscricao.comprovante_em_pdfa`), e não este módulo, que não sabe de banco. **Sem padrão, de
    propósito**: um chamador novo que esquecesse o registro entregaria o PDF/A a quem já anotou o
    resumo do comprovante antigo.
    """
    composicao = Composicao(metrica=METRICA_DO_EDITAL) if pdfa else Composicao()
    _timbre(composicao, dados)
    _identificacao(composicao, dados)
    _dados_da_inscricao(composicao, dados)
    _documentos(composicao, dados)
    _atestado(composicao, dados)
    return render_documento(
        composicao,
        identificacao=f"{dados['protocolo']} · Verificação {dados['codigo_de_verificacao']}",
        pdfa=pdfa,
    )


def _timbre(composicao, dados, titulo="COMPROVANTE DE INSCRIÇÃO"):
    # A unidade da Publicação que originou a versão que o candidato aceitou, e não a do registro de
    # Unidades no momento do download: o comprovante prova o que foi aceito (060, FR-1115).
    unidade = UnidadeDoAto(cabecalho=tuple(dados["unidade"]["cabecalho"]), local="")
    composicao.espaco(ALTURA_DO_BRASAO - 10)
    for indice, linha in enumerate(linhas_do_orgao(unidade)):
        composicao.escrever(
            linha, tamanho=CORPO_TEXTO, alinhamento=CENTRO, antes=0.0 if indice else 4.0
        )
    composicao.escrever(
        titulo,
        tamanho=CORPO_ATO,
        fonte=NEGRITO,
        antes=16,
        alinhamento=CENTRO,
    )


def _identificacao(composicao, dados):
    """Protocolo e código de verificação juntos, e antes de tudo.

    São os dois números que alguém compara ao receber o papel: o primeiro identifica a inscrição, o
    segundo prova que o documento não foi alterado. Separá-los obrigaria a procurar o segundo.
    """
    with composicao.bloco(moldura=True):
        composicao.escrever("PROTOCOLO", tamanho=CORPO_NOTA, antes=9.0)
        composicao.escrever(dados["protocolo"], tamanho=CORPO_PROTOCOLO, fonte=NEGRITO, antes=1.0)
        composicao.escrever("CÓDIGO DE VERIFICAÇÃO", tamanho=CORPO_NOTA, antes=6.0)
        composicao.escrever(
            dados["codigo_de_verificacao"], tamanho=CORPO_SECAO, fonte=NEGRITO, antes=1.0
        )
        composicao.espaco(4.0)


def _dados_da_inscricao(composicao, dados):
    composicao.escrever(
        "Dados da inscrição", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    for rotulo, valor in dados["campos"]:
        if not valor:
            continue
        _par(composicao, rotulo, valor)


def _par(composicao, rotulo, valor):
    """Rótulo e valor na mesma linha, com o valor recuado.

    Duas escritas e não uma tabela: são pares, não uma grade — e uma grade aqui traria fios que o
    documento não precisa para ser lido.
    """
    composicao.escrever(rotulo, tamanho=CORPO_NOTA, antes=4.5)
    composicao.escrever(valor, tamanho=CORPO_TEXTO, recuo=RECUO_DO_VALOR, antes=SUBIR_PARA_A_LINHA)


def _documentos(composicao, dados):
    composicao.escrever(
        "Documentos apresentados",
        tamanho=CORPO_SECAO,
        fonte=NEGRITO,
        antes=ENTRE_SECOES,
        junto=True,
    )
    if not dados["documentos"]:
        composicao.escrever(
            "Nenhum documento foi exigido para esta vaga.",
            tamanho=CORPO_TEXTO,
            antes=ENTRE_DOCUMENTOS,
        )
        return
    for documento in dados["documentos"]:
        # Cada documento é um bloco coeso: nome, arquivo e resumo pertencem um ao outro, e um
        # SHA-256 sozinho no alto da folha seguinte não permitiria conferir coisa nenhuma.
        with composicao.bloco():
            composicao.escrever(
                documento["requisito"],
                tamanho=CORPO_TEXTO,
                fonte=NEGRITO,
                antes=ENTRE_DOCUMENTOS,
            )
            composicao.escrever(
                f"{documento['arquivo']} · {documento['tamanho']} · recebido em "
                f"{documento['quando']}",
                tamanho=CORPO_NOTA,
                antes=1.0,
            )
            composicao.escrever(f"SHA-256: {documento['resumo']}", tamanho=CORPO_NOTA, antes=1.0)


def _atestado(composicao, dados):
    """O que o documento prova, e o que não prova.

    A segunda frase evita o mal-entendido mais caro da jornada: recebida não é deferida, e ninguém
    deve chegar à divulgação do resultado achando que o comprovante garantia algo sobre o mérito.
    """
    composicao.espaco(ENTRE_SECOES)
    composicao.regua()
    composicao.escrever(
        "Este comprovante atesta que a inscrição acima foi recebida pelo sistema na data e hora "
        "indicadas, com os documentos listados.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA + 3,
        justificar=True,
    )
    composicao.escrever(
        "O recebimento não implica deferimento: a conferência dos documentos e a análise dos "
        "requisitos são feitas pela comissão, nos prazos do Edital.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )
    composicao.escrever(
        f"Para conferir este comprovante, acesse {dados['endereco']} e entre com o e-mail acima — "
        "enviamos um código de acesso a cada entrada, e não há senha. O código de verificação é "
        "calculado sobre o conteúdo deste documento: a comissão o compara com o do sistema para "
        "confirmar que nada foi alterado.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )
    composicao.escrever(
        "Para verificar um anexo, calcule o SHA-256 do arquivo e compare com o resumo acima — "
        "shasum -a 256 (macOS e Linux) ou certutil -hashfile (Windows).",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )


def instante(valor) -> str:
    """`31/08/2026, às 16h03` — como um ato administrativo escreve, e não como um banco guarda.

    **Convertido para o fuso da instituição antes de formatado.** `humano.instante` escreve o que
    recebe, e o banco devolve UTC: sem a conversão, o mesmo envio saía às 16h03 no comprovante em
    HTML — que passa pelo filtro `date`, e esse localiza — e às 19h03 aqui e na tela de
    conferência, que leem esta função. Três horas de diferença no documento que a pessoa guarda
    para provar que enviou dentro do prazo, e o erro cresce justamente perto da meia-noite do
    último dia. `publicacoes/pdf.py` já convertia; este caminho não.
    """
    if not valor:
        return "—"
    return humano.instante(timezone.localtime(valor) if timezone.is_aware(valor) else valor)


def render_comprovante_de_cancelamento_pdf(dados: dict) -> bytes:
    """O comprovante de que a titular cancelou a inscrição (190, FR-9219, D-006).

    **Sempre PDF/A**: nasce depois da `178`, e não há resumo antigo a preservar. Determinístico pela
    mesma razão do comprovante do envio — a data que carrega é a do ato, e nunca a da emissão.

    O comprovante do envio **não** é reescrito: continua o mesmo arquivo, e este é outro papel, que
    prova outra coisa.
    """
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, dados, titulo="COMPROVANTE DE CANCELAMENTO DE INSCRIÇÃO")
    _identificacao(composicao, dados)
    composicao.escrever(
        "Dados da inscrição cancelada",
        tamanho=CORPO_SECAO,
        fonte=NEGRITO,
        antes=ENTRE_SECOES,
        junto=True,
    )
    for rotulo, valor in dados["campos"]:
        if valor:
            _par(composicao, rotulo, valor)
    composicao.espaco(ENTRE_SECOES)
    composicao.regua()
    composicao.escrever(
        "Este comprovante atesta que a inscrição acima, enviada na data indicada, foi cancelada "
        "pela própria titular, dentro do período de inscrições, na data e hora indicadas. A "
        "inscrição cancelada deixou de valer para a seleção e continua registrada no sistema.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA + 3,
        justificar=True,
    )
    composicao.escrever(
        f"Para conferir este comprovante, acesse {dados['endereco']} e entre com o e-mail da "
        "conta. O código de verificação é calculado sobre o conteúdo deste documento: a comissão o "
        "compara com o do sistema para confirmar que nada foi alterado.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )
    return render_documento(
        composicao,
        identificacao=f"{dados['protocolo']} · Cancelamento · Verificação "
        f"{dados['codigo_de_verificacao']}",
        pdfa=True,
    )


def render_comprovante_de_renuncia_pdf(dados: dict) -> bytes:
    """O comprovante de que a pessoa convocada renunciou à vaga (208, FR-11240, FR-11241, D-017).

    **Descreve a renúncia, e nunca o andamento dela**: se dissesse "registrada" ou "sem efeito", o
    arquivo mudaria com o tempo, e a pessoa teria dois comprovantes diferentes do mesmo ato.
    """
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, dados, titulo="COMPROVANTE DE RENÚNCIA À VAGA")
    _identificacao(composicao, dados)
    composicao.escrever(
        "Dados da renúncia", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    for rotulo, valor in dados["campos"]:
        if valor:
            _par(composicao, rotulo, valor)
    # A declaração é frase inteira, e na coluna dos valores quebraria em muitas linhas.
    composicao.escrever(
        "Declaração", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    composicao.escrever(
        dados["declaracao"], tamanho=CORPO_TEXTO, antes=ENTRE_DOCUMENTOS, justificar=True
    )
    composicao.espaco(ENTRE_SECOES)
    composicao.regua()
    composicao.escrever(
        "Esta renúncia é definitiva para a pessoa candidata. O registro pela comissão é ato "
        "posterior, e a situação atual está na Área do candidato.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA + 3,
        justificar=True,
    )
    composicao.escrever(
        f"Para conferir este comprovante, acesse {dados['endereco']} e entre com o e-mail da "
        "conta. O código de verificação é calculado sobre o conteúdo deste documento: a comissão o "
        "compara com o do sistema para confirmar que nada foi alterado.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )
    return render_documento(
        composicao,
        identificacao=f"{dados['protocolo']} · Renúncia à vaga · Verificação "
        f"{dados['codigo_de_verificacao']}",
        pdfa=True,
    )
