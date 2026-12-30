"""O catálogo de verificações e as oito capacidades (222, FR-12406, FR-12449, D-003, D-018).

**É regra, e não dado**: não há tabela, não há tela que o edite, e mudar uma linha aqui é mudar o
que o ambiente precisa provar. As tabelas 1 e 3 de
`specs/222-diagnostico-do-ambiente/contracts/verificacoes.md` são a forma legível deste arquivo, e
`tests/unit/diagnostico/test_catalogo.py` confere uma contra o outro, linha a linha.

**Os dois textos de cada verificação** — o que depende dela e o que fazer — são escritos na língua
da operação do GPS, e não na do componente: "nenhum candidato recebe o código de acesso", e não "o
SMTP está indisponível". Quem lê o diagnóstico quer saber o que parou.

**A sonda é citada pelo caminho, e importada só na hora de rodar.** Cada módulo de `sondas/` lê uma
app diferente; importados todos aqui, um import quebrado numa delas derrubaria o catálogo inteiro,
e com ele as outras verificações que não tinham nada com isso.
"""

from dataclasses import dataclass
from datetime import timedelta

from processo_seletivo.diagnostico.domain import nomes, tolerancias

CRITICA, IMPORTANTE, INFORMATIVA = nomes.CRITICA, nomes.IMPORTANTE, nomes.INFORMATIVA
OBRIGATORIA, OPCIONAL, CONDICIONAL = nomes.OBRIGATORIA, nomes.OPCIONAL, nomes.CONDICIONAL

# Quem responde por cada verificação (FR-12406). É um setor ou uma função, nunca uma pessoa.
APP = "aplicacao"
INFRA = "infraestrutura"
CORREIO = "correio"
DIRETORIO = "diretorio"
ROTULO_DO_RESPONSAVEL = {
    APP: "equipe do GPS",
    INFRA: "infraestrutura",
    CORREIO: "setor de correio",
    DIRETORIO: "equipe do diretório institucional",
}

G_AMBIENTE = "Ambiente"
G_BANCO = "Banco de dados"
G_ARQUIVOS = "Documentos e arquivos"
G_CORREIO = "Correio"
G_ENTRADA = "Entrada da equipe"
G_ROTINAS = "Rotinas agendadas"
G_SORTEIO = "Sorteio"
G_IA = "Serviço de IA"
G_INFRA = "Infraestrutura"
# A ordem em que a saída apresenta os grupos (contracts/saidas.md, §1.2).
GRUPOS = (
    G_AMBIENTE,
    G_BANCO,
    G_ARQUIVOS,
    G_CORREIO,
    G_ENTRADA,
    G_ROTINAS,
    G_SORTEIO,
    G_IA,
    G_INFRA,
)

QUINZE = tolerancias.VALIDADE_CONTINUA
UM_DIA = tolerancias.VALIDADE_COMPLETA
_SONDAS = "processo_seletivo.diagnostico.sondas."


@dataclass(frozen=True)
class Verificacao:
    codigo: str
    nome: str
    grupo: str
    criticidade: str
    aplicabilidade: str
    continua: bool
    # O nível mais alto que a verificação alcança; vazio nas evidências, que não são do GPS.
    nivel: str
    validade: timedelta
    responsavel: str
    sonda: str
    depende: str
    o_que_fazer: str
    origem: str = nomes.GPS
    tempo: timedelta = tolerancias.TEMPO_POR_VERIFICACAO


VERIFICACOES = (
    # --- Ambiente ------------------------------------------------------------------------------
    Verificacao(
        "versao",
        "Versão implantada",
        G_AMBIENTE,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.CONFIGURADO,
        QUINZE,
        INFRA,
        _SONDAS + "ambiente.versao",
        "Não há como provar que esta é a versão que foi ensaiada em homologação.",
        "A implantação grava o arquivo REVISION junto da release; confira o roteiro de construção.",
    ),
    Verificacao(
        "modo-do-ambiente",
        "Modo do ambiente",
        G_AMBIENTE,
        INFORMATIVA,
        OBRIGATORIA,
        True,
        nomes.CONFIGURADO,
        QUINZE,
        INFRA,
        _SONDAS + "ambiente.modo_do_ambiente",
        "Um recurso de demonstração ligado deixa alguém agir sem ser quem diz.",
        "Confira o arquivo de ambiente: nenhum recurso de demonstração pertence a produção.",
    ),
    Verificacao(
        "data-e-hora",
        "Data e hora",
        G_AMBIENTE,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        INFRA,
        _SONDAS + "ambiente.data_e_hora",
        "Prazos de inscrição, de recurso e de convocação abrem e fecham na hora errada.",
        "No servidor, confira a sincronia do relógio (`timedatectl`).",
    ),
    Verificacao(
        "canal-de-atendimento",
        "Canal de atendimento das unidades",
        G_AMBIENTE,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.CONFIGURADO,
        QUINZE,
        APP,
        _SONDAS + "ambiente.canal_de_atendimento",
        "O candidato que o sistema não consegue ajudar sozinho não fica sabendo a quem procurar.",
        "Em Administração, abra Unidades e informe o canal de atendimento de cada uma.",
    ),
    # --- Banco de dados ------------------------------------------------------------------------
    Verificacao(
        "banco",
        "Leitura e gravação",
        G_BANCO,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        INFRA,
        _SONDAS + "banco.banco",
        "Nada funciona: nem inscrição, nem gestão, nem consulta pública.",
        "No servidor, confira o serviço do PostgreSQL e o espaço do volume dele.",
    ),
    Verificacao(
        "estrutura",
        "Estrutura do banco",
        G_BANCO,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.CONFIGURADO,
        QUINZE,
        APP,
        _SONDAS + "banco.estrutura",
        "A versão implantada espera tabelas ou colunas que o banco não tem.",
        "Rode a preparação do banco da release: provisionar, migrar, provisionar.",
    ),
    Verificacao(
        "registros-imutaveis",
        "Proteção dos registros imutáveis",
        G_BANCO,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        APP,
        _SONDAS + "banco.registros_imutaveis",
        "Um ato publicado pode ser alterado ou apagado sem deixar rastro.",
        "Rode de novo o provisionamento dos papéis: é a segunda passada que tranca as tabelas.",
    ),
    # --- Documentos e arquivos -----------------------------------------------------------------
    Verificacao(
        "arquivos-gravacao",
        "Gravar e reler",
        G_ARQUIVOS,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        INFRA,
        _SONDAS + "arquivos.gravacao",
        "O candidato não consegue enviar documento na inscrição nem na convocação.",
        "No servidor, confira a montagem e as permissões do volume dos documentos.",
    ),
    Verificacao(
        "volumes",
        "Espaço e inodes",
        G_ARQUIVOS,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        INFRA,
        _SONDAS + "arquivos.volumes",
        "Com o volume cheio, o envio de documento falha no meio.",
        "Peça à infraestrutura a ampliação do volume antes do próximo período de inscrições.",
    ),
    Verificacao(
        "documentos-integridade",
        "Documentos guardados, por amostra",
        G_ARQUIVOS,
        CRITICA,
        OBRIGATORIA,
        False,
        nomes.TESTADO,
        UM_DIA,
        INFRA,
        _SONDAS + "documentos.integridade",
        "A comissão abre um documento que não é o que o candidato enviou, ou não o encontra.",
        "No servidor, rode a conferência completa (`ps-conferir-documentos`) e avalie a "
        "restauração do backup.",
        tempo=tolerancias.AMOSTRA_TEMPO,
    ),
    Verificacao(
        "composicao-de-documentos",
        "Composição de documentos",
        G_ARQUIVOS,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        APP,
        _SONDAS + "documentos.composicao",
        "Edital, resultado, convocação e comprovante não podem ser publicados.",
        "A release está incompleta: reconstrua-a a partir do commit.",
    ),
    Verificacao(
        "base-de-cep",
        "Base de CEP",
        G_ARQUIVOS,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        APP,
        _SONDAS + "documentos.base_de_cep",
        "O endereço do Requerimento deixa de ser preenchido pelo CEP, e a pessoa o digita inteiro.",
        "A release está incompleta: reconstrua-a a partir do commit.",
    ),
    # --- Correio -------------------------------------------------------------------------------
    Verificacao(
        "correio-configuracao",
        "Correio: configuração",
        G_CORREIO,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.CONFIGURADO,
        QUINZE,
        INFRA,
        _SONDAS + "correio.configuracao",
        "Nenhum candidato recebe o código de acesso, e por isso nenhum entra.",
        "Preencha o bloco do correio no arquivo de ambiente, com os dados do setor de correio.",
    ),
    Verificacao(
        "correio-conexao",
        "Correio: conexão e conta",
        G_CORREIO,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        CORREIO,
        _SONDAS + "correio.conexao",
        "Nenhum candidato recebe o código de acesso, e nenhum aviso de convocação sai.",
        "Confira o servidor, a porta e a conta com o setor de correio; a tabela de sintomas está "
        "na seção de correio do manual de implantação.",
    ),
    Verificacao(
        "entrada-dos-candidatos",
        "Entrada dos candidatos",
        G_CORREIO,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        CORREIO,
        _SONDAS + "entrada.entrada_dos_candidatos",
        "Há candidato pedindo o código de acesso e ficando sem ele.",
        "Veja a conexão do correio, acima, e o limite de envio da conta com o setor de correio.",
    ),
    Verificacao(
        "confirmacao-da-inscricao",
        "Confirmação da inscrição",
        G_CORREIO,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.TESTADO,
        QUINZE,
        CORREIO,
        _SONDAS + "entrada.confirmacao_da_inscricao",
        "Há candidato que se inscreveu e não recebeu o e-mail de confirmação.",
        "Veja a conexão do correio, acima, e o limite de envio da conta com o setor de correio. A "
        "inscrição está gravada, e a pessoa pode pedir a confirmação de novo na página dela.",
    ),
    Verificacao(
        "fila-dos-avisos",
        "Fila dos avisos",
        G_CORREIO,
        IMPORTANTE,
        OPCIONAL,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        CORREIO,
        _SONDAS + "correio.fila_dos_avisos",
        "Há aviso de resultado, de chamada ou de convocação esperando para sair.",
        "Veja o despacho dos avisos, em Rotinas agendadas, e a conexão do correio.",
    ),
    # --- Entrada da equipe ---------------------------------------------------------------------
    Verificacao(
        "diretorio-institucional",
        "Diretório institucional",
        G_ENTRADA,
        CRITICA,
        OBRIGATORIA,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        DIRETORIO,
        _SONDAS + "diretorio.diretorio_institucional",
        "Ninguém da equipe entra na gestão, e os atos com prazo ficam parados.",
        "No servidor, rode `verificar_ldap_institucional` e leve a etapa que falhou à equipe do "
        "diretório.",
    ),
    # --- Rotinas agendadas ---------------------------------------------------------------------
    Verificacao(
        "rotina-despacho-dos-avisos",
        "Despacho dos avisos",
        G_ROTINAS,
        CRITICA,
        OPCIONAL,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        INFRA,
        _SONDAS + "rotinas.despacho_dos_avisos",
        "Os avisos de resultado, de chamada e da convocação publicada não saem.",
        "No servidor, confira `systemctl status ps-avisos.timer` e o registro da última execução.",
    ),
    Verificacao(
        "rotina-verificacao-continua",
        "Verificação contínua",
        G_ROTINAS,
        CRITICA,
        OBRIGATORIA,
        False,
        nomes.DISPONIVEL,
        UM_DIA,
        INFRA,
        _SONDAS + "rotinas.verificacao_continua",
        "O monitoramento deixa de saber se o ambiente está de pé.",
        "No servidor, confira `systemctl status ps-verificar.timer`.",
    ),
    Verificacao(
        "rotina-eventos-de-conversao",
        "Envio dos eventos de conversão",
        G_ROTINAS,
        IMPORTANTE,
        OPCIONAL,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        INFRA,
        _SONDAS + "rotinas.eventos_de_conversao",
        "O sistema de campanhas deixa de receber as inscrições e as convocações.",
        "No servidor, confira `systemctl status ps-ifes-ads.timer` e a situação dos eventos.",
    ),
    Verificacao(
        "rotina-limpeza",
        "Limpeza",
        G_ROTINAS,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        INFRA,
        _SONDAS + "rotinas.limpeza",
        "Sessões vencidas e pedidos de código antigos, com e-mail de candidato, deixam de ser "
        "apagados.",
        "No servidor, confira `systemctl status ps-limpeza.timer`.",
    ),
    # --- Sorteio -------------------------------------------------------------------------------
    Verificacao(
        "fonte-do-sorteio",
        "Fonte pública do sorteio",
        G_SORTEIO,
        IMPORTANTE,
        CONDICIONAL,
        False,
        nomes.DISPONIVEL,
        UM_DIA,
        APP,
        _SONDAS + "sorteio.fonte_do_sorteio",
        "A semente pública do sorteio não pode ser obtida, e a classificação por sorteio espera.",
        "A fonte é externa: tente de novo mais tarde, e avise a comissão se o sorteio for hoje.",
    ),
    # --- Serviço de IA (252) -------------------------------------------------------------------
    # **Importante, e nunca crítica**: sem ela, o assistente deixa de responder à pergunta livre, e
    # inscrição, recurso e convocação seguem iguais.
    Verificacao(
        "servico-de-ia",
        "Serviço de IA",
        G_IA,
        IMPORTANTE,
        OPCIONAL,
        True,
        nomes.DISPONIVEL,
        QUINZE,
        APP,
        _SONDAS + "ia.servico_de_ia",
        "O assistente do Edital não responde às perguntas escritas. Nada mais depende disso.",
        "Em Administração, abra Assistente do Edital: a página diz o que houve e o próximo passo.",
    ),
    # --- Infraestrutura: evidências fornecidas, e não verificadas pelo GPS (FR-12441) ---------
    Verificacao(
        "evidencia-backup",
        "Último backup bem-sucedido",
        G_INFRA,
        CRITICA,
        OBRIGATORIA,
        True,
        "",
        QUINZE,
        INFRA,
        _SONDAS + "infraestrutura.backup",
        "Se o servidor se perder hoje, perde-se o que foi feito desde o último backup.",
        "A infraestrutura confere a rotina de backup e o destino externo.",
        origem=nomes.INFRAESTRUTURA,
    ),
    Verificacao(
        "evidencia-restauracao",
        "Último teste de restauração",
        G_INFRA,
        CRITICA,
        OBRIGATORIA,
        True,
        "",
        QUINZE,
        INFRA,
        _SONDAS + "infraestrutura.restauracao",
        "A capacidade de recuperar os dados não está demonstrada.",
        "A infraestrutura ensaia a restauração e a registra com `ps-registrar-restauracao`.",
        origem=nomes.INFRAESTRUTURA,
    ),
    Verificacao(
        "evidencia-certificado",
        "Validade do certificado",
        G_INFRA,
        CRITICA,
        OBRIGATORIA,
        True,
        "",
        QUINZE,
        INFRA,
        _SONDAS + "infraestrutura.certificado",
        "Com o certificado vencido, o navegador de candidatos e da equipe recusa o endereço.",
        "A infraestrutura confere a renovação do certificado.",
        origem=nomes.INFRAESTRUTURA,
    ),
    Verificacao(
        "evidencia-verificacao-externa",
        "Última verificação externa",
        G_INFRA,
        IMPORTANTE,
        OBRIGATORIA,
        True,
        "",
        QUINZE,
        INFRA,
        _SONDAS + "infraestrutura.verificacao_externa",
        "Se o servidor sair do ar, ninguém é avisado.",
        "A infraestrutura confere o monitor externo e a origem liberada no servidor web.",
        origem=nomes.INFRAESTRUTURA,
    ),
)

POR_CODIGO = {verificacao.codigo: verificacao for verificacao in VERIFICACOES}

# As oito capacidades, na ordem em que são apresentadas (FR-12449), com as verificações de que cada
# uma depende (FR-12450). É a tabela 3 do contrato.
_DE_TODO_ATO = ("banco", "estrutura")
CAPACIDADES = (
    (
        "inscricao-de-candidatos",
        "Inscrição de candidatos",
        (
            *_DE_TODO_ATO,
            "data-e-hora",
            # O comprovante da inscrição é um documento composto pelo sistema.
            "composicao-de-documentos",
            "correio-configuracao",
            "correio-conexao",
            "entrada-dos-candidatos",
            "confirmacao-da-inscricao",
            "base-de-cep",
            "evidencia-certificado",
            "evidencia-verificacao-externa",
        ),
    ),
    (
        "acesso-da-equipe-institucional",
        "Acesso da equipe institucional",
        (*_DE_TODO_ATO, "diretorio-institucional", "evidencia-certificado"),
    ),
    (
        "submissao-de-documentos",
        "Submissão de documentos",
        (
            *_DE_TODO_ATO,
            "arquivos-gravacao",
            "volumes",
            "documentos-integridade",
            "evidencia-certificado",
        ),
    ),
    (
        "avaliacao-e-classificacao",
        "Avaliação e classificação",
        (
            *_DE_TODO_ATO,
            "registros-imutaveis",
            "documentos-integridade",
            "diretorio-institucional",
            "fonte-do-sorteio",
        ),
    ),
    (
        "geracao-de-publicacoes",
        "Geração de publicações",
        (
            *_DE_TODO_ATO,
            "registros-imutaveis",
            "data-e-hora",
            "composicao-de-documentos",
            "diretorio-institucional",
        ),
    ),
    (
        "convocacao-e-notificacoes",
        "Convocação e notificações",
        (
            *_DE_TODO_ATO,
            "registros-imutaveis",
            "data-e-hora",
            "composicao-de-documentos",
            "correio-configuracao",
            "correio-conexao",
            "fila-dos-avisos",
            "diretorio-institucional",
            "rotina-despacho-dos-avisos",
        ),
    ),
    (
        "formalizacao",
        "Formalização",
        (
            *_DE_TODO_ATO,
            "arquivos-gravacao",
            "volumes",
            "documentos-integridade",
            "diretorio-institucional",
        ),
    ),
    (
        "recuperacao-de-dados",
        "Recuperação de dados",
        ("evidencia-backup", "evidencia-restauracao"),
    ),
)
NOME_DA_CAPACIDADE = {codigo: nome for codigo, nome, _ in CAPACIDADES}
DEPENDENCIAS = tuple((codigo, verificacoes) for codigo, _, verificacoes in CAPACIDADES)

DECLARACAO_DAS_CAPACIDADES = (
    "A situação representa a evidência técnica disponível, e não a certificação de um fluxo "
    "funcional completo."
)


def do_conjunto(conjunto):
    """As de uma execução: a completa reúne todas; a contínua, só as leves (FR-12415)."""
    if conjunto == nomes.COMPLETA:
        return VERIFICACOES
    return tuple(verificacao for verificacao in VERIFICACOES if verificacao.continua)
