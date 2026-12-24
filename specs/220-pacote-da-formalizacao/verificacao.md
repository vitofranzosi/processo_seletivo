# Verificação: a organização do pacote da formalização

Em 24/12/2026, na branch da feature, sobre a `main` em `2e4eab76a`.

## Suíte

- `make lint check`: verde.
- PostgreSQL, `DB_NAME` próprio, 4 workers: **290 passaram**, nenhum pulado. Cobre `tests/unit/formalizacao`,
  `tests/integration/formalizacao`, os três arquivos de interface da formalização, o de desempenho, a jornada no navegador, o
  cenário de treinamento, as renúncias que passam pelo pacote e a varredura de citações.
- Numa segunda rodada, com os vizinhos (portas, responsáveis, atividades, arquivo indisponível, papel da formalização, cenários de
  treinamento) e de novo a formalização inteira: **477 passaram**.
- Depois da relação em matriz (D-007): `make lint check` verde; `tests/unit/formalizacao`, `tests/integration/formalizacao`, a
  jornada no navegador e a varredura de citações, **218 casos**. Os vizinhos não foram rodados de novo: nenhum lê a relação.
- **A suíte inteira não foi rodada**: havia outras sessões no mesmo cluster. Fica para o CI.

## Um pacote real

Sobre uma cópia do banco da auditoria (Edital fictício SIM77/2026, dois cursos), com os mesmos comandos do download. O ZIP está em
[exemplos](exemplos/). Cinco pessoas, 21 documentos.

```text
formalizacao-SIM77-2026-20261224-0950-a19a45.zip
├── Conferência técnica.csv
├── Relação de pessoas e documentos.csv
├── Técnico em Informática para Internet — Noturno/
│   ├── Bernardo Treinamento C77-02 (INS-2026-9RR5829H)/
│   │   ├── Bernardo Treinamento C77-02 - CPF.pdf
│   │   ├── Bernardo Treinamento C77-02 - Comprovante de residência.pdf
│   │   ├── Bernardo Treinamento C77-02 - Documento de identificação com….pdf
│   │   └── Bernardo Treinamento C77-02 - Histórico escolar e certificad….pdf
│   ├── Davi Treinamento C77-04 (INS-2026-CZTKHDVN)/          (4 documentos)
│   └── Fernando Treinamento C77-06 (INS-2026-5K8WX2B2)/      (4 documentos)
└── Técnico em Logística — Vespertino/
    ├── Heitor Treinamento C77-08 (INS-2026-5M3K3T58)/        (4 documentos)
    └── Isadora Treinamento C77-09 (INS-2026-4RQ5DSMP)/       (5 documentos)
```

| O que se conferiu | Resultado |
|---|---|
| SHA-256 de cada PDF contra a conferência técnica | 21 de 21 |
| Caminho interno mais longo | 160 caracteres, o limite; o corte apareceu em 6 dos 21 arquivos |
| Dois pacotes no mesmo minuto | `…-0950-a19a45.zip` e `…-0950-49f4c8.zip` |
| Relação do pacote de todos | cinco linhas, uma por pessoa, e seis colunas de documento |
| Pacote parcial, com um arquivo da Isadora apagado na cópia | 4 de 5; a linha dela diz *não* em *No pacote*, *arquivo indisponível* no CPF e nenhum ✓ |
| Heitor exportado sozinho | na mesma pasta `Técnico em Logística — Vespertino/` |
| Extração com a ferramenta do macOS | acentos, travessão e `…` certos |
| [A relação no Excel para Mac em português](capturas/relacao-no-excel.jpg) | cada campo na sua coluna, e o ✓ desenhado |

**O que se viu e fica assim:** o CSV não guarda largura de coluna. Os nomes dos documentos, no título das colunas, aparecem cortados,
e as datas, como `####`, até alguém alargá-las.

## Não verificado

- **O formato com o Registro Acadêmico** (P-1; SC-5955).
- **Excel e Explorer no Windows.** O separador foi testado no Mac, e o limite de 259 é conta, e não extração real.
- **O download pela tela com este banco.** O pacote do exemplo saiu do comando que a tela chama; a tela é coberta pela
  jornada no navegador, com os dados da suíte.
