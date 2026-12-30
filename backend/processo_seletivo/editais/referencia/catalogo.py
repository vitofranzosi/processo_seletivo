"""O catálogo de referência: os modelos que esta entrega oferece, e o registro de resumos (201).

**Mora no código, e não no banco** (D-001). O modelo de referência é fixo, igual em toda instalação
e revisto por spec, como os modelos de etapa da `199` (`editais/domain/modelos_de_etapa.py`) e os
templates do Kit. Morar aqui é o que o faz aparecer logo depois do deploy, sem passo de implantação
e sem gravação (FR-10400). Uma tabela semeada por comando seria um segundo registro que envelhece em
silêncio quando o arquivo muda e o comando não roda — o risco que a semente das Unidades já pagou.

**Cada versão é um arquivo, e o registro abaixo o prende por dois resumos** (research T-002):

- o **do arquivo**, SHA-256 dos bytes de `modelos/<chave>/v<N>.json`, que a suíte confere para que
  nada — nem os trechos, nem a verificação — mude em silêncio numa versão lançada (FR-10403);
- o **do conteúdo**, `canonical_sha256` do membro `conteudo`, que é o que o evento de aplicação
  grava: identifica o que foi aplicado (FR-10424).

Mudar qualquer byte de uma versão lançada é lançar `v<N+1>.json` e registrá-la; a anterior fica, no
disco e no registro (FR-10404). Retirar um modelo é pôr `atual=None`: deixa de ser oferecido, e os
derivados continuam explicáveis pelo evento e pelo arquivo (FR-10408).

**O catálogo pode estar vazio**, e está, até o primeiro modelo passar pela revisão de domínio
(Q-MR-6, T049). É um estado legítimo: a seção "Modelos do GPS" diz que esta versão ainda não traz
modelos. O código é exercitado por um modelo sintético de teste (`tests/referencia_sintetica/`,
research T-015), que a suíte põe no lugar deste catálogo por fixture.

**A verificação da suíte prova compatibilidade, e não adequação** (FR-10433, D-006): um modelo
verde aplica, submete e classifica como o arquivo declara nesta versão do GPS. Se as regras, o texto
e a Classificação servem ao certame é da revisão de domínio, que o registro exige a cada versão.
"""

import functools
import hashlib
import json
import logging
import re
from dataclasses import dataclass, field
from datetime import date
from functools import cached_property
from importlib.resources import files

from processo_seletivo.editais.domain import referencia as forma
from processo_seletivo.editais.models.modelos import (
    FINALIDADE_MAXIMA,
    NOME_MAXIMO,
    ModeloDeEdital,
)
from processo_seletivo.shared.canonical import canonical_sha256

logger = logging.getLogger(__name__)

_CHAVE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_ARQUIVO_DE_VERSAO = re.compile(r"^v(?P<numero>[1-9]\d*)\.json$")


@dataclass(frozen=True)
class RevisaoDeDominio:
    """Quem leu a versão como alguém do domínio, em que papel, quando e o que leu (FR-10401)."""

    quem: str
    papel: str
    quando: date
    o_que: str

    @property
    def preenchida(self):
        return all(str(valor or "").strip() for valor in (self.quem, self.papel, self.o_que)) and (
            self.quando is not None
        )


@dataclass(frozen=True)
class VersaoDeReferencia:
    numero: int
    lancada_em: date
    resumo_do_conteudo: str
    resumo_do_arquivo: str
    revisao_de_dominio: RevisaoDeDominio | None
    # Cada limitação de 16/12 conferida nesta versão do GPS: `(limitação, "confirmada" |
    # "resolvida pela NNN" | "mudou: …")` (FR-10440, research T-013).
    conferencia: tuple = ()


@dataclass(frozen=True)
class ModeloDeReferencia:
    chave: str
    nome: str
    finalidade: str
    categoria: str
    edital_de_referencia: str
    limitacoes: tuple
    # O Evento do conteúdo que é a data-âncora (FR-10442), a pergunta que a tela faz por ele e a
    # forma com contração que a frase das distâncias usa ("3 dias depois do início das inscrições").
    ancora: str
    pergunta_da_ancora: str
    da_ancora: str
    atual: int | None
    versoes: tuple = field(default_factory=tuple)

    def versao(self, numero):
        return next((versao for versao in self.versoes if versao.numero == numero), None)

    @property
    def rotulo_da_categoria(self):
        return dict(ModeloDeEdital.Categoria.choices).get(self.categoria, self.categoria)


# A primeira leva — os modelos 1, 2, 3, 4, 6 e 8 do catálogo de 16/12; o 5 e o 7 ficaram fora pelos
# grupos de prioridade — entra aqui depois da conferência das limitações (FR-10440). **A revisão
# de domínio de cada um foi proposta pelo agente**, com a resposta recomendada a cada pergunta do
# roteiro e a prévia do derivado, **e aprovada pelo usuário em bloco em 21/12/2026**: as respostas
# recomendadas são a revisão (T049, T050). A conferência de cada limitação está em
# `doc/conferencia-dos-modelos-de-referencia-2026-12.md`.
_PROPOSTA = "Claude (agente), que a propôs; aprovada pelo usuário, em bloco, em 21/12/2026"
_PAPEL = "revisão de domínio por cláusula, com a prévia do derivado, aprovada pelo usuário"
_REGISTROS = "doc/revisao-de-dominio-dos-modelos-de-referencia"
_CONFIRMADA = "confirmada"

# **As versões da `217`** respondem onde se publica a convocação e como a pessoa convocada a atende,
# que o Edital passou a declarar. O agente as propôs; **a aprovação não é a de 21/12**: é do
# usuário, no merge do PR que as traz, e sem ele estas entradas não chegam ao catálogo (FR-12081).
# As versões anteriores ficam, intocadas.
_PROPOSTA_DA_217 = (
    "Claude (agente), que a propôs em 23/12/2026; a aprovação é do usuário, no merge do PR dos "
    "modelos da spec 217"
)
_PAPEL_DA_217 = "revisão de domínio do atendimento da convocação, com a prévia do derivado"
_REGISTRO_DA_217 = f"{_REGISTROS}/atendimento-da-convocacao.md"

# **As versões de 24/12** corrigem o texto das da `217`, já lançadas: a exceção de quem é chamado a
# regularizar, o destino do comprovante da graduação, os documentos do candidato indígena e as
# citações a itens que só o edital de referência tem. O agente os achou na revisão, e o usuário
# mandou corrigir; a aprovação do texto é dele, no merge do PR.
_PROPOSTA_DE_24_12 = (
    "Claude (agente), a pedido do usuário, em 24/12/2026; a aprovação do texto é do usuário, no "
    "merge do PR que traz estas versões"
)

# **As versões de 26/12** põem a verificação da autodeclaração antes da análise documental nos dois
# modelos de ingresso com reserva. A retirada da reserva só vale antes da Etapa que o corte governa
# (164, FR-7027), e nas anteriores o indeferido continuava ocupando a vaga reservada que o texto diz
# que ele perde. O usuário mandou lançar; **a ordem ainda não foi confirmada pelo Cefor**.
_PROPOSTA_DE_26_12 = (
    "Claude (agente), por ordem do usuário em 26/12/2026 (decisão 17 da spec 225); a ordem das "
    "Etapas ainda não foi confirmada pelo Cefor"
)
_PAPEL_DE_26_12 = "revisão de domínio da ordem das Etapas e do Cronograma, com a prévia do derivado"
_REGISTRO_DA_225 = f"{_REGISTROS}/verificacao-antes-da-analise.md"

# Os três modelos de ingresso o trazem assim, e só um o dizia (029, FR-395a).
_REQUERIMENTO_COMO_DOCUMENTO = (
    "O Requerimento de Matrícula vem como documento exigido, a preencher no formulário da "
    "Unidade (Anexo II), e não pelo Requerimento nativo do GPS. Para pedi-lo pelo GPS, retire "
    "antes esse documento: com os dois, a pessoa responde duas vezes."
)

# O preço da ordem nova, dito a quem escolhe o modelo: antes do corte, a Etapa alcança a lista toda.
_VERIFICACAO_DE_TODOS = (
    "A verificação da autodeclaração vem antes da análise documental e alcança todos os inscritos "
    "PPI e PcD, e não só os que estão no número de vagas. A agenda das entrevistas, de que depende "
    "a publicação do resultado delas, só se publica com horário para todos."
)
_CONFERIDAS_EM_26_12 = (
    (
        "o indeferido na verificação continuava na lista reservada (aviso da 225)",
        "resolvida por esta versão: a verificação vem antes da análise documental",
    ),
    ("a verificação alcança todos os inscritos PPI e PcD", "mudou: vem com a ordem nova"),
)

# **As versões da `227`** tiram o dia da semana da regra da extração nos três modelos por sorteio.
# Eles diziam "de quarta-feira ou sábado", e desde 19/07/2026 a Caixa extrai, em geral, às quartas e
# aos domingos: o texto contradizia o concurso que o próprio Edital declararia.
_PROPOSTA_DA_227 = "Claude (agente); texto aprovado pelo usuário em 26/12/2026"
_PAPEL_DA_227 = "revisão de domínio da regra da extração, com a prévia do derivado"
_REGISTRO_DA_227 = f"{_REGISTROS}/dia-da-extracao.md"

# **As versões da `238`** tiram a frase de contato que cinco modelos traziam, com o e-mail e o
# WhatsApp do Cefor. O contato é campo do Edital, e o documento o escreve: com a frase no texto,
# todo derivado diria o contato duas vezes, e a Retificação do campo deixaria a cópia para trás.
_PROPOSTA_DA_238 = (
    "Claude (agente), na implementação da spec 238; a aprovação do texto é do usuário, no merge do "
    "PR que traz estas versões"
)
_PAPEL_DA_238 = "revisão de domínio do contato do Edital"
_REGISTRO_DA_238 = f"{_REGISTROS}/contato-do-edital.md"

INGRESSO_POR_SORTEIO_SEM_RESERVA = ModeloDeReferencia(
    chave="ingresso-por-sorteio-sem-reserva",
    nome="Ingresso em curso por sorteio, sem reserva de vagas",
    finalidade=(
        "Oferta de vagas em cursos de formação inicial e continuada, de idiomas ou de vagas "
        "remanescentes, em que todos concorrem na mesma lista. A ordem sai de um sorteio público e "
        "só a documentação dos sorteados é analisada, até completar as vagas e os suplentes de "
        "chamada imediata."
    ),
    categoria="ESTUDANTES",
    edital_de_referencia="Edital 58/2026 do Cefor/Ifes",
    limitacoes=(
        "O alistamento militar, exigido só de candidatos do sexo masculino, não vem: o GPS só "
        "admite condição em documento obrigatório da convocação.",
        "As turmas de um mesmo curso, com vagas próprias, não têm representação: o Perfil guarda o "
        "total do curso, e as turmas aparecem só como Eventos de início no Cronograma.",
        _REQUERIMENTO_COMO_DOCUMENTO,
    ),
    ancora="af276bda-543f-46b8-9a79-444b8d754c3a",
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    atual=5,
    versoes=(
        VersaoDeReferencia(
            numero=1,
            lancada_em=date(2026, 12, 21),
            resumo_do_conteudo="32271d66e997fa07530b997a1f73b1d38f6b4508fb83eb53bab29f943c9b6aaf",
            resumo_do_arquivo="cc264bc849aea8c1a7eee3467301a20014cfa031cb6f2a188393babd79304efa",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA,
                papel=_PAPEL,
                quando=date(2026, 12, 21),
                o_que=f"{_REGISTROS}/ingresso-por-sorteio-sem-reserva.md (C-1 a C-5, M1-1 a M1-7)",
            ),
            conferencia=(
                ("alistamento militar só de candidatos do sexo masculino", _CONFIRMADA),
                ("turmas de um mesmo curso", _CONFIRMADA),
                ("Requerimento de Matrícula como documento exigido", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=2,
            lancada_em=date(2026, 12, 23),
            resumo_do_conteudo="035488216e13e066d2d47551f90b1a0326dc4336be961d7e16fab60e6192b19b",
            resumo_do_arquivo="0e40422483c44c0ae7b6468c0bc0d60873207414e37da1d0e043ac1bdc81725b",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_217,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 23),
                o_que=f"{_REGISTRO_DA_217} (AT-3)",
            ),
            conferencia=(
                ("alistamento militar só de candidatos do sexo masculino", _CONFIRMADA),
                ("turmas de um mesmo curso", _CONFIRMADA),
                ("Requerimento de Matrícula como documento exigido", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=3,
            lancada_em=date(2026, 12, 24),
            resumo_do_conteudo="c1181b6a866b1fd99fd7289da4dd720e28b919eb7f09c0dfe25deee4ea40d9d1",
            resumo_do_arquivo="9e749bc4d3558f98331d29f4f2f3d06fccd825dafc1e0111fc67640ea98117e6",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_24_12,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 24),
                o_que=f"{_REGISTRO_DA_217} (AT-7, AT-10 e AT-12)",
            ),
            conferencia=(
                ("alistamento militar só de candidatos do sexo masculino", _CONFIRMADA),
                ("turmas de um mesmo curso", _CONFIRMADA),
                ("Requerimento de Matrícula como documento exigido", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=4,
            lancada_em=date(2026, 12, 26),
            resumo_do_conteudo="ca8ad847a0b2f47d79a00b939c6fcfc7fcb8526c68bf3bc6fdb87d64209abebe",
            resumo_do_arquivo="b5c1cc57cf0ab2165aa4d0f9fcfa01171b8d48992b8da9d16499523f4eee0b1d",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_227,
                papel=_PAPEL_DA_227,
                quando=date(2026, 12, 26),
                o_que=f"{_REGISTRO_DA_227} (EX-1)",
            ),
            conferencia=(
                ("alistamento militar só de candidatos do sexo masculino", _CONFIRMADA),
                ("turmas de um mesmo curso", _CONFIRMADA),
                ("Requerimento de Matrícula como documento exigido", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=5,
            lancada_em=date(2026, 12, 28),
            resumo_do_conteudo="9e8e36d2ab386f3906382318f8f8cf8fe65053daf20edaafcefbf0408bae7ba3",
            resumo_do_arquivo="aac6f893f2f3cc2c19f3eaa26eff5a1948d57ca010c9e0f7ff58d73638019884",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_238,
                papel=_PAPEL_DA_238,
                quando=date(2026, 12, 28),
                o_que=f"{_REGISTRO_DA_238} (CT-3)",
            ),
            conferencia=(
                ("alistamento militar só de candidatos do sexo masculino", _CONFIRMADA),
                ("turmas de um mesmo curso", _CONFIRMADA),
                ("Requerimento de Matrícula como documento exigido", _CONFIRMADA),
            ),
        ),
    ),
)

CHAMADA_PUBLICA_POR_SORTEIO = ModeloDeReferencia(
    chave="chamada-publica-por-sorteio",
    nome="Chamada pública com cadastro por sorteio e documentos na convocação",
    finalidade=(
        "Chamada pública para preencher vagas remanescentes de um curso por um cadastro sorteado. "
        "A inscrição não pede documento nenhum; a ordem sai de um sorteio público, e os documentos "
        "da matrícula são entregues só por quem é convocado, na ordem sorteada, até as vagas se "
        "completarem."
    ),
    categoria="ESTUDANTES",
    edital_de_referencia="Edital 69/2026 do Cefor/Ifes",
    limitacoes=(
        "A entrega por terceiro pede uma procuração simples, que é formulário da Unidade "
        "(Anexo II).",
    ),
    ancora="1b627410-3020-431a-8fce-c3b966063ae0",
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    atual=4,
    versoes=(
        VersaoDeReferencia(
            numero=1,
            lancada_em=date(2026, 12, 21),
            resumo_do_conteudo="8f3d40438ce31d505bdc5086a5aeed461a14c6ef353756f76066fed8b73735d8",
            resumo_do_arquivo="c41298b84ea0f48297ec3e1d34de814af1ce549af96eabdc73ec8f30f5d9f700",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA,
                papel=_PAPEL,
                quando=date(2026, 12, 21),
                o_que=f"{_REGISTROS}/chamada-publica-por-sorteio.md (C-1 a C-5, M2-1 a M2-5)",
            ),
            conferencia=(
                (
                    "reclassificação de quem perde o prazo de entrega (item 6.3)",
                    "resolvida pela 019, antes de 16/12: é o ato «Reclassificar» da convocação",
                ),
                ("entrega presencial e por procurador", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=2,
            lancada_em=date(2026, 12, 23),
            resumo_do_conteudo="a3a0d2ba3e6526d8f2e7257bf14459b41fe1c48387d8e59b1e75c10954e81958",
            resumo_do_arquivo="0bc613120e8d5dd468d0fdeaa247b0b2ff380d28831f5c8bbd533bf9d0985eca",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_217,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 23),
                o_que=f"{_REGISTRO_DA_217} (AT-1)",
            ),
            conferencia=(
                (
                    "reclassificação de quem perde o prazo de entrega (item 6.3)",
                    "resolvida pela 019, antes de 16/12: é o ato «Reclassificar» da convocação",
                ),
                (
                    "entrega presencial e por procurador",
                    "resolvida pela 217: o Edital declara a entrega pessoal, e o portal não pede "
                    "envio",
                ),
            ),
        ),
        VersaoDeReferencia(
            numero=3,
            lancada_em=date(2026, 12, 24),
            resumo_do_conteudo="f07b4113a96e273eafc430e2fa14ffab3b2250dbb98d8a30f40daa0a2a5977bd",
            resumo_do_arquivo="4933d0dd7dbf98defacd7cf7446e140783431fa91d196d0c1695d0d917c1ee25",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_24_12,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 24),
                o_que=f"{_REGISTRO_DA_217} (AT-10 e AT-12)",
            ),
            conferencia=(
                (
                    "reclassificação de quem perde o prazo de entrega (item 6.3)",
                    "resolvida pela 019, antes de 16/12: é o ato «Reclassificar» da convocação",
                ),
                (
                    "entrega presencial e por procurador",
                    "resolvida pela 217: o Edital declara a entrega pessoal, e o portal não pede "
                    "envio",
                ),
            ),
        ),
        VersaoDeReferencia(
            numero=4,
            lancada_em=date(2026, 12, 26),
            resumo_do_conteudo="b617df73eacbdab8e01e1fa043e204b09a972744082ab314a152d2af8527e0b0",
            resumo_do_arquivo="89e9ccd26e4a7113a7737cc339211cd6f4351d17627ecd095ea5da404397f16a",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_227,
                papel=_PAPEL_DA_227,
                quando=date(2026, 12, 26),
                o_que=f"{_REGISTRO_DA_227} (EX-2)",
            ),
            conferencia=(
                (
                    "reclassificação de quem perde o prazo de entrega (item 6.3)",
                    "resolvida pela 019, antes de 16/12: é o ato «Reclassificar» da convocação",
                ),
                (
                    "entrega presencial e por procurador",
                    "resolvida pela 217: o Edital declara a entrega pessoal, e o portal não pede "
                    "envio",
                ),
            ),
        ),
    ),
)

INGRESSO_POR_SORTEIO_COM_RESERVA = ModeloDeReferencia(
    chave="ingresso-por-sorteio-com-reserva",
    nome="Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação",
    finalidade=(
        "Oferta de vagas em especialização ou aperfeiçoamento, por polo, com reserva para pessoas "
        "com deficiência e para pretos, pardos e indígenas. A ordem sai de um sorteio público em "
        "cada lista; depois vêm a heteroidentificação, com resultado e recurso próprios, a "
        "verificação da condição de pessoa com deficiência e a análise documental dos sorteados."
    ),
    categoria="ESTUDANTES",
    edital_de_referencia="Edital 28/2026 do Cefor/Ifes",
    limitacoes=(
        "O alistamento militar e os dois documentos exigidos só de candidatos indígenas não vêm: o "
        "GPS só admite condição em documento obrigatório da convocação.",
        "A comissão de verificação da autodeclaração não tem número de avaliadores nem regra de "
        "unanimidade: o edital de referência não os declara.",
        "A ampla concorrência não é lista com nome, e o GPS avisa que as duas Modalidades contam "
        "como reservadas, que é o que o edital quer.",
        "A sequência de convocação das vagas que surgirem depois não é declarada: o edital de "
        "referência não a declara, e quem conduz decide caso a caso.",
        "O comprovante de colação de grau, entregue até 30 dias depois do início do curso, fica só "
        "no texto.",
        _REQUERIMENTO_COMO_DOCUMENTO,
        _VERIFICACAO_DE_TODOS,
    ),
    ancora="07e1f19f-91d8-426d-82d7-e3a863374fba",
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    atual=6,
    versoes=(
        VersaoDeReferencia(
            numero=1,
            lancada_em=date(2026, 12, 21),
            resumo_do_conteudo="f046e72953571289850a108ef9ec0202f156f1b84974e8e9c2012f25e2791e54",
            resumo_do_arquivo="bff8e1bff82526e4aee5d1a6629ac148032149ccac20ac5ad68de2d7fd62f756",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA,
                papel=_PAPEL,
                quando=date(2026, 12, 21),
                o_que=f"{_REGISTROS}/ingresso-por-sorteio-com-reserva.md (C-1 a C-5, M3-1 a M3-9)",
            ),
            conferencia=(
                ("alistamento militar e documentos só de indígenas", _CONFIRMADA),
                ("unanimidade da comissão de verificação", _CONFIRMADA),
                ("ampla concorrência sem lista com nome", _CONFIRMADA),
                ("sequência de convocação não declarada", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=2,
            lancada_em=date(2026, 12, 23),
            resumo_do_conteudo="fcf2850eeb2a847d7743d5de9a91d9dced27c6126a0fe387a1e5b9f02f6367d4",
            resumo_do_arquivo="4883cfa29c89e77532db5af64e79828a1946c069de2ea152e49254b389ca89a7",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_217,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 23),
                o_que=f"{_REGISTRO_DA_217} (AT-4)",
            ),
            conferencia=(
                ("alistamento militar e documentos só de indígenas", _CONFIRMADA),
                ("unanimidade da comissão de verificação", _CONFIRMADA),
                ("ampla concorrência sem lista com nome", _CONFIRMADA),
                ("sequência de convocação não declarada", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", "mudou: saiu da convocação"),
            ),
        ),
        VersaoDeReferencia(
            numero=3,
            lancada_em=date(2026, 12, 24),
            resumo_do_conteudo="9d6718fe0da56b1bc63e32eb1b6e6f74de289b1c099341729ea878aa3d748248",
            resumo_do_arquivo="b717f84e1b5f36318a4ff21bc8aeb84a79f8f8f44c7177dab1b155c02f06f905",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_24_12,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 24),
                o_que=f"{_REGISTRO_DA_217} (AT-7, AT-8 e AT-10 a AT-13)",
            ),
            conferencia=(
                ("alistamento militar e documentos só de indígenas", _CONFIRMADA),
                ("unanimidade da comissão de verificação", _CONFIRMADA),
                ("ampla concorrência sem lista com nome", _CONFIRMADA),
                ("sequência de convocação não declarada", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=4,
            lancada_em=date(2026, 12, 26),
            resumo_do_conteudo="2c330b81ee76c81ce7ee6d81c9c3d3cc2111643d48c4cc455160f0bba45fc47c",
            resumo_do_arquivo="f168b0a6a313bf6908869710d25883a09a64b5d052edbf58a4e0676d4dbbc28a",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_26_12,
                papel=_PAPEL_DE_26_12,
                quando=date(2026, 12, 26),
                o_que=f"{_REGISTRO_DA_225} (VA-1)",
            ),
            conferencia=(
                ("alistamento militar e documentos só de indígenas", _CONFIRMADA),
                ("unanimidade da comissão de verificação", _CONFIRMADA),
                ("ampla concorrência sem lista com nome", _CONFIRMADA),
                ("sequência de convocação não declarada", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
                *_CONFERIDAS_EM_26_12,
            ),
        ),
        VersaoDeReferencia(
            numero=5,
            lancada_em=date(2026, 12, 26),
            resumo_do_conteudo="a4316e95f982b0fea4e55b0da4ff89eaa8301b58e3fe70e0407797902a7a61c6",
            resumo_do_arquivo="87e357eaf008c97f95184f9f51f840782ad4b7e7dfc4dc6c0e221df910459a48",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_227,
                papel=_PAPEL_DA_227,
                quando=date(2026, 12, 26),
                o_que=f"{_REGISTRO_DA_227} (EX-3)",
            ),
            conferencia=(
                ("alistamento militar e documentos só de indígenas", _CONFIRMADA),
                ("unanimidade da comissão de verificação", _CONFIRMADA),
                ("ampla concorrência sem lista com nome", _CONFIRMADA),
                ("sequência de convocação não declarada", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
                *_CONFERIDAS_EM_26_12,
            ),
        ),
        VersaoDeReferencia(
            numero=6,
            lancada_em=date(2026, 12, 28),
            resumo_do_conteudo="59e81880635391ce4beb1dc4e810c8e8aa2e8a2092bb4aa944baaeb765c286b3",
            resumo_do_arquivo="0086f437eab176dda85b0507f388af59c2d62528fe948fc0163e806b1e3a78de",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_238,
                papel=_PAPEL_DA_238,
                quando=date(2026, 12, 28),
                o_que=f"{_REGISTRO_DA_238} (CT-1)",
            ),
            conferencia=(
                ("alistamento militar e documentos só de indígenas", _CONFIRMADA),
                ("unanimidade da comissão de verificação", _CONFIRMADA),
                ("ampla concorrência sem lista com nome", _CONFIRMADA),
                ("sequência de convocação não declarada", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
                *_CONFERIDAS_EM_26_12,
            ),
        ),
    ),
)

BOLSISTA_POR_CARTA_E_ENTREVISTA = ModeloDeReferencia(
    chave="bolsista-por-carta-e-entrevista",
    nome="Seleção de bolsista de pesquisa ou extensão por carta e entrevista",
    finalidade=(
        "Seleção simplificada de bolsista de iniciação à extensão ou à pesquisa. O candidato envia "
        "uma carta de apresentação e os comprovantes dos requisitos, e a classificação sai de uma "
        "entrevista pontuada por critérios, sem etapa de títulos nem fase de recurso."
    ),
    categoria="BOLSISTAS",
    edital_de_referencia="Edital 47/2025 do Cefor/Ifes",
    limitacoes=(
        "A carta de apresentação vem como documento exigido, e não é pontuada: o edital de "
        "referência também não a pontua.",
        "A declaração da chefia imediata, exigida só de servidor do Ifes, não vem como documento: "
        "o GPS só admite condição em documento obrigatório da convocação. Ela é anexo esperado "
        "(Anexo III).",
        "O edital de referência não lista os comprovantes dos requisitos: o modelo traz um "
        "documento genérico, a desdobrar pela Unidade.",
        "As faixas qualitativas de cada critério da Entrevista ficam na descrição do critério.",
    ),
    ancora="6fde5fc2-dabb-4fdf-962e-ad1a171a55b4",
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    # **A versão 2 só responde o recurso** (209, FR-11340). A 1 trazia o marco calado — o que o
    # registro da revisão dizia em prosa, "sem fase de recurso", o arquivo não dizia —, e todo
    # derivado dela oferecia recurso sem prazo. A publicação passou a recusar o marco que cala, e
    # a 2 declara que não cabe. A 1 fica, intocada: versão lançada não se edita.
    atual=5,
    versoes=(
        VersaoDeReferencia(
            numero=1,
            lancada_em=date(2026, 12, 21),
            resumo_do_conteudo="e5da47c5c46d1e11a6d2c6fb89c30d9fee6ec447bdfd3b0b0f8c58b8951417c9",
            resumo_do_arquivo="5daa2e7d9053b3b108b8eea106face22120c937294a927f2e711a541a8f046e5",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA,
                papel=_PAPEL,
                quando=date(2026, 12, 21),
                o_que=f"{_REGISTROS}/bolsista-por-carta-e-entrevista.md (C-1 a C-5, M8-1 a M8-8)",
            ),
            conferencia=(
                ("carta de apresentação não pontuada", _CONFIRMADA),
                ("declaração da chefia imediata só de servidor", _CONFIRMADA),
                ("comprovantes dos requisitos num documento genérico", _CONFIRMADA),
                ("faixas qualitativas na descrição do critério", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=2,
            lancada_em=date(2026, 12, 22),
            resumo_do_conteudo="22f8c3979050fdf269003f90af6d2294b6c832b9b8e71f61bff09ba490bea141",
            resumo_do_arquivo="5ba835851d2f767a13d1c30234854d54e036166784caa4956f2b89baa4f8fdf4",
            # A aprovação desta versão não é a de 21/12: ela é o merge da `209`, e sem ele esta
            # entrada não chega ao catálogo.
            revisao_de_dominio=RevisaoDeDominio(
                quem=(
                    "Claude (agente), que a propôs em 22/12/2026; aprovada pelo usuário ao "
                    "mergear a spec 209"
                ),
                papel="revisão de domínio de uma pergunta — o recurso —, com a prévia do derivado",
                quando=date(2026, 12, 22),
                o_que=f"{_REGISTROS}/bolsista-por-carta-e-entrevista-v2.md (M8-9)",
            ),
            conferencia=(
                ("carta de apresentação não pontuada", _CONFIRMADA),
                ("declaração da chefia imediata só de servidor", _CONFIRMADA),
                ("comprovantes dos requisitos num documento genérico", _CONFIRMADA),
                ("faixas qualitativas na descrição do critério", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=3,
            lancada_em=date(2026, 12, 23),
            resumo_do_conteudo="ea0f2cc050c24478a53c90f89f5030bc9b096a1d0d9683cc65ce5deff19adab6",
            resumo_do_arquivo="8fcdd666e94333f8b60f71fecf68d0ad4f0afdd72f7cfc714fe1e7cd909ccfd0",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_217,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 23),
                o_que=f"{_REGISTRO_DA_217} (AT-6)",
            ),
            conferencia=(
                ("carta de apresentação não pontuada", _CONFIRMADA),
                ("declaração da chefia imediata só de servidor", _CONFIRMADA),
                ("comprovantes dos requisitos num documento genérico", _CONFIRMADA),
                ("faixas qualitativas na descrição do critério", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=4,
            lancada_em=date(2026, 12, 24),
            resumo_do_conteudo="babf604e6ed69ea9eccb6b35e5d84c52191489a62669816181efb17ec9da4c2c",
            resumo_do_arquivo="452baa117a52db4c6266e55711965f9893e33f840562e26784e7343a96893470",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_24_12,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 24),
                o_que=f"{_REGISTRO_DA_217} (AT-10, AT-12 e AT-13)",
            ),
            conferencia=(
                ("carta de apresentação não pontuada", _CONFIRMADA),
                ("declaração da chefia imediata só de servidor", _CONFIRMADA),
                ("comprovantes dos requisitos num documento genérico", _CONFIRMADA),
                ("faixas qualitativas na descrição do critério", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=5,
            lancada_em=date(2026, 12, 28),
            resumo_do_conteudo="ff4620e24f768e550612eea460dfe3ee32782c53a3870d998f83850b62fd4d32",
            resumo_do_arquivo="318f7ac68014104b551b87b7b157263278eed8f4b76100cad758de4050fa6d1c",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_238,
                papel=_PAPEL_DA_238,
                quando=date(2026, 12, 28),
                o_que=f"{_REGISTRO_DA_238} (CT-4)",
            ),
            conferencia=(
                ("carta de apresentação não pontuada", _CONFIRMADA),
                ("declaração da chefia imediata só de servidor", _CONFIRMADA),
                ("comprovantes dos requisitos num documento genérico", _CONFIRMADA),
                ("faixas qualitativas na descrição do critério", _CONFIRMADA),
            ),
        ),
    ),
)

INGRESSO_POR_TITULOS_COM_RESERVA = ModeloDeReferencia(
    chave="ingresso-por-titulos-com-reserva",
    nome="Ingresso em curso por análise de títulos, com reserva de vagas",
    finalidade=(
        "Oferta de vagas em especialização, por polo, em que os candidatos são classificados pela "
        "pontuação de um barema de títulos e experiência, com reserva para pessoas com deficiência "
        "e para pretos, pardos e indígenas, heteroidentificação e análise documental."
    ),
    categoria="ESTUDANTES",
    edital_de_referencia="Edital 154/2025 do Cefor/Ifes",
    limitacoes=(
        "O quadro de cada polo é o do público geral do edital de referência. Reservar vagas de um "
        "polo a um público específico — como o Cefor reservou a professores da SECTI, por convênio "
        "— pede um Perfil para cada público.",
        "Cinco documentos com condição (o alistamento, dois de candidatos indígenas e a declaração "
        "de residência em nome de terceiro, além do da SECTI) não vêm: o GPS só admite condição em "
        "documento obrigatório da convocação.",
        "O comprovante de colação de grau, entregue até 30 dias depois do início do curso, fica só "
        "no texto.",
        _REQUERIMENTO_COMO_DOCUMENTO,
        _VERIFICACAO_DE_TODOS,
    ),
    ancora="97c04eb0-9bcb-470a-b367-0ef5f68f5460",
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    atual=5,
    versoes=(
        VersaoDeReferencia(
            numero=1,
            lancada_em=date(2026, 12, 21),
            resumo_do_conteudo="8d16247a5216d19974a3580f902c7d7236441a2eebcd76f20007ba2fcebabbb8",
            resumo_do_arquivo="6d390c2b6b493000bc85216acbf6fa965a12cbe5676218bca79170e6f81d8de4",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA,
                papel=_PAPEL,
                quando=date(2026, 12, 21),
                o_que=f"{_REGISTROS}/ingresso-por-titulos-com-reserva.md (C-1 a C-5, M4-1 a M4-8)",
            ),
            conferencia=(
                (
                    "reserva a professores da SECTI dentro de cada polo",
                    "mudou: decisão do usuário de 21/12 — o quadro é o do público geral",
                ),
                (
                    "quadro PcD acima do percentual publicado",
                    "resolvida pela mesma decisão: 2 PcD em 36 vagas batem com os 5%",
                ),
                ("documentos com condição", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=2,
            lancada_em=date(2026, 12, 23),
            resumo_do_conteudo="12ccddfb2871570f01a2cc30a56fa4a48c3f390adde5aeabeb9512f97cf5b64e",
            resumo_do_arquivo="f9cedeb952f03cca4577ad72caad5b02f83bb73c05caa12b32b726b437a458e5",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_217,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 23),
                o_que=f"{_REGISTRO_DA_217} (AT-2)",
            ),
            conferencia=(
                (
                    "reserva a professores da SECTI dentro de cada polo",
                    "mudou: decisão do usuário de 21/12 — o quadro é o do público geral",
                ),
                (
                    "quadro PcD acima do percentual publicado",
                    "resolvida pela mesma decisão: 2 PcD em 36 vagas batem com os 5%",
                ),
                ("documentos com condição", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=3,
            lancada_em=date(2026, 12, 24),
            resumo_do_conteudo="f8b5bc16876ed3ff580f28e97087ad0c4fdd7cabb5a07e8a8e475dd184cd6360",
            resumo_do_arquivo="ac3bb729c29477f7cbb4f598a1126367f22ad2c2a368a55df7a30c1ab5802b6a",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_24_12,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 24),
                o_que=f"{_REGISTRO_DA_217} (AT-9 a AT-13)",
            ),
            conferencia=(
                (
                    "reserva a professores da SECTI dentro de cada polo",
                    "mudou: decisão do usuário de 21/12 — o quadro é o do público geral",
                ),
                (
                    "quadro PcD acima do percentual publicado",
                    "resolvida pela mesma decisão: 2 PcD em 36 vagas batem com os 5%",
                ),
                ("documentos com condição", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=4,
            lancada_em=date(2026, 12, 26),
            resumo_do_conteudo="1fa4066a3f0b863642a01c35491008aad543fd013a8d93f74abc895cc09f7c3f",
            resumo_do_arquivo="bfa2ce45e935d055d8a27d2652b1a7b9225bb119f9360ae5b0630fe01f2b0662",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_26_12,
                papel=_PAPEL_DE_26_12,
                quando=date(2026, 12, 26),
                o_que=f"{_REGISTRO_DA_225} (VA-2)",
            ),
            conferencia=(
                (
                    "reserva a professores da SECTI dentro de cada polo",
                    "mudou: decisão do usuário de 21/12 — o quadro é o do público geral",
                ),
                (
                    "quadro PcD acima do percentual publicado",
                    "resolvida pela mesma decisão: 2 PcD em 36 vagas batem com os 5%",
                ),
                ("documentos com condição", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
                *_CONFERIDAS_EM_26_12,
            ),
        ),
        VersaoDeReferencia(
            numero=5,
            lancada_em=date(2026, 12, 28),
            resumo_do_conteudo="1bdbb4fbbe144ceb74af04f3fba076e95d27e0464c952f32d97cdced8c7b7290",
            resumo_do_arquivo="5a2571bcbcb1b1b4da5f5a7fd37dc0b84fe4996b0b89eba45eb670989344d074",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_238,
                papel=_PAPEL_DA_238,
                quando=date(2026, 12, 28),
                o_que=f"{_REGISTRO_DA_238} (CT-2)",
            ),
            conferencia=(
                (
                    "reserva a professores da SECTI dentro de cada polo",
                    "mudou: decisão do usuário de 21/12 — o quadro é o do público geral",
                ),
                (
                    "quadro PcD acima do percentual publicado",
                    "resolvida pela mesma decisão: 2 PcD em 36 vagas batem com os 5%",
                ),
                ("documentos com condição", _CONFIRMADA),
                ("comprovante de colação de grau depois do início", _CONFIRMADA),
                *_CONFERIDAS_EM_26_12,
            ),
        ),
    ),
)

CADASTRO_DE_RESERVA_POR_TITULOS_COM_RESERVA_DE_VAGAS = ModeloDeReferencia(
    chave="cadastro-de-reserva-por-titulos-com-reserva-de-vagas",
    nome="Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação",
    finalidade=(
        "Cadastro de reserva de tutores, mediadores ou orientadores, sem vagas imediatas. "
        "Depois da análise documental, a Prova de Títulos classifica por barema; a reserva de "
        "vagas se aplica pela ordem de convocação (1ª ampla, 2ª PcD, 3ª PPIQ…), e os candidatos "
        "pretos e pardos passam por entrevista de verificação."
    ),
    categoria="TUTORES",
    edital_de_referencia="Edital 89/2026 do Cefor/Ifes",
    limitacoes=(
        "Pretos e pardos, indígenas e quilombolas formam uma lista só, a PPIQ, e as posições que "
        "o edital de referência dava a indígenas e a quilombolas são posições PPIQ. Uma Unidade "
        "obrigada por norma a separar os subgrupos não pode usar o modelo assim.",
        "A lista de pessoas trans (PTT) não tem Regra Normativa: o edital de referência só dá "
        "percentual para o conjunto das reservas.",
        "Seis documentos com condição, entre eles a autodeclaração étnico-racial e os de "
        "candidatos indígenas e quilombolas, não vêm: o GPS só admite condição em documento "
        "obrigatório da convocação.",
        "O limite de até três convocados por código para a entrevista de verificação fica só no "
        "texto.",
    ),
    ancora="5c63bd29-88f1-42b5-bc3e-6ff7421ac2f8",
    pergunta_da_ancora="Quando abrem as inscrições?",
    da_ancora="do início das inscrições",
    atual=4,
    versoes=(
        VersaoDeReferencia(
            numero=1,
            lancada_em=date(2026, 12, 21),
            resumo_do_conteudo="fcdc0280b4d70f102ae4827f08e212ec21af9171fa68b099b5acafe97d472dd4",
            resumo_do_arquivo="407efbccd8100a2a3878dbfee0d21418f6f7eefa57707c527bd4703c598b1a39",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA,
                papel=_PAPEL,
                quando=date(2026, 12, 21),
                o_que=(
                    f"{_REGISTROS}/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.md "
                    "(C-1 a C-5, M6-1 a M6-8)"
                ),
            ),
            conferencia=(
                (
                    "submodalidades da PPIQ numa lista só",
                    "mudou: decisão do usuário de 21/12 — PPIQ única, e o texto diz PPIQ",
                ),
                (
                    "o que acontece depois da 50ª posição",
                    "resolvida: recomeça da 1ª, pela resposta institucional registrada na spec "
                    "184 (decisão 9, item 4)",
                ),
                (
                    "a vaga reservada sem candidato (item 7.6)",
                    "mudou: decisão do usuário de 21/12 — o Perfil declara a reversão por "
                    "esgotamento, que o texto escreve",
                ),
                ("PTT sem Regra Normativa", _CONFIRMADA),
                ("documentos com condição", _CONFIRMADA),
                ("limite de três convocados para a entrevista", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=2,
            lancada_em=date(2026, 12, 23),
            resumo_do_conteudo="bf5f339baa565e732699fd7606d5bbc869c3993b235836bcd366b749afbe2ef7",
            resumo_do_arquivo="bf76136e7e6ca1844fe43baf5f105fbd5c416e361c632d9b4e79f9e8bacc94e2",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_217,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 23),
                o_que=f"{_REGISTRO_DA_217} (AT-5)",
            ),
            conferencia=(
                (
                    "submodalidades da PPIQ numa lista só",
                    "mudou: decisão do usuário de 21/12 — PPIQ única, e o texto diz PPIQ",
                ),
                (
                    "o que acontece depois da 50ª posição",
                    "resolvida: recomeça da 1ª, pela resposta institucional registrada na spec "
                    "184 (decisão 9, item 4)",
                ),
                (
                    "a vaga reservada sem candidato (item 7.6)",
                    "mudou: decisão do usuário de 21/12 — o Perfil declara a reversão por "
                    "esgotamento, que o texto escreve",
                ),
                ("PTT sem Regra Normativa", _CONFIRMADA),
                ("documentos com condição", _CONFIRMADA),
                ("limite de três convocados para a entrevista", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=3,
            lancada_em=date(2026, 12, 24),
            resumo_do_conteudo="456322a2e12572ac8a56cf0644d1874c486ae6f5228871f02b8a992b880078c9",
            resumo_do_arquivo="f01700c334ba6ab1386696ad119ef0b609764104afb9e6b3700ad113f32d4037",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DE_24_12,
                papel=_PAPEL_DA_217,
                quando=date(2026, 12, 24),
                o_que=f"{_REGISTRO_DA_217} (AT-10, AT-12 e AT-13)",
            ),
            conferencia=(
                (
                    "submodalidades da PPIQ numa lista só",
                    "mudou: decisão do usuário de 21/12 — PPIQ única, e o texto diz PPIQ",
                ),
                (
                    "o que acontece depois da 50ª posição",
                    "resolvida: recomeça da 1ª, pela resposta institucional registrada na spec "
                    "184 (decisão 9, item 4)",
                ),
                (
                    "a vaga reservada sem candidato (item 7.6)",
                    "mudou: decisão do usuário de 21/12 — o Perfil declara a reversão por "
                    "esgotamento, que o texto escreve",
                ),
                ("PTT sem Regra Normativa", _CONFIRMADA),
                ("documentos com condição", _CONFIRMADA),
                ("limite de três convocados para a entrevista", _CONFIRMADA),
            ),
        ),
        VersaoDeReferencia(
            numero=4,
            lancada_em=date(2026, 12, 28),
            resumo_do_conteudo="8ab01ccd8f5d0291e2155f5e9657424ba4352c64e2633f3d69c6f1da59f3d8ed",
            resumo_do_arquivo="8f8171fd8e08c93c8f5a421474376b9c0f1a2c4e493e42c99bade0f3879f0ad1",
            revisao_de_dominio=RevisaoDeDominio(
                quem=_PROPOSTA_DA_238,
                papel=_PAPEL_DA_238,
                quando=date(2026, 12, 28),
                o_que=f"{_REGISTRO_DA_238} (CT-5)",
            ),
            conferencia=(
                (
                    "submodalidades da PPIQ numa lista só",
                    "mudou: decisão do usuário de 21/12 — PPIQ única, e o texto diz PPIQ",
                ),
                (
                    "o que acontece depois da 50ª posição",
                    "resolvida: recomeça da 1ª, pela resposta institucional registrada na spec "
                    "184 (decisão 9, item 4)",
                ),
                (
                    "a vaga reservada sem candidato (item 7.6)",
                    "mudou: decisão do usuário de 21/12 — o Perfil declara a reversão por "
                    "esgotamento, que o texto escreve",
                ),
                ("PTT sem Regra Normativa", _CONFIRMADA),
                ("documentos com condição", _CONFIRMADA),
                ("limite de três convocados para a entrevista", _CONFIRMADA),
            ),
        ),
    ),
)

MODELOS: tuple = (
    INGRESSO_POR_SORTEIO_SEM_RESERVA,
    CHAMADA_PUBLICA_POR_SORTEIO,
    INGRESSO_POR_SORTEIO_COM_RESERVA,
    BOLSISTA_POR_CARTA_E_ENTREVISTA,
    INGRESSO_POR_TITULOS_COM_RESERVA,
    CADASTRO_DE_RESERVA_POR_TITULOS_COM_RESERVA_DE_VAGAS,
)


@dataclass(frozen=True)
class Oferta:
    """Um modelo oferecido: a versão atual dele e o arquivo dela, já conferido pelo resumo."""

    modelo: ModeloDeReferencia
    versao: VersaoDeReferencia
    arquivo: dict

    @property
    def conteudo(self):
        return self.arquivo["conteudo"]


class Catalogo:
    """Os modelos e o lugar dos arquivos deles. Carregado uma vez por processo (research T-010)."""

    def __init__(self, modelos, raiz):
        self.modelos = tuple(modelos)
        self.raiz = raiz

    def modelo(self, chave):
        return next((modelo for modelo in self.modelos if modelo.chave == chave), None)

    def bytes_do_arquivo(self, chave, numero):
        caminho = self.raiz / chave / f"v{numero}.json"
        return caminho.read_bytes() if caminho.is_file() else None

    def arquivo_conferido(self, modelo, versao):
        """O arquivo lido, ou `None` quando falta ou não confere com o resumo registrado.

        **Não oferecer, e dizer no log** (research T-010). A suíte barra antes; isto é o que sobra
        para um arquivo corrompido no deploy, que não pode virar aplicação de conteúdo que ninguém
        revisou.
        """
        dados = self.bytes_do_arquivo(modelo.chave, versao.numero)
        if dados is None:
            logger.error(
                "modelo de referência %s, versão %s: o arquivo não existe",
                modelo.chave,
                versao.numero,
            )
            return None
        if hashlib.sha256(dados).hexdigest() != versao.resumo_do_arquivo:
            logger.error(
                "modelo de referência %s, versão %s: o arquivo não confere com o resumo "
                "registrado, e o modelo não é oferecido",
                modelo.chave,
                versao.numero,
            )
            return None
        return json.loads(dados)

    @cached_property
    def ofertas(self):
        ofertas = {}
        for modelo in self.modelos:
            versao = modelo.versao(modelo.atual) if modelo.atual is not None else None
            if versao is None:
                continue
            arquivo = self.arquivo_conferido(modelo, versao)
            if arquivo is not None:
                ofertas[modelo.chave] = Oferta(modelo, versao, arquivo)
        return ofertas

    def oferta(self, chave):
        return self.ofertas.get(chave)

    def arquivos_no_disco(self):
        """`{(chave, número)}` de todo `v<N>.json` que o pacote traz."""
        achados = set()
        if not self.raiz.is_dir():
            return achados
        for pasta in self.raiz.iterdir():
            if not pasta.is_dir():
                continue
            for arquivo in pasta.iterdir():
                if casou := _ARQUIVO_DE_VERSAO.match(arquivo.name):
                    achados.add((pasta.name, int(casou["numero"])))
        return achados

    def problemas(self):
        """As dez regras do contrato do arquivo, para todo modelo e toda versão registrada.

        Cada problema nomeia a chave e a versão (FR-10431): quem lê a falha da suíte precisa saber
        qual arquivo abrir sem procurar.
        """
        problemas = []
        chaves = [modelo.chave for modelo in self.modelos]
        for repetida in sorted({chave for chave in chaves if chaves.count(chave) > 1}):
            problemas.append(f"{repetida}: a chave se repete no catálogo")
        registradas = set()
        for modelo in self.modelos:
            problemas += [f"{modelo.chave}: {texto}" for texto in _problemas_do_modelo(modelo)]
            for versao in modelo.versoes:
                registradas.add((modelo.chave, versao.numero))
                rotulo = f"{modelo.chave}, versão {versao.numero}"
                problemas += [
                    f"{rotulo}: {texto}" for texto in self._problemas_da_versao(modelo, versao)
                ]
        # 6 — todo arquivo tem versão no registro: um arquivo sem registro é conteúdo que nenhum
        # resumo prende, e ninguém saberia se ele mudou.
        for chave, numero in sorted(self.arquivos_no_disco() - registradas):
            problemas.append(f"{chave}, versão {numero}: o arquivo não está no registro")
        return problemas

    def _problemas_da_versao(self, modelo, versao):
        problemas = []
        dados = self.bytes_do_arquivo(modelo.chave, versao.numero)
        # 6 — toda versão registrada tem arquivo (FR-10404).
        if dados is None:
            return ["regra 6: a versão está no registro e o arquivo não existe"]
        # 1 — o arquivo é o que foi lançado (FR-10403, SC-4206).
        if hashlib.sha256(dados).hexdigest() != versao.resumo_do_arquivo:
            problemas.append(
                "regra 1: o arquivo mudou depois de lançado — o resumo dele não é o registrado. "
                "Mudar uma versão lançada é lançar outra"
            )
        try:
            arquivo = json.loads(dados)
        except ValueError:
            return [*problemas, "o arquivo não é JSON"]
        # 2 — o conteúdo é o que o evento de aplicação vai dizer que foi.
        if canonical_sha256(arquivo.get("conteudo")) != versao.resumo_do_conteudo:
            problemas.append("regra 2: o resumo do conteúdo não é o registrado")
        # 7 — a revisão de domínio registrada (FR-10432). A suíte confere que existe, e não o que
        # ela diz.
        if versao.revisao_de_dominio is None or not versao.revisao_de_dominio.preenchida:
            problemas.append("regra 7: a versão não tem o registro da revisão de domínio")
        problemas += forma.conferir_arquivo(arquivo, ancora_id=modelo.ancora).problemas
        return problemas


def _problemas_do_modelo(modelo):
    problemas = []
    if not _CHAVE.match(modelo.chave or ""):
        problemas.append("a chave tem de ser minúsculas, algarismos e hífens")
    if not modelo.nome or len(modelo.nome) > NOME_MAXIMO:
        problemas.append(f"o nome é obrigatório e tem no máximo {NOME_MAXIMO} caracteres")
    if not modelo.finalidade or len(modelo.finalidade) > FINALIDADE_MAXIMA:
        problemas.append(
            f"a finalidade é obrigatória e tem no máximo {FINALIDADE_MAXIMA} caracteres"
        )
    if modelo.categoria not in ModeloDeEdital.Categoria.values:
        problemas.append("a categoria não é da lista fechada da 188")
    if not modelo.edital_de_referencia.strip():
        problemas.append("o modelo não diz de que edital de referência foi adaptado")
    if not (modelo.pergunta_da_ancora.strip() and modelo.da_ancora.strip()):
        problemas.append("a âncora não tem a pergunta e o nome que a tela mostra")
    numeros = [versao.numero for versao in modelo.versoes]
    if len(numeros) != len(set(numeros)):
        problemas.append("um número de versão se repete")
    if modelo.atual is not None and modelo.atual not in numeros:
        problemas.append(f"a versão atual ({modelo.atual}) não está no registro")
    return problemas


@functools.cache
def do_pacote():
    return Catalogo(MODELOS, files(__package__) / "modelos")


def atual():
    """O catálogo desta entrega. A suíte o substitui pelo do modelo sintético, por fixture."""
    return do_pacote()
