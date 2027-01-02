"""Os nomes e as frases do Centro de Controle do Edital (136).

**Por que um módulo só** (D-006). Os nomes das fases, dos grupos e dos passos, e as frases que
explicam cada passo, são exatamente o que a validação com operadores vai medir. Trocá-los tem de ser
editar uma tabela, e não caçar texto em template. Por isso `centro.py` conhece só as chaves, e o
template recebe o texto pronto.

**Os textos valem como estão** (138, D-001). São os da versão 2 do protótipo do estudo de 09/11/2026
(`doc/estudo-centro-de-controle-2026-11-09/07-refinamento.md`). Em 10/11/2026 o usuário dispensou a
validação com operadores, pôs o Centro na rota do Edital e aprovou os textos como estão, o que
responde à sétima decisão do estudo (quem aprova os textos pedagógicos). Mudar um nome continua
sendo editar uma tabela daqui.

**O que nenhum texto daqui usa**: «recorte», «faixa» e «geração». A varredura de vocabulário
(`test_vocabulario_da_composicao.py`) exige que a tela defina esses termos no primeiro uso, e ela lê
o template — texto que chega por variável escaparia dela calado. O teste destes conceitos prende a
ausência.

Os nomes simples vêm **antes** do termo do GPS, que continua à vista ("no GPS: emitir a ordem"):
o vocabulário do domínio não é trocado, só deixa de ser a primeira coisa que a pessoa precisa saber.

**Um nome para cada ato, em toda a gestão** (U2 da auditoria de experiência operacional de
17/12/2026, achados B7 e B8; nomes escolhidos pelo usuário em 22/12/2026, registrados em
`doc/decisao-um-nome-para-cada-ato-2026-12-22.md`). O Centro dizia "Classificar a lista", e Minhas
atividades e as telas dos atos diziam "Emitir a ordem". Agora `simples` é o nome do ato em todo
lugar — o Centro, Minhas atividades, o título, o botão, a mensagem de sucesso e "Próximo nesta
lista" —, e o termo do GPS fica só na linha pequena "no GPS: …". `CANAIS`, no fim, faz o mesmo para
as páginas que avisam, comunicam e publicam.
"""

import re

from processo_seletivo.interface import andamento as a

# ---------------------------------------------------------------------------------------------
# As fases e os grupos
# ---------------------------------------------------------------------------------------------

PUBLICACAO, INSCRICOES, AVALIACAO, CLASSIFICACAO = (
    "publicacao",
    "inscricoes",
    "avaliacao",
    "classificacao",
)
RESULTADO, VAGAS, CONVOCACAO, CONCLUSAO = "resultado", "vagas", "convocacao", "conclusao"

#: `(chave, nome, a pergunta que a fase responde)`, na ordem do mapa.
FASES = (
    (PUBLICACAO, "Edital", "O Edital está publicado e vigente?"),
    (INSCRICOES, "Inscrições", "Quem se inscreveu, e o período acabou?"),
    (AVALIACAO, "Avaliação", "As Etapas foram avaliadas e consolidadas?"),
    (CLASSIFICACAO, "Classificação", "Em que ordem cada lista ficou?"),
    (RESULTADO, "Resultado e recursos", "O resultado foi divulgado, e cabe recurso?"),
    (VAGAS, "Vagas", "Quem a lista alcança, e que vaga cada um ocupa?"),
    (CONVOCACAO, "Convocação", "Quem foi chamado, entregou e foi conferido?"),
    (CONCLUSAO, "Conclusão", "Tudo tem desfecho, e o Edital pode ser encerrado?"),
)
CHAVES = tuple(chave for chave, _, _ in FASES)
NOMES = {chave: nome for chave, nome, _ in FASES}
PERGUNTAS = {chave: pergunta for chave, _, pergunta in FASES}
#: O nome no meio de uma frase ("Há algo em aberto em …"): minúsculo, menos "Edital", que é nome
#: do ato e se escreve com maiúscula em todo o sistema.
NA_FRASE = {chave: nome if chave == PUBLICACAO else nome.lower() for chave, nome, _ in FASES}
#: As fases que andam por lista; as outras três são do Edital inteiro.
POR_LISTA = (AVALIACAO, CLASSIFICACAO, RESULTADO, VAGAS, CONVOCACAO)

#: Os grupos só orientam a leitura do mapa, e não mudam regra nenhuma (FR-4708).
GRUPOS = (
    ("Abertura", (PUBLICACAO, INSCRICOES)),
    ("Seleção", (AVALIACAO, CLASSIFICACAO, RESULTADO, VAGAS)),
    ("Ocupação", (CONVOCACAO, CONCLUSAO)),
)

# ---------------------------------------------------------------------------------------------
# O andamento da fase — a primeira leitura
# ---------------------------------------------------------------------------------------------

CONCLUIDA, EM_CURSO, NAO_INICIADA, NAO_SE_APLICA = (
    "concluida",
    "em_curso",
    "nao_iniciada",
    "nao_se_aplica",
)
#: Palavra e sinal, sempre juntos: a cor da folha nunca é a única pista (FR-4748).
ROTULOS = {
    CONCLUIDA: "Concluída",
    EM_CURSO: "Em curso",
    NAO_INICIADA: "Ainda não começou",
    NAO_SE_APLICA: "Não se aplica",
}
#: A forma curta, para a célula da tabela por lista, onde "Ainda não começou" não cabe.
ROTULOS_CURTOS = {**ROTULOS, NAO_INICIADA: "Ainda não"}
SINAIS = {CONCLUIDA: "✓", EM_CURSO: "◐", NAO_INICIADA: "○", NAO_SE_APLICA: "—"}

# ---------------------------------------------------------------------------------------------
# Os passos, na língua de quem conduz
# ---------------------------------------------------------------------------------------------

#: `{tipo do ponto ou natureza da providência: {...}}`. `simples` é o nome do passo para quem
#: conduz; `termo`, o nome no GPS; `curta` fica sempre à vista; `porque` e `ao_confirmar`, só sob
#: demanda (FR-4736, FR-4743).
CONCEITOS = {
    a.RELACAO: {
        "simples": "Congelar a relação",
        "termo": "congelar a relação",
        "curta": "Publica, para cada lista, quem participa do sorteio e com que número — e isso "
        "não muda mais.",
        "porque": "Encerrar as inscrições impede que entre gente nova; congelar a relação antes de "
        "a semente existir impede que alguém a monte já sabendo o resultado.",
        "ao_confirmar": "Irreversível: corrigir exige Retificação e uma relação nova. Congele a "
        "relação de todas as listas do marco antes de obter a semente — depois dela, a relação é "
        "recusada.",
    },
    a.SEMENTE: {
        "simples": "Obter a semente pública",
        "termo": "observar a extração",
        "curta": "Registra os números da extração declarada no Edital (a Loteria Federal, no "
        "certame real). Uma só semente vale para todas as listas.",
        "porque": "Ninguém escolhe a semente: ela vem de uma fonte pública, depois que os "
        "participantes estão fixados. É o que torna o sorteio verificável.",
        "ao_confirmar": "Com a Loteria Federal, só depois da data da extração. Se a fonte não "
        "responde, nada é gravado e se tenta de novo; não se digitam números à mão.",
    },
    a.SORTEIO: {
        "simples": "Realizar o sorteio",
        "termo": "sorteio",
        "curta": "Aplica a semente à lista fixada e produz a ordem dos participantes.",
        "porque": "A mesma lista e a mesma semente dão sempre a mesma ordem: qualquer pessoa pode "
        "reproduzir o resultado no canal público.",
        "ao_confirmar": "Grava a ordem da lista como ato imutável, com página de verificação.",
    },
    a.ORDEM: {
        "simples": "Classificar a lista",
        "termo": "emitir a ordem",
        "curta": "Grava a classificação da lista, pelas notas consolidadas, pesos e desempates do "
        "Edital.",
        "porque": "A ordem é a base do que vem depois: o resultado, o limite de chamada, as vagas "
        "e a convocação a leem.",
        "ao_confirmar": "Irreversível. Se uma nota mudar (um recurso deferido, por exemplo), é "
        "preciso emitir uma ordem nova, com motivo. Numa lista sem inscritos, emitir declara que "
        "ninguém concorreu ali.",
    },
    a.CORTE: {
        "simples": "Definir até quem pode ser convocado",
        "termo": "emitir o corte",
        "curta": "Fixa até que lugar de cada lista as pessoas seguem — para as vagas e para a "
        "reserva, se houver.",
        "porque": "Limita quem passa à análise de documentos e quem disputa as vagas.",
        "ao_confirmar": "Com o prazo de recurso aberto, a recomendação é esperar: um recurso "
        "deferido obrigaria a definir de novo.",
    },
    a.APURACAO: {
        # "Distribuir as vagas entre as listas" sugeria que a comissão reparte as cotas, e quem as
        # reparte é o Edital (escolha do usuário em 22/12/2026). A frase diz quem faz o quê.
        "simples": "Definir quem ocupa cada vaga",
        "termo": "apurar a ocupação",
        "curta": "O GPS aplica a regra do Edital e da lei: cruza ampla concorrência e cotas e "
        "indica que vaga cada pessoa alcançada ocupa, sem contar ninguém duas vezes. A comissão "
        "confere e confirma; não escolhe.",
        "porque": "Quem está bem colocado na ampla ocupa pela ampla, e a vaga da cota passa ao "
        "próximo da cota. A convocação chama quem a apuração indicou.",
        "ao_confirmar": "Uma desistência ou um corte novo tornam a apuração obsoleta, e ela é "
        "refeita.",
    },
    a.RESULTADO: {
        "simples": "Divulgar o resultado",
        "termo": "publicar resultado",
        "curta": "Torna a ordem pública: o preliminar abre o prazo de recurso; o definitivo vem "
        "depois do prazo e dos recursos.",
        "porque": "O definitivo não é pré-requisito do corte, das vagas nem da convocação — mas um "
        "recurso deferido pode mudá-los.",
        "ao_confirmar": "Ato de quem publica resultados, com documento próprio.",
    },
    a.RECURSO: {
        "simples": "Decidir os recursos",
        "termo": "recursos",
        "curta": "Julga os pedidos de revisão feitos no prazo.",
        "porque": "Um recurso deferido pode mudar uma nota, e com ela a ordem, o corte e as vagas.",
        "ao_confirmar": "A decisão é registrada e comunicada; a ordem afetada passa a pedir uma "
        "nova.",
    },
    a.CONVOCACAO: {
        "simples": "Convocar e decidir",
        "termo": "convocação",
        "curta": "Chama, com prazo, quem a apuração indicou, e acompanha cada chamada até o "
        "desfecho.",
        "porque": "É a passagem da classificação para a vaga ocupada. Quem não responde no prazo "
        "tem o não atendimento registrado, e a fila anda.",
        "ao_confirmar": "Convocação, mensagem de convocação e publicação são atos registrados. A "
        "matrícula acontece fora do GPS.",
    },
    a.CONFERIR: {
        "simples": "Conferir os documentos",
        "termo": "conferência documental",
        "curta": "Abre cada documento entregue e o marca como conforme ou pendente, com motivo.",
        "porque": "O GPS só aceita «conforme» de quem abriu o arquivo. Com tudo conforme, "
        "registra-se o desfecho.",
        "ao_confirmar": "A pendência volta ao candidato, que pode reenviar no prazo.",
    },
    # O aviso do passo (171, FR-7323): o e-mail que diz a quem a Etapa restrita alcança que há um
    # passo a mais. Pelo gesto, com prévia, como os outros avisos (FR-1243 da `066`).
    a.AVISAR: {
        "simples": "Avisar quem tem o passo",
        "termo": "aviso do passo",
        "curta": "Manda um e-mail a quem a etapa alcança, com o nome dela e o período.",
        "porque": "O candidato só sabe que tem um passo a mais se alguém disser; o e-mail não diz "
        "a lista, e o acompanhamento explica o resto.",
        "ao_confirmar": "O aviso é gravado e sai pelo despacho; não muda prazo nem situação.",
    },
    a.ETAPA: {
        "simples": "Avaliar a Etapa",
        "termo": "Etapa",
        "curta": "Distribui as inscrições a avaliadores, registra as avaliações e consolida.",
        "porque": "Só a Etapa consolidada alimenta a classificação.",
        "ao_confirmar": "Consolidar fecha os resultados; mudá-los depois é reavaliação, por "
        "recurso.",
    },
}
#: A agenda da Etapa que pede comparecimento (167, T-023). Conceito próprio, e não o da Etapa:
#: montar e publicar a agenda não é avaliar, e a frase da avaliação diria o que ela não faz.
CONCEITOS[a.AGENDA] = {
    "simples": "Montar e publicar a agenda",
    "termo": "agenda",
    "curta": "Dá a cada pessoa que participa da Etapa um dia, um horário e uma banca, e publica a "
    "agenda.",
    "porque": "Sem a agenda publicada, ninguém sabe quando comparecer.",
    "ao_confirmar": "Montar não publica nada, e até a publicação os horários se ajustam à mão. "
    "Publicada, a agenda só muda por remarcação, uma pessoa de cada vez.",
}
#: Os atos da Etapa leem o mesmo conceito: alocar, distribuir, avaliar, consolidar e reavaliar são
#: partes de "avaliar a Etapa", e a frase vale para todos.
for _natureza in (a.ALOCAR, a.DISTRIBUIR, a.AVALIAR, a.CONSOLIDAR, a.REAVALIAR):
    CONCEITOS[_natureza] = CONCEITOS[a.ETAPA]

#: Os atos cujo nome no GPS é jargão: a providência mostra primeiro o nome simples, e o do GPS
#: depois, como "no GPS: …" (FR-4729). Desde a U2 (22/12/2026) o nome da relação é o próprio termo:
#: ela continua aqui, para que toda frase da derivação vire o nome, e `repete_o_termo` tira o
#: "no GPS: congelar a relação", que repetiria o título.
JARGAO = frozenset({a.RELACAO, a.SEMENTE, a.ORDEM, a.CORTE, a.APURACAO})


def repete_o_termo(chave):
    """O nome escolhido é o próprio termo do GPS: o "no GPS: …" só repetiria o título."""
    dados = CONCEITOS[chave]
    return dados["termo"].lower() == dados["simples"].lower()


#: **Os atos da vaga sem quem a ocupe já têm nome próprio** (155, FR-6321, UX-602), e não são a
#: apuração: a derivação os põe na natureza dela só para que caiam na fase das vagas. Trocá-los
#: pelo nome simples da apuração fazia o Centro anunciar o nome da apuração, com
#: a frase de quem apura, para quem ia declarar a vaga não preenchida — e, para quem elabora, a
#: mesma frase no lugar da Retificação (problema novo N-01 da reavaliação de 12/11/2026). Os nomes
#: são os da derivação (`andamento.py`), que não pode importar este módulo.
CONCEITOS_DE_ATO = {
    a.PROXIMA_FAIXA: {
        "simples": a.PROXIMA_FAIXA,
        "termo": "pedir a continuação do corte",
        "curta": "Chama mais pessoas da lista, pelo número de vagas a ocupar.",
        "porque": "Quem já podia ser chamado foi chamado, e ainda há vaga. Sem isto, não há quem "
        "convocar.",
        "ao_confirmar": "O déficit apurado fica registrado como causa. O que já foi definido não é "
        "revogado, e ninguém é convocado por este ato.",
    },
    "Destinar à ampla concorrência": {
        "simples": "Destinar à ampla concorrência",
        "termo": "destinar à ampla concorrência",
        "curta": "Leva à ampla concorrência a vaga reservada que ninguém mais pode ocupar, como o "
        "Edital declara.",
        "porque": "A apuração não move a vaga sozinha: sem a destinação, ela continua parada na "
        "reserva, e a próxima pessoa da ampla não pode ser chamada.",
        "ao_confirmar": "Passa pela conferência antes de ser registrada. Desfazer é ato "
        "contrário, com motivo, enquanto ninguém tiver sido chamado para ela.",
    },
    "Declarar a vaga não preenchida": {
        "simples": "Declarar a vaga não preenchida",
        "termo": "declarar a vaga não preenchida",
        "curta": "Registra, com fundamento, que a vaga reservada fica sem ocupante: ninguém mais "
        "pode ocupá-la, e o Edital não declara para onde ela vai.",
        "porque": "Sem a declaração, a vaga continua contando como a ocupar, e a fase das vagas "
        "não se fecha.",
        "ao_confirmar": "Passa pela conferência antes de ser registrada. Desfazer é ato "
        "contrário, com motivo.",
    },
    "Retificar o Edital para declarar a reversão": {
        "simples": "Retificar o Edital para declarar a reversão",
        "termo": "retificar o Edital",
        "curta": "Abre a Retificação que publica para onde vai a vaga reservada que ficar sem "
        "ocupante.",
        "porque": "Sem a reversão publicada no Edital, a vaga não passa à ampla concorrência.",
        "ao_confirmar": "A Retificação segue o fluxo de aprovação e publicação do Edital.",
    },
}


#: **Os atos que encerram chamadas não chamam ninguém.** A natureza deles é a da convocação, para
#: que caiam na fase dela, e o Centro os explicava com "Chama, com prazo, quem a apuração indicou":
#: o não atendimento tinha ganhado uma nota (achado 25 do estudo de 11/11/2026), e a frase errada
#: continuava logo abaixo dela e voltou na renúncia. O nome do ato traz a contagem, e por isso se
#: reconhece pelo começo. Os nomes são os da derivação (`andamento.py`).
CONCEITOS_POR_COMECO = (
    (
        re.compile(r"Registrar (a|\d+) renúncias? à vaga"),
        {
            "simples": "Registrar a renúncia à vaga",
            "termo": "registro da renúncia",
            "curta": "Dá efeito à renúncia que a pessoa confirmou no portal: a chamada se encerra "
            "e a vaga fica livre.",
            "porque": "A renúncia já é definitiva para a pessoa, mas a vaga só volta à fila com o "
            "registro.",
            "ao_confirmar": "Passa pela conferência, que diz o que se encerra em cada lista. "
            "Chamar a próxima pessoa é outro ato.",
        },
    ),
    (
        re.compile(r"Confirmar \d+ vagas?"),
        {
            "simples": "Confirmar vagas",
            "termo": "registro do aceite",
            "curta": "Registra o aceite de quem já teve tudo conferido, e a vaga fica confirmada.",
            "porque": "Conferir os documentos não confirma a vaga: é o registro que a confirma, "
            "e a pessoa espera por ele.",
            "ao_confirmar": "Passa pela conferência, com o nome de cada pessoa e o que ela vai "
            "ler. Há um registro por convocação.",
        },
    ),
    (
        # **Só a decisão de convocação**: "Decidir recursos" também começa por "Decidir", e o Centro
        # o explicava como desfecho de chamada (simulação do Edital com cotas, 27/12/2026).
        re.compile(r"Registrar o desfecho de |Decidir 1 convocação|Decidir, "),
        {
            "simples": "Registrar o desfecho",
            "termo": "desfecho",
            "curta": "Diz como cada uma dessas convocações terminou, com o fundamento que a pessoa "
            "vai ler.",
            "porque": "Sem o desfecho, a pessoa não sabe o resultado, e a vaga nem se confirma nem "
            "volta à fila.",
            "ao_confirmar": "Passa pela conferência antes de ser registrado, e há um desfecho por "
            "convocação.",
        },
    ),
    (
        re.compile(r"Registrar o não atendimento de "),
        {
            "simples": "Registrar o não atendimento",
            "termo": "não atendimento",
            "curta": "Encerra as convocações de quem nada enviou até o vencimento.",
            "porque": "O vencimento não encerra a chamada sozinho: é o registro que libera a vaga.",
            "ao_confirmar": "Passa pela conferência, com o nome de cada pessoa alcançada.",
        },
    ),
)


def conceito(chave):
    return CONCEITOS.get(chave)


def conceito_da_providencia(natureza, ato):
    """O conceito do ato, quando ele tem nome próprio; senão, o da natureza."""
    if ato in CONCEITOS_DE_ATO:
        return CONCEITOS_DE_ATO[ato]
    return next(
        (dados for comeco, dados in CONCEITOS_POR_COMECO if comeco.match(ato)), conceito(natureza)
    )


def nome_do_corte(avanca):
    """O nome do corte: "Definir quem avança" quando ele alimenta uma Etapa (267, FR-17108)."""
    return "Definir quem avança" if avanca else CONCEITOS[a.CORTE]["simples"]


def ato_simples(natureza, ato, avanca=False):
    """O nome do ato na língua de quem conduz: "Classificar a lista", e não "Emitir a ordem".

    Só o jargão muda (FR-4729); os demais atos já se chamam como quem os pratica os chama. Uma
    função só, lida pela providência, pela tabela da fase e pela linha de cada lista — com três
    cópias, uma natureza nova entrava no jargão de uma e não das outras.
    """
    if ato in CONCEITOS_DE_ATO:
        return ato
    if ato == a.SUCEDER_APURACAO:
        # Era "Definir" no Centro, "Redefinir" na classificação e "Atualizar" nas vagas (290).
        return "Atualizar quem ocupa cada vaga"
    if natureza in JARGAO:
        simples = nome_do_corte(avanca) if natureza == a.CORTE else CONCEITOS[natureza]["simples"]
        # A frase que já fala com o verbo do nome fica inteira (U2): "Congelar a relação sucessora"
        # e "Classificar a lista, declarando que ninguém concorreu nela" dizem o nome e o que ele
        # tem a mais, e trocá-las pelo nome só perderia o resto (FR-4672 da `135`).
        return ato if ato.split(" ", 1)[0] == simples.split(" ", 1)[0] else simples
    return ato


# ---------------------------------------------------------------------------------------------
# As frases fixas da página
# ---------------------------------------------------------------------------------------------

#: O "Por que esta" de cada regra do destaque (D-005).
PORQUE_UNICA = "É a única ação sua disponível agora."
#: Há outras, e elas são condicionais: estão logo abaixo, em "Se for preciso" (290).
PORQUE_UNICA_NECESSARIA = "É a única ação sua que o andamento pede agora."
PORQUE_DESTRAVA_UMA = "É a que destrava os próximos passos. A outra ação sua corre em paralelo e "
PORQUE_DESTRAVA_UMA += "não segura nada."
PORQUE_DESTRAVA_VARIAS = "É a que destrava os próximos passos. As outras correm em paralelo e não "
PORQUE_DESTRAVA_VARIAS += "seguram nada."
#: Sem destaque, com mais de uma ação sua (FR-4724, revista pela 262). O número está no subtítulo.
SEM_DESTAQUE = "Todas já podem ser feitas, em qualquer ordem."
#: A Avaliação que o sorteio não lê (D-008).
PARALELA = (
    "Paralela ao sorteio: congelar a relação, obter a semente e sortear não dependem desta Etapa."
)
RETIFICACAO_EM_CURSO = "Retificação em curso — ela pode mudar datas, vagas ou regras."
CONCLUSAO_PRONTA = "Listas concluídas — o encerramento é do Gestor"
CONCLUSAO_DEPOIS = "Depois das convocações"
#: Com a primeira pessoa apta, a passagem ao setor começou (218, FR-12253): a fase dizia "Ainda não
#: começou" ao lado de uma ação da própria presidência.
CONCLUSAO_COM_APTAS = "Há pessoas aptas para formalização"
MATRICULA_FORA = "A matrícula acontece fora do GPS."
#: O limite da responsabilidade do GPS na passagem ao setor (153, FR-6120). Sem "encaminhado",
#: "entregue" nem "recebido": o GPS afirma só o que ele fez (a decisão de terminologia da `117`).
LIMITE_DA_PASSAGEM = (
    "O GPS termina ao disponibilizar os documentos ao setor. A matrícula, a bolsa ou o contrato "
    "acontecem fora do GPS, e ele não registra o recebimento."
)

# ---------------------------------------------------------------------------------------------
# Os nomes das páginas que avisam, comunicam e publicam (U2, B8)
# ---------------------------------------------------------------------------------------------

#: **O nome diz o canal e o peso** (escolha do usuário em 22/12/2026). "Aviso" é o e-mail de
#: cortesia, "comunicado" é o texto na página pública, e "publicação" é o documento oficial. Antes,
#: seis nomes parecidos — e só o aviso e o comunicado tinham a diferença escrita. Os templates os
#: leem por `{% nome_da_pagina "…" %}`, e o código pela chave: trocar um nome é editar esta tabela.
#: A mensagem de convocação mora no vocabulário do canal (`MENSAGEM`, em
#: `convocacao/domain/vocabulario_do_canal.py`), que já era a fonte única das frases da comunicação.
CANAIS = {
    "avisos": "Avisos por e-mail aos candidatos",
    "comunicados": "Comunicados na página do Edital",
    "convocados": "Publicação da lista de convocados",
    "inscricoes": "Publicações das inscrições",
    "resultados": "Publicação dos resultados",
}
