# Research: Central de captação (232)

## D-001: App própria, `captacao`, e de ponta

A página é da gestão, mas não tem a moldura dela: é desenhada para televisão, e não pratica ato. Segue `diagnostico` e `integracao_ifes_ads`: lê as outras apps e nenhuma a importa.
Das telas da gestão ela só reusa duas regras do relatório, a leitura num instante só e a omissão complementar, para que haja uma regra e não duas.

## D-002: Consulta periódica, e não conexão aberta

O manual prevê 5 workers síncronos. Uma conexão aberta por televisão ocuparia um deles o tempo todo. A consulta a cada 10 segundos custa
milissegundos.

## D-003: A tela compara leituras, e o servidor não manda acontecimentos

O protótipo previa uma fila de eventos. Comparar a leitura nova com a anterior diz o mesmo — o que subiu, o que passou da meta — sem identificador de
inscrição, sem sequência e sem estado no servidor.

## D-004: A pessoa entra pela gestão, e a televisão por uma chave

**Revê a primeira decisão, que deixava a restrição só com o proxy.** Bastaria esquecer um bloco do nginx para a página ficar aberta à internet, e quem
trabalha fora da rede não a veria.

- **Pessoa**: o login, os prazos de sessão, a unidade ativa e a recusa são os da gestão. Por isso o endereço mora em `/gestao/`.
- **Televisão**: não usa o login de ninguém, porque uma sessão aberta num corredor daria a gestão a quem passasse. A chave vira um cookie assinado, só desta
  página, e some do endereço. O cookie guarda o resumo da chave: trocá-la o invalida.
- ~~**Uma chave só, em arquivo**, como o segredo da `210`. Uma por televisão pediria tabela e tela, e só compensa com muitas.~~ **Revisto pela `234` no mesmo dia**: o custo
  estava em outro lugar. Cada televisão dependia de alguém no servidor, e retirar uma derrubava todas.

## D-005: Enviadas menos canceladas, por hora

As enviadas incluem as canceladas depois, e o ato de cancelamento diz quando. O saldo por hora sai das duas, e dele saem o total, o de hoje e a
curva, que assim nunca discordam.
