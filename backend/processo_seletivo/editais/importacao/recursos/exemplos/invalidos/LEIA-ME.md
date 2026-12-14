# Exemplos que o GPS recusa

Cada arquivo é o `../validos/curso-com-polos.json` com um defeito só. A tabela diz em que camada o GPS
recusa e um trecho da mensagem. É lida pelos testes do GPS: mudar uma linha aqui sem mudar o GPS
reprova a suíte.

| Arquivo | Camada | A mensagem contém |
|---|---|---|
| versao-2.json | leitura | este GPS lê a versão gps.edital.configuracao/1 |
| campo-desconhecido.json | leitura | «publicar_automaticamente» não faz parte do formato |
| chave-repetida.json | leitura | aparece duas vezes no mesmo objeto |
| ref-repetida.json | leitura | é usada por mais de um objeto |
| ref-inexistente.json | leitura | «polo-a-ppiq» não existe neste arquivo |
| ampla-nas-reservadas.json | leitura | não é lista reservada |
| vagas-incertas.json | traducao | as vagas imediatas estão incertas no arquivo |
| evento-invertido.json | dominio | não pode ser posterior ao término |
| barema-que-nao-fecha.json | dominio | precisa ser a soma das máximas dos critérios do barema |
