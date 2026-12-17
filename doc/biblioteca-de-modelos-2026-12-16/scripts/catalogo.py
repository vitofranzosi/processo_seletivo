"""O catálogo da biblioteca: cada modelo, o edital que o sustenta e as decisões que o completam.

É a fonte única de `transformar.py`, de `construir_biblioteca.py`, de `validar_biblioteca.py` e do
catálogo em prosa (`gerar_catalogo.py`): o que a pessoa lê no catálogo é o que o roteiro executou.

**As decisões têm três naturezas, e cada uma diz a sua:**

- `do_edital` — o edital de referência escreve a regra; a decisão só a traduz. Cita o item.
- `interpretacao` — o edital sustenta a decisão, mas não a escreve com estas palavras. É o que a
  revisão de domínio precisa conferir primeiro.
- `do_gps` — o GPS exige um valor que nenhum edital do Cefor declara (hora de Evento, fonte pública
  do sorteio). O valor é o neutro ou o único que o sistema aceita, e é para rever.
"""

VERSAO_DA_BIBLIOTECA = "1.0.0"

# A hora que o edital não diz (183, D-006; achado A-1). O dia inteiro: é a resposta que não
# encurta prazo nenhum. O Edital derivado a herda, e a lista de revisão aponta cada Evento.
DIA_INTEIRO = {"inicio": "00:00", "fim": "23:59"}

MODELOS = [
    {
        "slug": "ingresso-por-sorteio-sem-reserva",
        "base": {"codigo": "BIBLIOTECA-M01", "numero": "M01"},
        "nome": "Ingresso em curso por sorteio, sem reserva de vagas",
        "categoria": "ESTUDANTES",
        "familia": "E1",
        "finalidade": (
            "Oferta de vagas em cursos de formação inicial e continuada, de idiomas ou de vagas "
            "remanescentes, em que todos concorrem na mesma lista. A ordem sai de um sorteio "
            "público e só a documentação dos sorteados é analisada, até completar as vagas e os "
            "suplentes de chamada imediata."
        ),
        "referencia": "58/2026",
        "extracao": "extracoes/edital-058-2026.json",
        "comparados": ["125/2024", "5/2026", "1/2025", "59/2026", "77/2026", "78/2026", "158/2024"],
        "transformacao": {},
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "ilimitado",
            "etapas": {"et-analise-documental": {"eliminatoria": "sim", "classificatoria": "nao"}},
        },
        "composicao": "sorteio_sem_reserva",
        "decisoes_de_composicao": [
            {
                "o_que": "Cadastro de reserva dos Perfis",
                "valor": "Ilimitado",
                "natureza": "interpretacao",
                "fundamento": (
                    "Itens 6.9 e 6.11: os suplentes são chamados pela ordem do sorteio, sem número "
                    "máximo, inclusive em nova oferta dentro da validade. O edital não usa a "
                    "expressão «cadastro de reserva»."
                ),
            },
            {
                "o_que": "Análise documental dos sorteados",
                "valor": "Etapa decisória (Deferida/Indeferida), eliminatória e não classificatória",
                "natureza": "do_edital",
                "fundamento": "Itens 6.3 e 6.7: a documentação incompleta indefere e chama o próximo.",
            },
            {
                "o_que": "Forma da ordem",
                "valor": "Sorteio, um marco por curso",
                "natureza": "do_edital",
                "fundamento": "Item 6.3: o sorteio determina a ordem de classificação dos candidatos.",
            },
            {
                "o_que": "Fonte da semente do sorteio",
                "valor": (
                    "Loteria Federal: a primeira extração de quarta ou sábado depois do fim das inscrições"
                ),
                "natureza": "do_gps",
                "fundamento": (
                    "O edital sorteia com software próprio e semente local (item 6.2). O GPS só "
                    "sorteia com semente de fonte pública externa declarada no Edital, posterior ao "
                    "congelamento da relação de participantes, e a Loteria Federal é a única fonte "
                    "de produção. A extração é de cada certame: não acompanha o modelo."
                ),
            },
            {
                "o_que": "Corte do sorteio",
                "valor": (
                    "Alvo: as vagas do curso; excedente: 30; governa a análise documental; admite continuação"
                ),
                "natureza": "do_edital",
                "fundamento": (
                    "Item 6.3 (analisa-se até o número de vagas, e o próximo a cada indeferimento) "
                    "e item 6.10 (até 30 suplentes por código para chamada imediata)."
                ),
            },
            {
                "o_que": "Recurso do resultado do sorteio e da análise documental",
                "valor": "Admite, por 3 dias corridos contados da divulgação",
                "natureza": "interpretacao",
                "fundamento": (
                    "Item 7.1 (cabe recurso quanto ao resultado preliminar) e Anexo I, linhas 7 e "
                    "8: o resultado sai num dia e o período de recurso vai até três dias depois. "
                    "O edital não escreve o prazo em dias; o número sai do cronograma."
                ),
            },
            {
                "o_que": "Forma de convocação",
                "valor": "Por publicação",
                "natureza": "interpretacao",
                "fundamento": (
                    "Item 6.11: a convocação é publicada no sítio do processo seletivo. O item 8.3 "
                    "prevê e-mail só para a regularização do indeferido."
                ),
            },
        ],
        "revisar_sempre": [
            "Cursos (Perfis), vagas e requisitos de cada um",
            "Todas as datas e horas do Cronograma, inclusive o início de cada turma",
            "A extração da Loteria Federal do sorteio (o modelo não a traz)",
            "Os textos de «Informações gerais» (descrição e matriz de cada curso) e os contatos",
            "O comprovante eleitoral cita a eleição de 2024",
        ],
        "limitacoes": [
            "O alistamento militar, exigido só de candidatos do sexo masculino, não entra: o GPS "
            "só admite condição em documento da convocação (achado A-2).",
            "As turmas de um mesmo curso (1ª e 2ª, com vagas próprias) não têm representação: o "
            "Perfil guarda o total do curso, e as turmas aparecem só como Eventos de início.",
            "O Requerimento de Matrícula entra como documento exigido, e não pelo Requerimento nativo do GPS.",
        ],
    },
    {
        "slug": "chamada-publica-por-sorteio",
        "base": {"codigo": "BIBLIOTECA-M02", "numero": "M02"},
        "nome": "Chamada pública com cadastro por sorteio e documentos na convocação",
        "categoria": "ESTUDANTES",
        "familia": "E1b",
        "finalidade": (
            "Chamada pública para preencher vagas remanescentes de um curso por um cadastro "
            "sorteado. A inscrição não pede documento nenhum; a ordem sai de um sorteio público, "
            "e os documentos da matrícula são entregues só por quem é convocado, na ordem "
            "sorteada, até as vagas se completarem."
        ),
        "referencia": "69/2026",
        "extracao": "extracoes/edital-069-2026.json",
        "comparados": ["76/2026", "3/2026", "97/2025", "141/2024", "71/2024"],
        "transformacao": {},
        "decisoes": {"horas": DIA_INTEIRO, "reserva": "ilimitado"},
        "composicao": "chamada_publica_por_sorteio",
    },
    {
        "slug": "ingresso-por-sorteio-com-reserva",
        "base": {"codigo": "BIBLIOTECA-M03", "numero": "M03"},
        "nome": "Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação",
        "categoria": "ESTUDANTES",
        "familia": "E2",
        "finalidade": (
            "Oferta de vagas em especialização ou aperfeiçoamento, por polo, com reserva para "
            "pessoas com deficiência e para pretos, pardos e indígenas. A ordem sai de um sorteio"
            " público em cada lista; depois vêm a análise documental dos sorteados, a verificação"
            " da condição de pessoa com deficiência e a heteroidentificação, com resultado e "
            "recurso próprios."
        ),
        "referencia": "28/2026",
        "extracao": "extracoes/edital-028-2026.json",
        "comparados": ["149/2024", "35/2026", "57/2026", "102/2026", "63/2022"],
        "transformacao": {
            "corrigir_datas": {"ev-02.inicio": "2026-04-07", "ev-10.inicio": "2026-06-12"},
            "remover_eventos": ["ev-17"],
        },
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "ilimitado",
            "etapas": {
                "et-documental": {"eliminatoria": "sim", "classificatoria": "nao"},
                "et-autodeclaracao-ppi": {"eliminatoria": "sim", "classificatoria": "nao"},
                "et-verificacao-pcd": {"eliminatoria": "sim", "classificatoria": "nao"},
            },
        },
        "composicao": "sorteio_com_reserva",
    },
    {
        "slug": "ingresso-por-titulos-com-reserva",
        "base": {"codigo": "BIBLIOTECA-M04", "numero": "M04"},
        "nome": "Ingresso em curso por análise de títulos, com reserva de vagas",
        "categoria": "ESTUDANTES",
        "familia": "E3",
        "finalidade": (
            "Oferta de vagas em especialização, por polo, em que os candidatos são classificados "
            "pela pontuação de um barema de títulos e experiência, com reserva para pessoas com "
            "deficiência e para pretos, pardos e indígenas, análise documental e "
            "heteroidentificação."
        ),
        "referencia": "154/2025",
        "extracao": "extracoes/edital-154-2025.json",
        "comparados": ["56/2024", "24/2026"],
        "transformacao": {},
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "ilimitado",
            "etapas": {
                "et-titulos": {"eliminatoria": "nao", "classificatoria": "sim"},
                "et-documental": {"eliminatoria": "sim", "classificatoria": "nao"},
                "et-heteroidentificacao": {"eliminatoria": "sim", "classificatoria": "nao"},
                "et-pcd": {"eliminatoria": "sim", "classificatoria": "nao"},
            },
        },
        "composicao": "titulos_com_reserva",
    },
    {
        "slug": "bolsistas-por-titulos-e-entrevista",
        "base": {"codigo": "BIBLIOTECA-M05", "numero": "M05"},
        "nome": "Seleção de bolsistas por títulos e entrevista, com vagas por código",
        "categoria": "BOLSISTAS",
        "familia": "B1",
        "finalidade": (
            "Seleção de bolsistas para funções com número certo de vagas por código (orientador, "
            "coordenador, equipe de apoio). A Prova de Títulos, com barema, escolhe quem vai à "
            "Entrevista; a nota final é a média das duas, e a lista final se limita a quem foi "
            "entrevistado."
        ),
        "referencia": "14/2026",
        "extracao": "extracoes/edital-014-2026.json",
        "comparados": [
            "146/2025",
            "74/2025",
            "59/2025",
            "61/2026",
            "44/2025",
            "36/2026",
            "122/2022",
        ],
        "transformacao": {"ajustar_etapas": {"et-titulos": {"eliminatoria": False}}},
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "limitado",
            "etapas": {"et-entrevista": {"eliminatoria": "nao", "classificatoria": "sim"}},
        },
        "composicao": "titulos_e_entrevista",
    },
    {
        "slug": "cadastro-de-reserva-por-titulos-com-reserva-de-vagas",
        "base": {"codigo": "BIBLIOTECA-M06", "numero": "M06"},
        "nome": "Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação",
        "categoria": "TUTORES",
        "familia": "B2",
        "finalidade": (
            "Cadastro de reserva de tutores, mediadores ou orientadores, sem vagas imediatas. "
            "Depois da análise documental, a Prova de Títulos classifica por barema; a reserva de"
            " vagas se aplica pela ordem de convocação (1ª ampla, 2ª PcD, 3ª PPIQ…), e os "
            "candidatos pretos e pardos passam por entrevista de verificação."
        ),
        "referencia": "89/2026",
        "extracao": "extracoes/edital-089-2026.json",
        "comparados": [
            "90/2026",
            "140/2025",
            "33/2026",
            "173/2025",
            "94/2026",
            "161/2025",
            "123/2022",
        ],
        "transformacao": {},
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "ilimitado",
            "etapas": {
                "et-analise-documental": {"classificatoria": "nao"},
                "et-prova-de-titulos": {"eliminatoria": "nao"},
                "et-verificacao-pp": {"eliminatoria": "sim", "classificatoria": "nao"},
            },
        },
        "composicao": "cadastro_por_titulos_com_reserva",
    },
    {
        "slug": "cadastro-de-reserva-com-prova-didatica",
        "base": {"codigo": "BIBLIOTECA-M07", "numero": "M07"},
        "nome": "Cadastro de reserva de professores por títulos e prova de desempenho didático",
        "categoria": "BOLSISTAS",
        "familia": "B3",
        "finalidade": (
            "Cadastro de reserva de professores, por disciplina. A Prova de Títulos (peso 4) "
            "escolhe quem faz a Prova de Desempenho Didático (peso 6, com nota mínima); a nota "
            "final é a média ponderada das duas. A reserva de vagas se aplica pela ordem de "
            "convocação, com entrevista de verificação para pretos e pardos."
        ),
        "referencia": "114/2026",
        "extracao": "extracoes/edital-114-2026.json",
        "comparados": ["91/2026", "32/2026", "6/2026", "138/2025", "98/2026"],
        "transformacao": {},
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "ilimitado",
            "etapas": {
                "et-analise-documental": {"classificatoria": "nao"},
                "et-prova-de-titulos": {"eliminatoria": "nao"},
                "et-verificacao-pp": {"eliminatoria": "sim", "classificatoria": "nao"},
            },
        },
        "composicao": "cadastro_com_prova_didatica",
    },
    {
        "slug": "bolsista-por-carta-e-entrevista",
        "base": {"codigo": "BIBLIOTECA-M08", "numero": "M08"},
        "nome": "Seleção de bolsista de pesquisa ou extensão por carta e entrevista",
        "categoria": "BOLSISTAS",
        "familia": "B4",
        "finalidade": (
            "Seleção simplificada de bolsista de iniciação à extensão ou à pesquisa. O candidato "
            "envia uma carta de apresentação e os comprovantes dos requisitos, e a classificação "
            "sai de uma entrevista pontuada por critérios, sem etapa de títulos nem fase de "
            "recurso."
        ),
        "referencia": "47/2025",
        "extracao": "extracoes/edital-047-2025.json",
        "comparados": ["31/2024", "1/2026"],
        "transformacao": {},
        "decisoes": {
            "horas": DIA_INTEIRO,
            "reserva": "ilimitado",
            "etapas": {"et-entrevista": {"eliminatoria": "nao"}},
        },
        "composicao": "carta_e_entrevista",
    },
]


# -------------------------------------------------------------------------------------------------
# O que cada modelo decide além do arquivo, o que sempre se revê e o que ele não representa.
# Em bloco próprio para a lista acima continuar legível; `MODELOS` é completado logo abaixo.
# -------------------------------------------------------------------------------------------------

VALIDADO = "Validado com limitações documentadas"
AGUARDA = "Aguardando revisão de domínio"

HORA = {
    "o_que": "Hora dos Eventos que o edital publica só com a data",
    "valor": "Início às 00h00 e término às 23h59 (o dia inteiro)",
    "natureza": "do_gps",
    "fundamento": (
        "O GPS exige hora em todo Evento, e o cronograma do Cefor quase nunca a escreve (achado "
        "A-1 da importação). O dia inteiro é a resposta que não encurta prazo nenhum."
    ),
}
LOTERIA = {
    "o_que": "Fonte da semente do sorteio",
    "valor": "Loteria Federal: a primeira extração de quarta ou sábado depois do fim das inscrições",
    "natureza": "do_gps",
    "fundamento": (
        "O edital sorteia com software próprio e semente local. O GPS só sorteia com semente de "
        "fonte pública externa declarada no Edital, posterior ao congelamento da relação de "
        "participantes, e a Loteria Federal é a única fonte de produção. A extração é de cada "
        "certame: não acompanha o modelo."
    ),
}
CONVOCA_POR_PUBLICACAO = {
    "o_que": "Forma de convocação",
    "valor": "Por publicação",
    "natureza": "interpretacao",
    "fundamento": (
        "O edital publica resultados e convocações na página do processo seletivo, e não declara "
        "com estas palavras a forma. O GPS exige a declaração de todo Perfil que corta."
    ),
}
RESERVA_POR_ORDEM = [
    {
        "o_que": "Reserva de vagas",
        "valor": (
            "Quatro listas por código (ampla, PcD, PPIQ e PTT), sem vaga imediata, e sequência de "
            "convocação de 50 posições, que recomeça da primeira"
        ),
        "natureza": "interpretacao",
        "fundamento": (
            "Item 12.2: tabela de 50 posições (1ª ampla, 2ª PcD, 3ª PPIQ…, 50ª PTT), transcrita "
            "posição a posição. O edital não diz o que acontece depois da 50ª: «recomeça» é "
            "interpretação. As posições que o edital dá a indígenas (9ª e 39ª) e a quilombolas "
            "(26ª) viram PPIQ, porque o GPS tem uma lista só para as três."
        ),
    },
    {
        "o_que": "Entrevista de verificação da autodeclaração (pretos e pardos)",
        "valor": (
            "Etapa restrita à lista PPIQ; indeferido sai da reserva e segue na ampla; ausente é "
            "eliminado; convocação, resultado preliminar, recurso e resultado final próprios"
        ),
        "natureza": "do_edital",
        "fundamento": (
            "Itens 4.11 (o indeferido concorre só à ampla concorrência) e 4.13 (o não "
            "comparecimento desclassifica), e as linhas da verificação no Anexo I."
        ),
    },
]

DETALHES = {
    "ingresso-por-sorteio-sem-reserva": {"situacao": VALIDADO},
    "chamada-publica-por-sorteio": {
        "situacao": VALIDADO,
        "decisoes_de_composicao": [
            {
                "o_que": "Cadastro de reserva do Perfil",
                "valor": "Ilimitado",
                "natureza": "interpretacao",
                "fundamento": (
                    "Itens 7.1 e 7.2: o sorteio classifica o cadastro, e os suplentes são "
                    "convocados enquanto houver vaga e prazo no calendário acadêmico. O edital "
                    "não diz o tamanho do cadastro."
                ),
            },
            {
                "o_que": "Forma da ordem e corte",
                "valor": (
                    "Sorteio; alvo: as vagas remanescentes; sem excedente; não governa Etapa; "
                    "admite continuação"
                ),
                "natureza": "do_edital",
                "fundamento": "Itens 4.1 e 7.1 a 7.3: a ordem é a do sorteio, e as vagas não "
                "ocupadas são preenchidas pela convocação de suplentes.",
            },
            {
                "o_que": "Recurso contra o resultado do sorteio",
                "valor": "Não admite",
                "natureza": "do_edital",
                "fundamento": "O edital não prevê recurso; só a impugnação do próprio edital (item 8.2).",
            },
            LOTERIA,
            {
                "o_que": "Forma de convocação",
                "valor": "Por publicação",
                "natureza": "do_edital",
                "fundamento": "Item 7.2: os suplentes são convocados por publicação no sítio do Cefor.",
            },
            HORA,
        ],
        "revisar_sempre": [
            "O curso, as vagas remanescentes e o edital de onde elas vêm",
            "Todas as datas do Cronograma e o horário de entrega dos documentos",
            "A extração da Loteria Federal do sorteio (o modelo não a traz)",
            "A lista de documentos da matrícula: o edital de origem traz duas versões dela",
            "Se as reservas de vagas do edital de origem das vagas se aplicam à chamada",
        ],
        "limitacoes": [
            "A reclassificação de quem perde o prazo de entrega (volta a ser convocado depois de "
            "esgotada a lista, item 6.3) não tem representação: fica só no texto.",
            "A entrega presencial de documentos, inclusive por procurador, é conduzida fora do "
            "sistema ou pelos documentos da convocação; o modelo os traz como documentos da "
            "convocação.",
        ],
    },
    "ingresso-por-sorteio-com-reserva": {
        "situacao": VALIDADO,
        "decisoes_de_composicao": [
            {
                "o_que": "Datas que o edital de origem traz com o ano errado",
                "valor": "Início das inscrições e resultado dos recursos corrigidos para 2026",
                "natureza": "interpretacao",
                "fundamento": (
                    "O Anexo I escreve 07/04/2025 e 12/06/2025 num cronograma de 2026. A extração "
                    "guarda o erro; o arquivo-modelo usa o ano das linhas vizinhas antes de "
                    "deslocar o calendário. O Evento «Início das aulas», com duas datas em duas "
                    "versões do anexo, não entra."
                ),
            },
            {
                "o_que": "Cadastro de reserva dos Perfis",
                "valor": "Ilimitado",
                "natureza": "interpretacao",
                "fundamento": "Item 8.11: os suplentes são chamados pela ordem do sorteio, sem "
                "número máximo. O edital não usa a expressão «cadastro de reserva».",
            },
            {
                "o_que": "Forma da ordem e corte",
                "valor": (
                    "Sorteio em cada lista; alvo: a linha do quadro de vagas; excedente: 15; "
                    "governa a análise documental; admite continuação"
                ),
                "natureza": "do_edital",
                "fundamento": "Itens 8.3, 8.6 e 8.7 a 8.9 (um sorteio da ampla com todos e, em "
                "seguida, o das reservas) e item 8.12 (até 15 suplentes por código de vaga).",
            },
            {
                "o_que": "Reversão de vagas",
                "valor": "Por esgotamento: a vaga reservada vai à ampla do mesmo polo quando a "
                "lista não tem aprovados",
                "natureza": "do_edital",
                "fundamento": "Item 4.3: «havendo ausência de candidatos aprovados».",
            },
            {
                "o_que": "Análise documental, verificação da autodeclaração e verificação PcD",
                "valor": "Três Etapas decisórias, eliminatórias e não classificatórias",
                "natureza": "interpretacao",
                "fundamento": "Itens 6, 7 e 8.3. O edital descreve os três procedimentos e não "
                "usa as palavras «eliminatória» e «classificatória».",
            },
            {
                "o_que": "Verificação da autodeclaração (PPI)",
                "valor": (
                    "Etapa restrita à lista PPI; indeferido ou ausente sai da reserva e segue na "
                    "ampla; convocação, resultado preliminar, recurso e resultado próprios"
                ),
                "natureza": "do_edital",
                "fundamento": "Itens 6.9.15 e 8.10, e as linhas 11 a 15 do Anexo I.",
            },
            {
                "o_que": "Verificação da elegibilidade às vagas de pessoas com deficiência",
                "valor": "Etapa restrita à lista PcD, com os rótulos «Elegível» e «Não elegível»; "
                "o não elegível sai da reserva e segue na ampla",
                "natureza": "interpretacao",
                "fundamento": "Itens 7.2 e 7.3 (a equipe verifica a elegibilidade) e 4.3.1 (quem "
                "concorre à reserva concorre também à ampla). O edital não escreve o efeito.",
            },
            {
                "o_que": "Recurso do resultado do sorteio e da análise documental",
                "valor": "Admite, por 2 dias corridos contados da divulgação",
                "natureza": "interpretacao",
                "fundamento": "Item 9.1 e Anexo I, linhas 8 e 9: o número sai do cronograma.",
            },
            LOTERIA,
            CONVOCA_POR_PUBLICACAO,
            HORA,
        ],
        "revisar_sempre": [
            "Polos (Perfis) e o quadro de vagas de cada lista em cada polo",
            "Percentuais e a norma que fundamenta cada reserva",
            "Todas as datas do Cronograma, sobretudo as da verificação da autodeclaração",
            "A extração da Loteria Federal do sorteio (o modelo não a traz)",
            "Os textos de «Informações gerais» (matriz curricular) e os contatos",
            "O comprovante eleitoral cita a eleição de 2024",
            "O nome da Etapa de verificação usa a palavra «heteroidentificação», que o candidato lê",
        ],
        "limitacoes": [
            "O alistamento militar e os dois documentos exigidos só de candidatos indígenas não "
            "entram: o GPS só admite condição em documento da convocação (achado A-2).",
            "A regra de unanimidade da comissão de verificação não foi configurada: o edital de "
            "referência não diz quantos membros avaliam cada candidato.",
            "A ampla concorrência não é lista com nome neste edital: o GPS avisa que as duas "
            "Modalidades contam como reservadas, que é o que o edital quer.",
            "A sequência de convocação das vagas que surgirem depois não é declarada pelo edital.",
        ],
    },
    "ingresso-por-titulos-com-reserva": {
        "situacao": AGUARDA,
        "decisoes_de_composicao": [
            {
                "o_que": "Quadro de vagas de cada polo",
                "valor": "27 de ampla concorrência, 3 PcD e 10 PPI (40 vagas)",
                "natureza": "interpretacao",
                "fundamento": (
                    "O edital reparte cada polo em duas partes — público geral (25, 2 e 9) e "
                    "professores da SECTI (2, 1 e 1) — e o GPS não tem como reservar vagas de um "
                    "Perfil a um público. O quadro do modelo soma as duas partes: as listas ficam "
                    "certas, e a reserva da SECTI se perde. **É a decisão que a revisão de "
                    "domínio precisa tomar**: somar, ou abrir dois Perfis por polo."
                ),
            },
            {
                "o_que": "Forma da ordem e corte",
                "valor": (
                    "Pontuação da Prova de Títulos (peso 1); alvo: a linha do quadro; governa a "
                    "análise documental; admite continuação"
                ),
                "natureza": "interpretacao",
                "fundamento": "Itens 6.1 a 6.3 (classificação pela pontuação, de 0 a 100) e 11.2 "
                "(«próximo suplente»). O edital não diz quantos suplentes.",
            },
            {
                "o_que": "Desempate",
                "valor": "1º maior experiência profissional no perfil, em meses; 2º o mais idoso",
                "natureza": "do_edital",
                "fundamento": "Item 6.4. Os dois valores entram como fatos declarados pelo "
                "candidato na inscrição.",
            },
            {
                "o_que": "Reversão de vagas",
                "valor": "Por saldo: as vagas reservadas não preenchidas vão à ampla concorrência",
                "natureza": "do_edital",
                "fundamento": "Item 4.3: «na hipótese do não preenchimento total».",
            },
            {
                "o_que": "Verificação da autodeclaração (PPI) e verificação PcD",
                "valor": (
                    "Etapas restritas às listas PPI e PcD; indeferido ou ausente sai da reserva e "
                    "segue na ampla; a da autodeclaração tem resultado e recurso próprios"
                ),
                "natureza": "interpretacao",
                "fundamento": "Item 7.9.16 (o indeferido é mantido na ampla concorrência) e "
                "linhas 7 a 11 do Anexo I. O efeito da ausência e o da verificação PcD não "
                "estão escritos.",
            },
            {
                "o_que": "Caráter das Etapas",
                "valor": "Prova de Títulos classificatória; as três verificações, eliminatórias",
                "natureza": "interpretacao",
                "fundamento": "O edital não declara o caráter de nenhuma Etapa.",
            },
            {
                "o_que": "Cadastro de reserva dos Perfis",
                "valor": "Ilimitado",
                "natureza": "interpretacao",
                "fundamento": "Item 11.2: convoca-se «o próximo suplente», sem número.",
            },
            {
                "o_que": "Recurso da Prova de Títulos e da análise documental",
                "valor": "Admite, por 2 dias corridos contados da divulgação",
                "natureza": "interpretacao",
                "fundamento": "Anexo I, linhas 4 e 5: o número sai do cronograma.",
            },
            CONVOCA_POR_PUBLICACAO,
            HORA,
        ],
        "revisar_sempre": [
            "Polos, quadro de vagas e, se houver, a reserva para um público específico",
            "Percentuais e a norma que fundamenta cada reserva",
            "O barema: os critérios de residência no município do polo e de vínculo são da oferta",
            "Todas as datas do Cronograma (o de referência atravessa a virada do ano)",
            "Os contatos e os endereços dos polos",
        ],
        "limitacoes": [
            "A reserva de vagas para professores da SECTI, dentro de cada polo, não tem "
            "representação: o modelo soma as duas partes do quadro.",
            "O GPS avisa que o quadro dá 3 vagas à lista PcD onde o percentual publicado (5%) "
            "daria 2: é do edital de origem.",
            "Cinco documentos com condição (alistamento, dois de candidatos indígenas, declaração "
            "de residência em nome de terceiro e o dos professores da SECTI) não entram.",
            "O comprovante de colação de grau, entregue até 30 dias depois do início do curso, "
            "fica só no texto.",
        ],
    },
    "bolsistas-por-titulos-e-entrevista": {
        "situacao": VALIDADO,
        "decisoes_de_composicao": [
            {
                "o_que": "Caráter da Prova de Títulos",
                "valor": "Classificatória, e não eliminatória",
                "natureza": "interpretacao",
                "fundamento": (
                    "O item 5.1 a chama de «classificatória e eliminatória», sem nota mínima: "
                    "elimina-se quem não fica entre os convocados para a Entrevista. No GPS essa "
                    "eliminação é o corte do marco, e uma Etapa eliminatória sem nota mínima "
                    "impede a publicação. A extração guarda o caráter que o edital escreve."
                ),
            },
            {
                "o_que": "Caráter da Entrevista",
                "valor": "Classificatória, e não eliminatória",
                "natureza": "interpretacao",
                "fundamento": "O item 4.1 diz «eliminatórias e/ou classificatórias». A falta à "
                "Entrevista desclassifica (item 6.3), e não há nota mínima.",
            },
            {
                "o_que": "Marco da Prova de Títulos",
                "valor": "Pontuação dos títulos; alvo fixo de 10 por código; governa a Entrevista; "
                "não admite continuação; desempate: o mais idoso",
                "natureza": "do_edital",
                "fundamento": "Itens 5.5, 6.1 e 6.6: até 10 candidatos por código vão à Entrevista, "
                "e quem não é convocado para ela não é classificado.",
            },
            {
                "o_que": "Marco da classificação final",
                "valor": (
                    "Média ponderada da Prova de Títulos e da Entrevista, com pesos iguais; alvo: "
                    "as vagas do código; excedente: 9; não admite continuação"
                ),
                "natureza": "interpretacao",
                "fundamento": "Item 9.1 (média aritmética das duas notas) e 9.3. O excedente de 9 "
                "completa os dez entrevistados: a lista final não passa deles.",
            },
            {
                "o_que": "Desempate da classificação final",
                "valor": "1º o mais idoso; 2º maior experiência na docência em EaD, em meses",
                "natureza": "do_edital",
                "fundamento": "Item 9.2, alíneas a e b. A alínea c (ter feito o curso Moodle) não "
                "entra: ver limitações.",
            },
            {
                "o_que": "Cadastro de reserva dos Perfis",
                "valor": "Limitado (o número vem do corte: nove por código)",
                "natureza": "interpretacao",
                "fundamento": "O edital não declara cadastro de reserva; a validade de dois anos e "
                "a lista de classificados por código o supõem.",
            },
            {
                "o_que": "Recursos",
                "valor": "Prova de Títulos: 3 dias corridos; classificação final: 2 dias corridos",
                "natureza": "interpretacao",
                "fundamento": "Anexo I, linhas 4 e 5 e linhas 10 e 11: os números saem do cronograma.",
            },
            CONVOCA_POR_PUBLICACAO,
            HORA,
        ],
        "revisar_sempre": [
            "Os códigos de vaga (Perfis), o curso, o campus e os requisitos de cada código",
            "O valor da bolsa, a carga horária e as normas da agência de fomento",
            "As pontuações do barema de títulos e da ficha da Entrevista",
            "Todas as datas do Cronograma",
            "As atribuições da função e a regra de validade",
        ],
        "limitacoes": [
            "Os três grupos de prioridade (docente do campus, de outros campi, externo), que "
            "ordenam a convocação para a Entrevista, não têm representação.",
            "O terceiro critério de desempate (ter feito o curso Moodle) não entra: o fato "
            "declarado do GPS é data ou número inteiro.",
            "Dois documentos com condição («para docentes concursados no Ifes», «para servidores "
            "do Ifes») não entram (achado A-2).",
            "As faixas qualitativas da ficha da Entrevista (fraco, bom, ótimo) ficam na descrição "
            "de cada critério; a nota de rodapé do barema («só pontuam os títulos que excedem os "
            "exigidos no perfil») fica como orientação a quem avalia.",
            "A mobilidade entre perfis (item 10) fica só no texto.",
        ],
    },
    "cadastro-de-reserva-por-titulos-com-reserva-de-vagas": {
        "situacao": AGUARDA,
        "decisoes_de_composicao": [
            *RESERVA_POR_ORDEM,
            {
                "o_que": "Cadastro de reserva dos Perfis",
                "valor": "Ilimitado, sem vaga imediata",
                "natureza": "interpretacao",
                "fundamento": "Item 7.1: «cadastro reserva», sem número de vagas nem limite.",
            },
            {
                "o_que": "Caráter das Etapas",
                "valor": "Análise documental eliminatória; Prova de Títulos classificatória, e não "
                "eliminatória",
                "natureza": "do_edital",
                "fundamento": "Itens 6.1.2 e 6.2. O edital não dá nota mínima à Prova de Títulos.",
            },
            {
                "o_que": "Forma da ordem e corte",
                "valor": "Pontuação da Prova de Títulos (peso 1); alvo: a linha do quadro (zero); "
                "admite continuação",
                "natureza": "interpretacao",
                "fundamento": "Itens 6.2.4, 10.1 e 10.3: ordem decrescente da pontuação, por "
                "código. Sem vaga imediata, a convocação depende das vagas que surgirem.",
            },
            {
                "o_que": "Desempate",
                "valor": "1º o mais idoso; 2º maior experiência em mediação pedagógica em EaD, em meses",
                "natureza": "do_edital",
                "fundamento": "Item 6.2.5, alíneas a e b. O item 10.2 escreve a alínea b de outro "
                "modo (docência em EaD): a divergência é do edital de origem.",
            },
            {
                "o_que": "Recurso da Prova de Títulos",
                "valor": "Admite, por 3 dias corridos contados da divulgação",
                "natureza": "interpretacao",
                "fundamento": "Anexo I, linhas 4 e 5: o número sai do cronograma.",
            },
            CONVOCA_POR_PUBLICACAO,
            HORA,
        ],
        "revisar_sempre": [
            "Os códigos de vaga (Perfis), o curso, o polo ou campus e os requisitos de cada código",
            "A tabela de ordem de convocação e os percentuais de cada reserva",
            "As normas citadas (leis, decretos e portarias da agência de fomento) e as datas delas",
            "O valor da bolsa e as pontuações do barema",
            "Todas as datas do Cronograma",
        ],
        "limitacoes": [
            "As submodalidades da PPIQ (pretos e pardos, indígenas, quilombolas), que o edital "
            "usa separadamente na tabela e na reversão, viram uma lista só.",
            "O que acontece depois da 50ª posição e na falta de candidato de uma lista não está "
            "no edital com a precisão que o GPS pede.",
            "A lista de pessoas trans (PTT) entra sem Regra Normativa: o edital só dá percentual "
            "para o conjunto das reservas (25%).",
            "Seis documentos com condição não entram, entre eles a autodeclaração étnico-racial e "
            "os de candidatos indígenas e quilombolas (achado A-2).",
            "O limite de até 3 convocados por código para a entrevista de verificação (item "
            "4.12) fica só no texto.",
        ],
    },
    "cadastro-de-reserva-com-prova-didatica": {
        "situacao": AGUARDA,
        "decisoes_de_composicao": [
            *RESERVA_POR_ORDEM,
            {
                "o_que": "Cadastro de reserva dos Perfis",
                "valor": "Ilimitado, sem vaga imediata",
                "natureza": "interpretacao",
                "fundamento": "Item 7.1: cadastro de reserva, sem número de vagas nem limite.",
            },
            {
                "o_que": "Marco da Prova de Títulos",
                "valor": "Pontuação dos títulos; alvo fixo de 4 por código; governa a Prova de "
                "Desempenho Didático; não admite continuação",
                "natureza": "do_edital",
                "fundamento": "Itens 6.1.5 a 6.1.7 e 6.3.1: até quatro candidatos por código são "
                "convocados para a prova.",
            },
            {
                "o_que": "Marco da classificação final",
                "valor": "Média ponderada: Prova de Títulos com peso 4 e Prova de Desempenho "
                "Didático com peso 6, nota mínima 60; admite continuação",
                "natureza": "do_edital",
                "fundamento": "Itens 6.1.9, 6.3.4 e 10.1.",
            },
            {
                "o_que": "Desempate",
                "valor": "1º o mais idoso; 2º maior experiência em docência em EaD, em meses",
                "natureza": "do_edital",
                "fundamento": "Itens 6.2.5 e 10.2, alíneas a e b. A alínea c (ter feito o curso "
                "Moodle) não entra: ver limitações.",
            },
            {
                "o_que": "Caráter das Etapas",
                "valor": "Análise documental eliminatória; Prova de Títulos classificatória; Prova "
                "de Desempenho Didático eliminatória e classificatória",
                "natureza": "do_edital",
                "fundamento": "Itens 6.1 e 6.3.4.",
            },
            {
                "o_que": "Recursos",
                "valor": "Prova de Títulos: 1 dia; classificação final: 3 dias corridos",
                "natureza": "interpretacao",
                "fundamento": "Anexo I, linhas 4 e 5 e linhas 10 e 11: os números saem do cronograma.",
            },
            CONVOCA_POR_PUBLICACAO,
            HORA,
        ],
        "revisar_sempre": [
            "As disciplinas (Perfis) e os requisitos de formação de cada uma",
            "A tabela de ordem de convocação e os percentuais de cada reserva",
            "As normas citadas e as datas delas; o valor da bolsa",
            "Os dois baremas: títulos e critérios da Prova de Desempenho Didático",
            "Todas as datas do Cronograma (o de referência atravessa a virada do ano)",
        ],
        "limitacoes": [
            "Os três grupos de prioridade, que ordenam a convocação para a prova, não têm representação.",
            "As submodalidades da PPIQ viram uma lista só, e a PTT entra sem Regra Normativa, "
            "como no modelo de cadastro por títulos.",
            "O terceiro critério de desempate (ter feito o curso Moodle) não entra.",
            "Seis documentos com condição não entram (achado A-2).",
            "As faixas de nota de cada critério da prova ficam na descrição do critério.",
        ],
    },
    "bolsista-por-carta-e-entrevista": {
        "situacao": VALIDADO,
        "decisoes_de_composicao": [
            {
                "o_que": "Caráter da Entrevista",
                "valor": "Classificatória, e não eliminatória",
                "natureza": "interpretacao",
                "fundamento": "Item 4.1: a classificação segue a ordem decrescente dos pontos. Não "
                "há nota mínima.",
            },
            {
                "o_que": "Forma da ordem e corte",
                "valor": "Pontuação da Entrevista (peso 1); alvo: as vagas; admite continuação",
                "natureza": "interpretacao",
                "fundamento": "Itens 4.1, 5.1 e 7.4: a convocação segue a classificação, conforme "
                "a necessidade e a existência de bolsa, dentro da validade de um ano.",
            },
            {
                "o_que": "Desempate",
                "valor": "1º maior experiência no projeto; 2º maior experiência na área; 3º o mais idoso",
                "natureza": "interpretacao",
                "fundamento": "Item 4.2. O edital não diz em que unidade se mede a «maior "
                "experiência»: os dois fatos entram como número inteiro, e quem usa o modelo "
                "escreve a unidade no rótulo.",
            },
            {
                "o_que": "Cadastro de reserva do Perfil",
                "valor": "Ilimitado",
                "natureza": "interpretacao",
                "fundamento": "O edital não fala em cadastro de reserva; os itens 6.1 e 7.4 supõem "
                "convocação posterior, sem número.",
            },
            {
                "o_que": "Recurso",
                "valor": "Não declarado (nem admite, nem nega)",
                "natureza": "do_edital",
                "fundamento": "O edital não prevê fase de recurso e não a nega: o modelo deixa a "
                "janela ausente.",
            },
            CONVOCA_POR_PUBLICACAO,
            HORA,
        ],
        "revisar_sempre": [
            "A função, os requisitos, os municípios de atuação e a vigência da bolsa",
            "O valor e a carga horária da bolsa",
            "Os critérios e as pontuações da Entrevista",
            "O canal de inscrição: o edital de origem diz formulário num item e e-mail em outro",
            "Todas as datas do Cronograma",
        ],
        "limitacoes": [
            "A carta de apresentação entra como documento exigido, e não é pontuada: o edital "
            "também não a pontua.",
            "A declaração da chefia imediata, exigida só de servidor do Ifes, não entra (achado A-2).",
            "O edital de origem não lista os comprovantes dos requisitos: o modelo traz um "
            "documento genérico, a desdobrar.",
            "As faixas qualitativas de cada critério ficam na descrição do critério.",
        ],
    },
}

for _modelo in MODELOS:
    for _campo, _valor in DETALHES[_modelo["slug"]].items():
        if _campo == "decisoes_de_composicao" and _modelo.get(_campo):
            continue
        _modelo[_campo] = _valor
    if HORA not in _modelo["decisoes_de_composicao"]:
        _modelo["decisoes_de_composicao"].append(HORA)


def por_slug(slug):
    return next(modelo for modelo in MODELOS if modelo["slug"] == slug)
