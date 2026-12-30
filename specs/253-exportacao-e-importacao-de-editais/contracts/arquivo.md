# Contrato: o arquivo de Edital exportado (253)

Contrato `gps.edital.exportacao/1`. Um zip, de extensão `.gps`, com exatamente estes itens:

| Item | O que é |
|---|---|
| `manifesto.json` | de onde veio, o resumo do conteúdo, os indicadores e a lista de anexos |
| `conteudo.json` | o conteúdo da versão que vigorava, como foi publicado |
| `anexos/<sha256>` | os bytes de um anexo; o nome é o resumo deles, em 64 dígitos hexadecimais |

Qualquer outro item recusa o arquivo.

## `manifesto.json`

| Chave | Conteúdo |
|---|---|
| `contrato` | `gps.edital.exportacao/1` |
| `versao_do_conteudo` | a `schemaVersion` do conteúdo |
| `resumo_do_conteudo` | `canonical_sha256` do conteúdo; na origem, é o `content_hash` da versão |
| `origem.edital`, `origem.titulo`, `origem.situacao` | identificação do Edital de origem, para a ficha |
| `origem.unidade` | `codigo`, `sigla` e `nome` |
| `origem.producao` | se a instalação de origem é de produção |
| `origem.exportado_em`, `origem.vigente_desde`, `origem.publicacoes` | instantes e quantas publicações a versão consolida |
| `instalacao.recursos` | os indicadores da tabela abaixo |
| `instalacao.fontes_do_sorteio` | os nomes das fontes que a origem oferece |
| `depois_de_publicar` | o que existia na origem, da segunda tabela |
| `anexos[]` | `id`, `rotulo`, `nome`, `sha256` e `tamanho` de cada anexo |

O manifesto não leva nome de pessoa, endereço de servidor, credencial nem segredo.

## Os recursos da instalação (FR-15704, FR-15742)

Lista fechada. O nível vale quando a origem e o destino diferem; a última coluna diz quando a diferença alcança o Edital.

| Chave | Como a tela chama | Nível | Alcança o Edital quando |
|---|---|---|---|
| `renuncia_a_vaga` | Renúncia à vaga | pede revisão | algum Perfil tem marco classificatório |
| `avisos_aos_candidatos` | Avisos por e-mail aos candidatos | pede revisão | sempre |
| `avisos_de_desfecho` | E-mail com o resultado da convocação | pede revisão | algum Perfil tem marco classificatório |
| `verificacao_por_video` | Verificação por vídeo | impede a publicação, se falta no destino; informa, se só o destino tem | alguma Etapa admite vídeo |
| `central_de_captacao` | Central de captação | informa | sempre |
| `comunicados_do_edital` | Comunicados na página do Edital | informa | sempre |
| `suspensao_das_inscricoes` | Suspensão das inscrições | informa | sempre |
| *(fontes do sorteio)* | Fonte do sorteio | pede uma escolha para importar (FR-15745) | o Edital declara fonte que o destino não oferece |
| *(versão do conteúdo)* | Versão do GPS | impede a importação, se a do arquivo é mais nova; informa, se é anterior | sempre |

## O que existia depois da publicação (FR-15705, FR-15750)

| Chave | Forma | Como a tela diz |
|---|---|---|
| `agendas` | nomes de Etapa | Agenda da Etapa «nome» |
| `orientacoes_de_atendimento` | sim ou não | Orientações para o atendimento da convocação |
| `textos_depois_da_vaga` | nomes de Perfil | Texto para depois da vaga confirmada, em «nome» |
| `sequencias_transcritas` | nomes de Perfil | Sequência de convocação transcrita na ocupação, em «nome» |
| `documentos_da_formalizacao` | sim ou não | Documentos encaminhados ao setor que formaliza |

A conferência acrescenta o que sempre se faz no destino, exista ou não na origem: a Equipe do Processo e a alocação por Etapa, e a escolha da autoridade ao publicar.

## A leitura (FR-15710)

Na ordem, e a primeira falha recusa:

1. o arquivo cabe no limite;
2. é um zip, com `manifesto.json` e `conteudo.json`, e nenhum item fora da lista;
3. cada item cabe no limite dele, pelo tamanho declarado **e** pelo lido;
4. há no máximo 40 anexos, e o total descomprimido cabe no limite;
5. os dois JSON são legíveis, em UTF-8, sem chave repetida e com no máximo 32 níveis, uns dentro dos outros — medidos antes de interpretar, como na `183`;
6. o contrato é o deste documento;
7. a versão do conteúdo não é mais nova que a da instalação, nem anterior à que o GPS converte;
8. o resumo do conteúdo confere com o do manifesto;
9. cada anexo confere com o nome dele e começa como PDF;
10. os anexos presentes são os que o manifesto declara, e todo anexo que o conteúdo cita está presente.

**O resumo confere, e o conteúdo ainda pode não ser um Edital.** Depois da leitura, o que não tem a forma que o GPS grava — texto onde se espera objeto, data que não existe, referência que não leva a lugar nenhum, rótulo que não cabe, duas ordens iguais de anexo — é recusado como arquivo inconsistente, com frase, sem gravar nada (FR-15714).

**O manifesto não entra em resumo nenhum**, e por isso nada dele é gravado nem mostrado sem conferência: a origem vai à tela e à trilha só nas chaves conhecidas, com os textos cortados, e sempre como declarada; o nome do anexo só vale se for o que o envio comum aceitaria — termina em `.pdf`, sem caractere de controle, aspas nem barra —, e do contrário o anexo se chama `anexo.pdf`; e a conferência lista os anexos pelo rótulo do conteúdo e pelo tamanho dos bytes que vieram, que é o que será gravado.

## O registro da importação

Evento `IMPORTAR_EDITAL_EXPORTADO` no Edital de destino. O `detalhe`:

| Chave | Conteúdo |
|---|---|
| `versao` | 1 |
| `contrato` | o do arquivo |
| `arquivo` | `nome`, `sha256`, `bytes` |
| `resumo_do_conteudo` | o do manifesto |
| `versao_do_conteudo` | `do_arquivo` e `aplicada` |
| `origem` | a do manifesto |
| `revisar` | os itens a revisar, como na `188` |
| `diferencas` | as diferenças entre as instalações que a conferência mostrou |
| `fonte_trocada` | `de` e `para`, quando a fonte do sorteio foi escolhida ao importar; senão, nulo |
| `resumo` | as contagens do que entrou |
| `refazer` | o que se refaz depois de publicar |
| `retrato` | por parte da configuração, `{identidade do item: resumo}` |

O registro da exportação é o evento `EXPORTAR_EDITAL` no Edital de origem, com `arquivo`, `resumo_do_conteudo` e `vigente_desde`.
