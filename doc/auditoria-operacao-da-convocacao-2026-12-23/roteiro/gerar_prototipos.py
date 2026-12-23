"""Gera os wireframes da proposta sobre a casca e as folhas reais da gestão. Só apresentação.

Uso, na raiz do repositório: python3 doc/auditoria-operacao-da-convocacao-2026-12-23/roteiro/gerar_prototipos.py
Os dados são fictícios. `casca.html` é a página real capturada, sem o `main`, sem token e sem script.
"""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI.parent / "prototipos"
ESTATICOS = AQUI.parents[2] / "backend/processo_seletivo"
FOLHAS = ["shared/static/shared/tokens.css"] + [
    f"interface/static/interface/{f}.css"
    for f in ("gestao/base", "gestao/moldura", "gestao/impressao", "gestao/componentes",
              "gestao/formularios", "gestao/tabelas", "gestao/telas", "grupos/aviso",
              "telas/convocacao-conferir")
]
CURSO = "Curso Técnico Subsequente em Multimeios Didáticos"
NOME = "Davi Souza Martins"

AUTORIDADE = """<p class="campo"><label for="autoridade">Quem assina a publicação <span class="obrigatorio" aria-hidden="true">*</span></label>
<select id="autoridade" name="autoridade" required><option>Diretora-Geral do Centro de Referência em Formação e em Educação a Distância</option></select></p>"""

UMA_AUTORIDADE = """<p class="quem-assina"><strong>Quem assina</strong>Diretora-Geral do Centro de Referência em Formação e em Educação a Distância<span class="origem">Única autoridade vigente da unidade</span></p>"""

PUBLICO = """<details class="recolhido"><summary>Ver o que fica público</summary><div>
<p><strong>{curso}</strong><br>Ampla concorrência · prazo até 30/12/2026, às 18h</p>
<p>{pessoas}</p>
<p class="nota">Nada além disso: CPF, contato, explicação e documentos não aparecem.</p></div></details>"""


def publico(lote=False):
    pessoas = ("ANA CLARA NOGUEIRA · INS-2027-0104<br>BRUNO TEIXEIRA LIMA · INS-2027-0131<br>"
               "CARLA MENDES ROCHA · INS-2027-0098") if lote else "DAVI SOUZA MARTINS · INS-2027-0112"
    return PUBLICO.format(curso=CURSO, pessoas=pessoas)


def resumo(*, prazo=None, lote=False, curto=False):
    prazo = prazo or ("quarta-feira, 30/12/2026, às 18h", "7 dias a partir de hoje.")
    quem = (("3 titulares", "Um ato só, uma convocação para cada pessoa.", "") if lote else
            (NOME, "Inscrição INS-2027-0112", ""))
    porque = (("Vagas iniciais", "Estão entre as 3 vagas, na ordem de classificação.") if lote else
              ("Uma vaga ficou livre", "É a próxima pessoa da fila: 7º lugar."))
    lista = """<div class="pessoas"><strong>Quem será convocado</strong><ol><li>Ana Clara Nogueira · INS-2027-0104</li><li>Bruno Teixeira Lima · INS-2027-0131</li><li>Carla Mendes Rocha · INS-2027-0098</li></ol>
<p class="fica-de-fora">Fica de fora 1 pessoa: Davi Souza Martins é suplente, e este ato chama só titulares.</p></div>""" if lote else ""
    return f"""<section class="consequencias resumo-da-convocacao" aria-label="Resumo da convocação"><dl>
<div><dt>Quem</dt><dd><strong>{quem[0]}</strong>{quem[1]}</dd></div>
<div><dt>Vaga</dt><dd><strong>{CURSO}</strong>Ampla concorrência · Edital 003/2027</dd></div>
<div><dt>Por quê</dt><dd><strong>{porque[0]}</strong>{porque[1]}<span class="origem">Calculado da classificação e da apuração de 23/12/2026</span></dd></div>
<div{' class="prazo-curto"' if curto else ''}><dt>Prazo para atender</dt><dd><strong>Até {prazo[0]}</strong>{prazo[1]}<span class="origem">Informado por você · <a href="#">Alterar</a></span></dd></div>
</dl>{lista}</section>"""


def recebe(lote=False, fora=False):
    um = "Cada pessoa recebe" if lote else "O que a pessoa recebe"
    mail = ("Nada agora. O aviso sai quando você registrar a publicação." if fora else
            ("3 avisos, um por pessoa, logo depois da publicação." if lote else
             "Um aviso logo depois da publicação, com o prazo e o link da convocação."))
    area = ("Nada agora. A convocação aparece depois do registro." if fora else
            "A convocação, o prazo e a explicação da chamada.")
    return f"""<section class="consequencias" aria-labelledby="recebe"><h2 id="recebe">{um if lote else 'O que a pessoa recebe'}</h2>
<dl class="canal"><dt>E-mail</dt><dd>{mail}</dd><dt>Área do candidato</dt><dd>{area}</dd></dl>
<details class="recolhido"><summary>Ler o e-mail</summary><div><p><strong>Ifes · Convocação no Edital 003/2027: prazo até 30/12</strong></p><p>Você tem uma convocação no Edital 003/2027, {CURSO}.</p><p>Prazo para atender: até quarta-feira, 30/12/2026, às 18h.</p><p>Ver minha convocação · Publicação oficial</p><p class="nota">Este aviso não é a convocação: o prazo corre da publicação oficial.</p></div></details>
<details class="recolhido"><summary>Ler a explicação, ou acrescentar uma frase</summary><div><p>Convocação para vaga que ficou livre no {CURSO}, lista Ampla concorrência, Edital 003/2027. A chamada segue a ordem de classificação e a apuração de vagas de 23/12/2026.</p>
<p class="campo"><label for="complemento">Frase a acrescentar <span class="opcional">(opcional, a pessoa vai ler)</span></label><textarea id="complemento" rows="2"></textarea></p><p><button type="submit" name="etapa" value="conferir" class="acao">Atualizar a explicação</button></p></div></details></section>"""


def definida(origem, lote=False, alterar=False):
    return f"""<section class="consequencias" aria-labelledby="pub"><h2 id="pub">Onde será publicada</h2>
<p class="lugar-da-publicacao"><strong>Na página desta seleção, no GPS</strong>É o ato oficial de convocação.<span class="origem">{origem}{' · <a href="#">Alterar</a>' if alterar else ''}</span></p>
{AUTORIDADE if lote else UMA_AUTORIDADE}{publico(lote)}</section>"""


def escolha(marcada="", recusa=False, valor=""):
    m = lambda v: " checked" if v == marcada else ""  # noqa: E731
    erro = ('<span class="recusa" role="alert" id="r-item">Informe o item do Edital. Nada foi gravado, e o que você preencheu continua aqui.</span>'
            if recusa else "")
    return f"""<section class="consequencias" aria-labelledby="pub"><h2 id="pub">Onde será publicada</h2>
<fieldset class="opcoes escolha-do-veiculo"><legend>Onde o Edital manda publicar a convocação? <span class="obrigatorio" aria-hidden="true">*</span></legend>
<p class="opcao"><input type="radio" name="veiculo" id="v-gps" value="GPS"{m('GPS')}><label for="v-gps"><strong>Na página desta seleção, no GPS</strong><span>Publica agora, e o prazo começa a contar.</span></label></p>
<div class="dependentes se-gps"><p class="campo{' com-recusa' if recusa else ''}"><label for="item">Item do Edital que diz isso <span class="obrigatorio" aria-hidden="true">*</span></label><input id="item" name="declaracao_do_veiculo" value="{valor}" placeholder="por exemplo, item 7.2" aria-describedby="a-item"{' aria-invalid="true"' if recusa else ''}>{erro}<span class="ajuda" id="a-item">Perguntado uma vez. As próximas convocações deste Edital já trazem a resposta.</span></p>{UMA_AUTORIDADE}</div>
<p class="opcao"><input type="radio" name="veiculo" id="v-fora" value="EXTERNO"{m('EXTERNO')}><label for="v-fora"><strong>Em outro lugar, como o site do campus</strong><span>Você publica lá e registra aqui depois.</span></label></p>
<div class="dependentes se-fora"><p class="aviso">Até você registrar onde e quando publicou, o prazo não conta e a pessoa não vê a convocação.</p></div>
</fieldset><div class="se-gps">{publico()}</div></section>"""


def confirmar(variante="gps", lote=False, livre=False):
    quem = "3 pessoas" if lote else NOME
    gps = (f"<ol><li>{'As 3 pessoas são convocadas' if lote else 'A pessoa é convocada'}, com o seu nome como autor.</li>"
           "<li>A convocação vai para a página pública, e o prazo começa a contar.</li>"
           f"<li>{'Saem 3 e-mails' if lote else 'Sai 1 e-mail'} de aviso.</li></ol>")
    fora = ("<ol><li>A pessoa é convocada, com o seu nome como autor.</li><li>A lista fica em «Publicações a registrar», à sua espera.</li>"
            "<li>Nada é publicado, e nenhum e-mail sai.</li></ol>")
    corpo = gps if variante == "gps" else fora
    botao = f"Convocar {quem} e publicar" if variante == "gps" else f"Convocar {quem} sem publicar"
    if livre:
        corpo = (f'<div class="se-gps">{gps}</div><div class="se-fora">{fora}</div><p class="nota se-nenhum">Escolha onde a convocação será publicada.</p>')
        botao = (f'<span class="se-gps">Convocar {quem} e publicar</span><span class="se-fora">Convocar {quem} sem publicar</span><span class="se-nenhum">Convocar {quem}</span>')
    return f"""<section class="consequencias ao-confirmar" aria-labelledby="fim"><div><h2 id="fim">Ao confirmar <span class="marca-irreversivel">Irreversível</span></h2>{corpo}
<p class="nota">Para mudar algo depois, use «Corrigir esta convocação», com motivo.</p></div>
<div class="gestos"><button type="submit" name="etapa" value="confirmar" class="botao perigoso">{botao}</button><a href="#" class="acao">Cancelar</a></div></section>"""


def tela(titulo, res, pub, rec, fim, aviso=""):
    # O primeiro botão do formulário é o que o Enter aciona: um inofensivo, e nunca o que convoca.
    return f"""<h1>{titulo}</h1><p class="sub">Confira e confirme. Nada foi gravado até aqui.</p><div class="tela-da-conferencia">{aviso}{res}
<form class="confirmar" onsubmit="return false"><button type="submit" name="etapa" value="conferir" hidden>Conferir</button><div class="duas-areas">{pub}{rec}</div>{fim}</form></div>"""


UM, LOTE = f"Convocar {NOME}", "Convocar os titulares"
NO_EDITAL = "Definido no Edital, seção 9, «Como será a convocação?»"
PAGINAS = {
    "1-definido-no-edital": tela(UM, resumo(), definida(NO_EDITAL), recebe(), confirmar()),
    "2-primeira-vez-no-gps": tela(UM, resumo(), escolha("GPS", valor="item 7.2"), recebe(), confirmar(livre=True)),
    "3-fora-do-gps": tela(UM, resumo(), escolha("EXTERNO"), recebe(fora=True), confirmar(livre=True)),
    "4-resposta-reaproveitada": tela(UM, resumo(), definida("Item 7.2 do Edital, informado por carlos em 18/12/2026", alterar=True), recebe(), confirmar()),
    "5-titulares": tela(LOTE, resumo(lote=True), definida(NO_EDITAL, lote=True), recebe(lote=True), confirmar(lote=True)),
    "6-falta-o-item": tela(UM, resumo(), escolha("GPS", recusa=True), recebe(), confirmar(livre=True)),
    "7-prazo-curto": tela(UM, resumo(prazo=("quarta-feira, 23/12/2026, às 11h04", "Vence hoje, em 40 minutos."), curto=True), definida(NO_EDITAL), recebe(), confirmar(),
        aviso='<p class="aviso" role="status"><strong>Prazo de 40 minutos.</strong> O prazo começa a contar quando você publicar. Confira se é isso que o Edital manda. <a href="#">Alterar o prazo</a></p>'),
    "8-depois-de-confirmar": f"""<h1>Convocação</h1><p class="contexto-do-recorte">Edital 003/2027 · <strong>{CURSO}</strong> · Lista <strong>Ampla concorrência</strong></p>
<div class="sucesso resultado-curto" role="status"><strong>{NOME} foi convocado e a convocação está publicada.</strong><ul><li>Publicada em 23/12/2026, às 14h32, na 2ª publicação de convocados.</li><li>Prazo para atender: até 30/12/2026, às 18h.</li><li>1 e-mail de aviso na fila de envio.</li></ul><p class="acoes"><a class="acao" href="#">Ver a publicação</a><a class="acao" href="#">Ver esta convocação</a></p></div>""",
    "9-composicao-do-edital": """<h1>Perfis e vagas</h1><p class="sub">Edital em elaboração · Dados comuns a todos os Perfis</p><div class="tela-da-conferencia"><section class="consequencias"><h2>Convocação</h2><form onsubmit="return false">
<p class="campo"><label for="forma">Como a convocação é comunicada</label><select id="forma"><option>Por publicação</option></select></p>
<fieldset class="opcoes escolha-do-veiculo"><legend>Onde a convocação é publicada <span class="obrigatorio" aria-hidden="true">*</span></legend>
<p class="opcao"><input type="radio" name="veiculo" id="v-gps" checked><label for="v-gps"><strong>Na página desta seleção, no GPS</strong><span>A comissão convoca e publica num clique. Ninguém informa o item do Edital a cada chamada.</span></label></p>
<p class="opcao"><input type="radio" name="veiculo" id="v-fora"><label for="v-fora"><strong>Em outro endereço oficial</strong><span>A comissão publica lá e registra no GPS onde e quando.</span></label></p>
<div class="dependentes se-fora"><p class="campo"><label for="end">Endereço que o Edital publica</label><input id="end" placeholder="por exemplo, cefor.ifes.edu.br"></p></div></fieldset></form></section>
<section class="consequencias"><h2>Como sai no Edital</h2><div class="trecho-do-documento"><h3>9. Como será a convocação?</h3><p>A convocação das pessoas classificadas será feita por publicação, na página deste processo seletivo.</p></div></section></div>""",
}

FIM = '<a href="#">Convocação</a> › <span aria-current="page">Conferir</span>'
TRILHA = {"8": (FIM, '<span aria-current="page">Convocação</span>'), "9": (FIM, '<span aria-current="page">Compor o Edital</span>')}
folhas = "\n".join((ESTATICOS / f).read_text() for f in FOLHAS) + (SAIDA / "proposta.css").read_text()
casca = (AQUI / "casca.html").read_text()
for nome, conteudo in PAGINAS.items():
    (SAIDA / f"{nome}.html").write_text(
        casca.replace("@@FOLHAS@@", folhas).replace("@@TITULO@@", f"Protótipo — {nome}").replace("@@CONTEUDO@@", conteudo)
        .replace(*TRILHA.get(nome[0], ("", ""))))
print(len(PAGINAS), "protótipos")
