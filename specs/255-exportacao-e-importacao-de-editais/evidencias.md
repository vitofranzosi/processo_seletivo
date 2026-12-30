# Evidências: exportar e importar Editais entre instalações (255)

Medidas em 30/12/2026, sobre a `main` em `695263131`, contra PostgreSQL local. O estudo de viabilidade deixou sete lacunas; esta página diz como cada uma foi fechada. As capturas estão em [`evidencias/capturas/`](evidencias/capturas/).

## Estruturais

| O que se mediu | Resultado | Onde |
|---|---|---|
| Os seis modelos do GPS: aplicar, publicar, exportar, importar e publicar no destino | Nos seis, nenhuma diferença fora do que a cópia não aplica; nenhuma identidade da origem no destino | `test_exportacao_nos_modelos.py::test_o_modelo_exportado_e_importado_e_o_mesmo_edital` |
| A base rica do `023` (sorteio, cota, desempate por fato, corte que governa Etapa, anexo ligado a documento), importada em outra Unidade | Mais de vinte identidades trocadas, nenhuma em comum; anexo com os mesmos bytes, como arquivo próprio do rascunho | `test_exportacao.py` |
| Retificação em vigor e Retificação de vigência futura | A primeira vai no arquivo; a segunda não, e a tela de exportar a nomeia | `test_a_retificacao_em_vigor_vai_e_a_de_vigencia_futura_nao` |
| Arquivo de versão anterior do conteúdo | Os modelos gravados numa versão anterior entram convertidos, e o que entra é o que o GPS aplica hoje daquele modelo | `test_o_arquivo_de_versao_anterior_entra_convertido` |
| Arquivo de versão posterior | Recusado na leitura, com a orientação de atualizar a instalação | `test_a_versao_do_conteudo_e_conferida_antes_do_resumo` |
| Arquivo com dez anexos e mais de 20 MB, pela tela | Conferido e importado em 2,3 s; os dez anexos chegam com os mesmos resumos | `test_dez_anexos_e_mais_de_vinte_megabytes_passam_pela_tela` |
| O arquivo de um certame executado até a matrícula | Nenhum nome, CPF, e-mail, protocolo nem identificador de inscrição no arquivo; o destino não ganha inscrição, chamada nem Requerimento | `test_o_arquivo_do_certame_executado_nao_traz_ninguem` |

## Funcionais

| O que se conduziu no Edital importado | Resultado | Onde |
|---|---|---|
| Classificação e Etapas dos seis modelos, pelas verificações da `201` | O efeito que a cláusula de cada modelo declara vale no importado | `test_o_modelo_exportado_e_importado_e_o_mesmo_edital` |
| Certame por títulos, do modelo do GPS: comissão, 9 inscrições, ordem, corte, verificação com um indeferimento e uma ausência, análise, apuração e faixa seguinte | Igual ao ensaiado, pessoa a pessoa | `test_exportacao_certame.py` |
| O mesmo roteiro, por sorteio | As mesmas garantias em cada certame e ordens do mesmo tamanho; a ordem é outra, por desenho, e com ela a vaga da ampla e as filas | idem |
| Recurso | Interposto contra o Resultado do Edital importado, sob a janela que a origem publicou | `test_o_recurso_se_interpoe_no_edital_importado` |
| Convocação com Requerimento de Matrícula | A convocada abre o Requerimento no portal | `test_a_convocada_do_edital_importado_recebe_o_requerimento` |
| Aceite e planilha de matrícula | A planilha sai do Edital importado, com as convocadas | `test_a_planilha_de_matricula_sai_do_edital_importado` |
| Edital encerrado | Exporta a versão que vigorava | `test_o_edital_encerrado_se_exporta_com_o_que_vigorava` |

Os cinco últimos rodam **com os privilégios da role de produção** (`como_producao`): exportar e importar não dependem de privilégio que só a suíte tem.

## O documento

O texto do documento que o destino publica foi comparado, linha a linha, com o da origem, nos seis modelos (`pdftotext -layout`). Descontadas as linhas que são de cada Edital — identificação, Processo, contato, datas, paginação e o resumo do conteúdo —, **os seis são iguais**. O teste pula onde não há `pdftotext`.

## Robustez

- Treze formas de arquivo ruim terminam em recusa com frase para quem compõe: zip vazio, item com caminho, anexo com nome que não é resumo, anexo trocado, chave repetida, `NaN`, conteúdo fundo demais, texto que não é UTF-8.
- Cinco limites recusam antes de interpretar: arquivo, conteúdo, anexo, total descomprimido e quantidade de anexos. Um conteúdo de 8 MB que cabe em poucos kB comprimidos para no limite.
- **Um byte trocado por vez**, ao longo do arquivo inteiro: toda troca termina em recusa ou em leitura, e nunca em outra exceção. Esse teste achou um erro de descompressão que escapava da leitura (`zlib.error`), corrigido.
- Nenhuma das nove recusas dos comandos grava linha, evento ou avanço de revisão.
- O arquivo trocado entre conferir e importar, e o vínculo de outra pessoa, não gravam.

## Visuais

Jornada no navegador, a 1280 px e a 375 px, sem violação da política de conteúdo e sem rolagem horizontal:

| Tela | Captura |
|---|---|
| Exportar a configuração | `…-1280--01-exportar.png`, `…-375--01-exportar.png` |
| Conferência dentro do formulário, com o arquivo ainda escolhido | `…--02-conferencia.png` |
| Composição com a faixa de origem | `…--03-composicao.png` |
| Revisão com o que mudou desde a importação | sem captura guardada: a página inteira passa de 1,5 MB. A jornada a abre e confere o título, a 1280 e a 375 px |
| Arquivo recusado | `test_trocar_o_arquivo…-02-recusado.png` |
| Fonte do sorteio a escolher, e escolhida | `test_a_escolha_da_fonte…-02-fonte-a-escolher.png`, `…-03-fonte-escolhida.png` |

## O que a implementação achou

- **A fonte do sorteio que o destino não tem não pode ficar para depois.** O rascunho recusa fonte que a instalação não consulta. O Edital ensaiado com a fonte de demonstração nem seria gravado em produção. A fonte passou a ser escolhida na conferência (D-013, FR-15945).
- **A extração do sorteio não se reusa.** O segundo certame tentou usar a do primeiro e foi recusado pelo GPS (`occurrence_precedes_freeze`).
- **Um erro de descompressão escapava da leitura do zip.** Achado pelo teste de bytes trocados.

## A suíte

Em 30/12/2026, contra PostgreSQL, com os grupos `assistente` e `navegador`, 4 workers:

- **Suíte completa, antes dos últimos ajustes**: 32.670 passando, 34 pulados e 8 falhas, em 1.286 s. As oito eram registros que os guardiões pedem de toda tela nova — inventário de rotas com POST, folha de estilo por tela, rótulo da operação na trilha, estado da spec —, uma citação a requisito ainda não escrito, o rótulo do campo de arquivo (que a jornada da `244` procura) e o teto de consultas do Centro (D-014).
- **Depois dos ajustes**: as telas, as jornadas, os guardiões da raiz, autorização, segurança, contrato, editais, importação, novidades e JavaScript — 17.253 passando, sem falha. A suíte inteira sobre o commit final fica com a CI.

## O que não foi medido

- Uma pessoa da equipe usando as telas (SC-8906).
- Duas instalações de fato separadas, com versões diferentes do GPS. A versão anterior foi exercitada com os arquivos dos modelos; a posterior, com um arquivo montado.
- O proxy da instalação de produção recebendo o arquivo de 32 MB: o limite de 60 MB da gestão está no manual, e não foi exercitado aqui.
