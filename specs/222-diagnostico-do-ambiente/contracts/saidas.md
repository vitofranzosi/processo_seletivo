# Contrato — o comando e o endereço de monitoramento

## 1. O comando

```
manage.py diagnosticar_ambiente [--completo] [--json] [--origem comando|rotina]
```

| Opção | Efeito |
|---|---|
| (nenhuma) | Verificação contínua, saída legível |
| `--completo` | Verificação completa (FR-12415) |
| `--json` | A mesma informação, estruturada (FR-12458) |
| `--origem` | Quem pediu, para o registro da execução (FR-12453). O padrão é `comando`; a verificação local do servidor passa `rotina` |

No servidor, pelo roteiro do manual: `sudo ps-manage diagnosticar_ambiente --completo`.

### 1.1 Códigos de saída (FR-12459, D-015)

| Código | Caso |
|---|---|
| `0` | veredito "pronto" ou "pronto com ressalvas" |
| `1` | veredito "não comprovado" |
| `2` | veredito "comprometido" |
| `3` | execução impossível: banco fora do ar, ou outra verificação em curso |

Um `3` isolado pode ser só a verificação completa que alguém pediu no mesmo instante. Por isso a
verificação local do servidor alerta nele quando se repete (D-015).

**Os números `1` e `2` colidem com os do interpretador**: `1` é também a saída de um processo que
quebrou antes de o comando começar, e `2`, a de um argumento errado. Duas defesas, achadas na
implementação:

- dentro do comando, toda exceção inesperada sai com `3`;
- fora dele, a verificação local só aceita um `1` ou um `2` quando a saída traz a linha
  `VEREDITO:`. Sem ela, o comando não concluiu, e o código é lido como `3`.

### 1.2 A saída legível (FR-12457, FR-12460)

A ordem é fixa. Os valores abaixo são ilustrativos.

```
Diagnóstico do ambiente — verificação completa
Ambiente: produção · versão 2e4eab76a1c3, construída em 22/12/2026 14:10
Executado em 24/12/2026 08:02:11 -03, em 3,4 s, por este processo.
A configuração lida é a deste processo. Os processos da aplicação que já
estavam no ar podem ter lido outra: confira que o serviço subiu depois da
última mudança do arquivo de ambiente.

VEREDITO: COMPROMETIDO
  1 verificação crítica em falha · 2 críticas não verificadas

CAPACIDADES
  Inscrição de candidatos            operacional
  Acesso da equipe institucional     operacional
  Submissão de documentos            atenção
  Avaliação e classificação          operacional
  Geração de publicações             operacional
  Convocação e notificações          COMPROMETIDA
  Formalização                       atenção
  Recuperação de dados               NÃO COMPROVADA
  A situação representa a evidência técnica disponível, e não a
  certificação de um fluxo funcional completo.

ROTINAS AGENDADAS
  [falha]        Despacho dos avisos (crítica)
                 Sem execução bem-sucedida há 42 min; a tolerância é de 15.
                 O que depende disso: os avisos de resultado, de chamada e da
                 convocação publicada não saem.
                 O que fazer: no servidor, `systemctl status ps-avisos.timer`.
  [operacional]  Limpeza
                 Última execução bem-sucedida há 5 h.
  ...

INFRAESTRUTURA — fornecido pela infraestrutura
  [não verificado] Último teste de restauração (crítica)
                 Nenhuma evidência no local declarado.
                 O que fazer: a infraestrutura registra o ensaio com
                 `ps-registrar-restauracao`.
  ...
```

Regras da saída legível:

- os grupos vêm na ordem: Ambiente, Banco de dados, Documentos e arquivos, Correio, Entrada da
  equipe, Rotinas agendadas, Sorteio, Infraestrutura;
- dentro do grupo, primeiro o que está em falha, depois "não verificado" e "não configurado",
  depois atenção, depois o resto;
- "o que depende disso" e "o que fazer" só aparecem fora de operacional e de "não se aplica";
- a criticidade aparece só quando é crítica;
- o grupo Infraestrutura traz no título que as evidências foram fornecidas, e não verificadas pelo
  GPS (FR-12441);
- fora de produção, a segunda linha diz o ambiente e avisa que o veredito não vale como prontidão
  de produção.

### 1.3 A saída estruturada

```json
{
  "esquema": 1,
  "ambiente": "producao",
  "versao": {"commit": "2e4eab76a1c3", "construida_em": "2026-12-22T14:10:00-03:00"},
  "execucao": {
    "id": "…",
    "conjunto": "completa",
    "origem": "comando",
    "iniciada_em": "2026-12-24T08:02:11-03:00",
    "duracao_ms": 3412
  },
  "veredito": "comprometido",
  "capacidades": [
    {"codigo": "inscricao-de-candidatos", "nome": "Inscrição de candidatos", "situacao": "operacional"}
  ],
  "verificacoes": [
    {
      "codigo": "rotina-despacho-dos-avisos",
      "nome": "Despacho dos avisos",
      "grupo": "Rotinas agendadas",
      "criticidade": "critica",
      "aplicabilidade": "opcional",
      "situacao": "falha",
      "nivel": "disponivel",
      "origem": "gps",
      "evidencia": "Sem execução bem-sucedida há 42 min; a tolerância é de 15.",
      "depende": "Os avisos de resultado, de chamada e da convocação publicada não saem.",
      "o_que_fazer": "No servidor, `systemctl status ps-avisos.timer`.",
      "responsavel": "infraestrutura",
      "verificado_em": "2026-12-24T08:02:12-03:00",
      "vale_ate": "2026-12-24T08:17:12-03:00",
      "duracao_ms": 3
    }
  ]
}
```

- **`esquema`** muda quando um campo deixa de existir ou muda de sentido. Campo novo não o muda.
- **Os valores de `situacao`, `nivel`, `criticidade`, `aplicabilidade`, `origem`, `conjunto` e
  `veredito`** são os da spec, em minúsculas, sem acento e com hífen: `nao-verificado`,
  `pronto-com-ressalvas`, `nao-comprovado`.
- **Os códigos das capacidades:** `inscricao-de-candidatos`, `acesso-da-equipe-institucional`,
  `submissao-de-documentos`, `avaliacao-e-classificacao`, `geracao-de-publicacoes`,
  `convocacao-e-notificacoes`, `formalizacao`, `recuperacao-de-dados`.
- **Nenhum campo traz segredo nem dado pessoal** (FR-12403, FR-12404). O endereço de um serviço,
  quando aparece na evidência, é só servidor e porta (FR-12405).

## 2. O endereço de monitoramento

```
GET /diagnostico
```

Fora de `/api/v1`, ao lado de `/health` e de `/readiness`: é operacional, e não contrato
institucional. Sem autenticação da aplicação; a restrição é do proxy (FR-12463).

| Situação | Código HTTP | Corpo |
|---|---|---|
| Última contínua "pronto" | 200 | `{"veredito": "pronto", "idade_segundos": 142}` |
| Última contínua "pronto com ressalvas" | 200 | `{"veredito": "pronto-com-ressalvas", "idade_segundos": 142}` |
| Última contínua "não comprovado" | 503 | `{"veredito": "nao-comprovado", "idade_segundos": 142}` |
| Última contínua "comprometido" | 503 | `{"veredito": "comprometido", "idade_segundos": 142}` |
| Última contínua mais velha que 15 minutos | 503 | `{"veredito": "nao-comprovado", "idade_segundos": 2710}` |
| Nenhuma execução contínua registrada | 503 | `{"veredito": "nao-comprovado", "idade_segundos": null}` |
| Banco fora do ar | 503 | `{"veredito": "nao-comprovado", "idade_segundos": null}` |

- **Lê, e não executa** (FR-12461). Uma consulta custa uma leitura de uma linha.
- **Não diz qual verificação falhou.** Quem quer saber roda o comando ou abre a página.
- **O 503 no "não comprovado" é deliberado para o monitor.** O servidor que acabou de ser
  implantado responde 503 até a primeira contínua completa e até as evidências existirem. O
  procedimento de implantação aponta o monitor para este endereço **depois** disso, e o `/health`
  continua sendo o endereço de disponibilidade.

### 2.1 No proxy

```nginx
location = /diagnostico {
    allow <IP_MONITORAMENTO>;
    allow 127.0.0.1;
    deny all;
    proxy_pass http://127.0.0.1:8000;
    # os mesmos cabeçalhos de /readiness
}
```

## 3. Quem chama o quê

| Quem | O que chama | Com que frequência |
|---|---|---|
| Quem implanta | `diagnosticar_ambiente --completo` | Depois de cada ativação |
| `ps-verificar` | grava as evidências do certificado e da verificação externa, e então chama `diagnosticar_ambiente` e alerta pelo código de saída | A cada 5 minutos |
| Monitor externo | `GET /diagnostico` | De 1 a 5 minutos |
| A página da feature seguinte | a mesma função que o comando chama | Sob demanda |

Não há temporizador próprio para a verificação contínua: quem a executa é o `ps-verificar`, que já
roda de cinco em cinco minutos (FR-12469). Dois temporizadores para a mesma execução disputariam a
vez, e um deles sairia sempre com o código `3`.
