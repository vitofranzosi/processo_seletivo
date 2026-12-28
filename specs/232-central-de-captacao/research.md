# Research: Central de captação (232)

## D-001: App própria, `captacao`, e de ponta

A página não é da gestão (não há login nem ato) nem do candidato. Segue `diagnostico` e `integracao_ifes_ads`: lê as outras apps e nenhuma a importa.
Das telas da gestão ela só reusa duas regras do relatório, a leitura num instante só e a omissão complementar, para que haja uma regra e não duas.

## D-002: Consulta periódica, e não conexão aberta

O manual prevê 5 workers síncronos. Uma conexão aberta por televisão ocuparia um deles o tempo todo. A consulta a cada 10 segundos custa
milissegundos.

## D-003: A tela compara leituras, e o servidor não manda acontecimentos

O protótipo previa uma fila de eventos. Comparar a leitura nova com a anterior diz o mesmo — o que subiu, o que passou da meta — sem identificador de
inscrição, sem sequência e sem estado no servidor.

## D-004: A restrição é do proxy

Como `/diagnostico`. Um login de gestor aberto num corredor daria a gestão inteira a quem passasse. O que sai é agregado; se a restrição vazar, o que se lê
é um total.

## D-005: Enviadas menos canceladas, por hora

As enviadas incluem as canceladas depois, e o ato de cancelamento diz quando. O saldo por hora sai das duas, e dele saem o total, o de hoje e a
curva, que assim nunca discordam.
