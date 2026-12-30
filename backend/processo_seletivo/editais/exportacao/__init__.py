"""O arquivo de Edital exportado: levar a configuração de uma instalação do GPS a outra (255).

**O que é.** Mais uma origem para o ponto de partida da composição, ao lado do Edital anterior
(`023`), do modelo da instituição (`188`), do modelo do GPS (`201`) e do arquivo de configuração
(`183`). O arquivo leva o **conteúdo publicado** de um Edital, os bytes dos anexos e a descrição da
origem; a importação o grava pela mesma rotina das outras origens, com identidades novas.

**O que não é.** Não é cópia de banco, não leva execução nem pessoa, e não cria modelo na
biblioteca. Também não é o contrato da `183`: aquele é para quem lê um edital em PDF e não leva a
Classificação; este é o próprio conteúdo canônico, que já tem versão e conversão (D-001).

**Por que puro.** Os quatro módulos daqui não tocam o banco: recebem bytes e dicionários e
devolvem estruturas. Quem lê e grava é `editais/application/exportacao.py`.
"""

from dataclasses import dataclass

CONTRATO = "gps.edital.exportacao/1"
EXTENSAO = ".gps"
TIPO = "application/vnd.gps.edital+zip"
#: Como o zip começa. É o que distingue o arquivo exportado do JSON da `183` (FR-15920).
ASSINATURA_DE_ZIP = b"PK"

MANIFESTO = "manifesto.json"
CONTEUDO = "conteudo.json"
PASTA_DOS_ANEXOS = "anexos/"


@dataclass(frozen=True)
class Limites:
    """Os limites da leitura (D-011). Vêm das configurações, e por isso entram por parâmetro."""

    arquivo: int
    descomprimido: int
    conteudo: int
    anexo: int
    manifesto: int = 256 * 1024
    anexos: int = 40
    #: Quantos níveis de lista e objeto, uns dentro dos outros. O maior modelo do GPS tem menos de
    #: dez; é o mesmo teto do arquivo de configuração (183).
    profundidade: int = 32


def limites():
    from django.conf import settings

    return Limites(
        arquivo=settings.EDITAL_EXPORTADO_LIMITE_BYTES,
        descomprimido=settings.EDITAL_EXPORTADO_LIMITE_DESCOMPRIMIDO_BYTES,
        conteudo=settings.EDITAL_EXPORTADO_LIMITE_DO_CONTEUDO_BYTES,
        anexo=settings.EDITAL_ANEXOS_LIMITE_BYTES,
        profundidade=settings.EDITAL_IMPORTACAO_PROFUNDIDADE,
    )


def megabytes(valor: int) -> str:
    """O tamanho como a pessoa lê: em kB abaixo de 1 MB, e em MB daí em diante."""
    if valor < 1024 * 1024:
        return f"{max(round(valor / 1024), 1)} kB"
    return f"{valor / (1024 * 1024):.1f}".rstrip("0").rstrip(".").replace(".", ",") + " MB"
