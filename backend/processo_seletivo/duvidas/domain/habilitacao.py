"""Os nomes da habilitação do assistente (170): as frentes, a permissão, as recusas e os requisitos.

**A permissão vai também escrita por extenso** no papel `administrador-institucional`, em
`seguranca/acessos.py`, como `unidade:administrar` da `110`: a fronteira de identidade não importa
quem a consome. A grafia das duas é conferida por
`tests/authorization/test_habilitar_assistente.py`.
"""

from typing import NamedTuple

# Habilitar e desabilitar o assistente, e ler a página da administração (FR-7510).
HABILITAR = "assistente:habilitar"

# As duas frentes (Q-1): o piloto da gestão, uma por implantação; a página pública, por Edital.
PILOTO = "PILOTO"
PAGINA_PUBLICA = "PAGINA_PUBLICA"
FRENTES = (PILOTO, PAGINA_PUBLICA)

# As operações da trilha (R-8).
OPERACAO_HABILITAR = "HABILITAR_ASSISTENTE"
OPERACAO_DESABILITAR = "DESABILITAR_ASSISTENTE"

# As recusas (contracts/tela.md).
MOTIVO_OBRIGATORIO = "motivo_obrigatorio"
CONFIGURACAO_INCOMPLETA = "configuracao_incompleta"
JA_HABILITADO = "assistente_ja_habilitado"
JA_DESABILITADO = "assistente_ja_desabilitado"
SEM_PAGINA_PUBLICA = "edital_sem_pagina_publica"
ABERTURA_PUBLICA_EM_PRODUCAO = "abertura_publica_em_producao"
SO_ENTRADA_INSTITUCIONAL = "so_entrada_institucional"

# O que falta na configuração do serviço (FR-7501), em palavras de quem decide (UX-810). A ordem é a
# de quem configura: o serviço, o endereço e o modelo, o tokenizer, e a credencial.
FALTAS = {
    "servico": "o serviço do modelo não está configurado",
    "servico_desconhecido": "o serviço configurado não é um dos que o sistema conhece",
    "endereco": "falta o endereço do serviço",
    "modelo": "falta o nome do modelo",
    "biblioteca_do_tokenizer": "falta a biblioteca que lê o tokenizer (o grupo `assistente`)",
    "tokenizer": "falta o tokenizer do modelo",
    "credencial": "falta a credencial do serviço",
    "chave_ilegivel": "a chave do serviço de IA precisa ser cadastrada de novo",
    "suspenso": "o serviço de IA está suspenso até nova conferência",
}

INSTITUCIONAL = "institucional"
POR_EDITAL = "por Edital"
DE_SOFTWARE = "de software"

COM_O_SETOR = "Com o setor de seleção"
COM_A_INSTITUICAO = "Com a instituição"
COM_O_SERVICO = "Com a equipe do serviço de IA"
COM_O_GPS = "Com a equipe do GPS"
CUMPRIDOS_GRUPO = "Já cumprido"
# A ordem em que a página os reúne: por quem resolve, e não pelo número (252).
GRUPOS_DA_ABERTURA = (
    CUMPRIDOS_GRUPO,
    COM_O_SETOR,
    COM_A_INSTITUICAO,
    COM_O_SERVICO,
    COM_O_GPS,
)


class Requisito(NamedTuple):
    codigo: str
    rotulo: str
    especie: str
    quem: str
    situacao: str
    explicacao: str
    cumprido: bool = False


# Os doze requisitos da abertura em produção (FR-7533). **Documentação e texto da recusa**, e não
# dado: nenhum se registra pela interface, e a recusa de produção nomeia os que faltam. O cadastro é
# da entrega da abertura (spec da 170, tabela "Os requisitos da abertura em produção"). A situação
# de cada um foi reavaliada em 30/12/2026 (`doc/estudo-servico-de-ia-institucional-2026-12-30.md`,
# §6).
REQUISITOS_DA_ABERTURA = (
    Requisito(
        "RA-1",
        "Relatório final do piloto, com os critérios de aceite aprovados e cumpridos",
        INSTITUCIONAL,
        COM_O_SETOR,
        "Pendente",
        "95 perguntas respondidas por este modelo e revistas por pessoas. Trocar o modelo pede "
        "outra avaliação.",
    ),
    Requisito(
        "RA-2",
        "Revisão institucional da fonte de consulta com o setor de seleção",
        INSTITUCIONAL,
        COM_O_SETOR,
        "Pendente",
        "Uma sessão com o setor, sobre Editais reais.",
    ),
    Requisito(
        "RA-3",
        "Manifestação do encarregado de dados sobre o texto livre de candidatos e a retenção",
        INSTITUCIONAL,
        COM_A_INSTITUICAO,
        "Pendente",
        "Inclui o que o serviço de IA e as cópias de segurança guardam, e quem lê as perguntas.",
    ),
    Requisito(
        "RA-4",
        "Texto aprovado que declara a natureza não oficial das respostas",
        INSTITUCIONAL,
        COM_A_INSTITUICAO,
        "Pendente",
        "Hoje o painel diz: “As respostas podem conter erros; vale o texto do Edital.”",
    ),
    Requisito(
        "RA-5",
        "Medição da carga pública no serviço local",
        INSTITUCIONAL,
        COM_O_SERVICO,
        "Pendente",
        "Quantas perguntas ao mesmo tempo o serviço atende sem atrasar o GPS.",
    ),
    Requisito(
        "RA-6",
        "Cláusula de exclusividade do canal de dúvidas resolvida no Edital",
        POR_EDITAL,
        COM_A_INSTITUICAO,
        "Pendente",
        "O texto-padrão do contato diz “exclusivamente pelo e-mail”, e alcança todo Edital novo.",
    ),
    Requisito(
        "RA-7",
        "Revisão das fontes do Edital antes de abrir",
        POR_EDITAL,
        COM_O_SETOR,
        "A cada Edital",
        "Feita na abertura de cada um.",
    ),
    Requisito(
        "RA-8",
        "Limite por visitante e proteção contra uso automatizado",
        DE_SOFTWARE,
        COM_O_GPS,
        "Parcial",
        "O servidor já limita envios por endereço. Falta um limite próprio do assistente.",
    ),
    Requisito(
        "RA-9",
        "Texto definitivo das falhas e da apresentação do painel",
        DE_SOFTWARE,
        COM_O_GPS,
        "Pendente",
        "Depende do texto sobre a natureza não oficial.",
    ),
    Requisito(
        "RA-10",
        "Correção do documento ligado, que deve levar à versão vigente",
        DE_SOFTWARE,
        CUMPRIDOS_GRUPO,
        "Cumprido",
        "Desde 26/12/2026, a página diz quando falta uma Retificação no PDF e leva a ela.",
        True,
    ),
    Requisito(
        "RA-11",
        "Emenda do canal de dúvidas pela revisão institucional",
        DE_SOFTWARE,
        COM_O_SETOR,
        "Parcial",
        "Os Editais novos já declaram o contato. Falta o setor confirmar os antigos.",
    ),
    Requisito(
        "RA-12",
        "Retenção própria dos registros da página pública",
        DE_SOFTWARE,
        COM_O_GPS,
        "Parcial",
        "O GPS já apaga as perguntas no prazo proposto, de 90 dias. Falta aprovar o prazo.",
    ),
)
PENDENTES_DA_ABERTURA = tuple(item for item in REQUISITOS_DA_ABERTURA if not item.cumprido)
