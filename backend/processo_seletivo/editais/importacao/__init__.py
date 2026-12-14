"""O arquivo de configuração do Edital: leitura, tradução e a skill oficial (183).

**O que é.** A importação é uma nova origem para o ponto de partida da composição, ao lado do
reaproveitamento (`023`). Um arquivo no contrato `gps.edital.configuracao/1` — produzido pela skill
oficial a partir do PDF, por outro sistema, por um script ou à mão — é lido, traduzido para o
rascunho e gravado pelos mesmos comandos que a tela usa.

**O que não é.** Não é um segundo caminho de gravação: as regras do domínio continuam em
`replace_draft`, e este pacote não as repete. Não é dependência de IA: o GPS lê JSON, e a skill é só
um dos produtores possíveis.

**Por que puro.** Leitura e tradução não tocam o banco: recebem bytes e devolvem estruturas. É o que
permite testá-las sem PostgreSQL e conferir uma importação sem gravar (`editais/application/
importacao.py`). Os recursos — o esquema, o núcleo da skill e os exemplos — moram em `recursos/`, e
são a fonte única do que o GPS valida e do que a gestão oferece para baixar (FR-8553).
"""

from pathlib import Path

CONTRATO = "gps.edital.configuracao/1"
PREFIXO_DO_CONTRATO = "gps.edital.configuracao/"
RECURSOS = Path(__file__).resolve().parent / "recursos"
ESQUEMA = RECURSOS / "esquema.json"
