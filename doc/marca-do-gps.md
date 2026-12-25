# A marca do GPS

*Aprovada pelo usuário em 24/12/2026: versão B, revisão 02, do estudo "Identidade visual do GPS".* É a
marca do sistema, e não a do Ifes, que continua escrita por extenso ao lado dela.

## Os arquivos

Em [`backend/processo_seletivo/shared/static/shared/marca/`](../backend/processo_seletivo/shared/static/shared/marca/):

| Arquivo | Para quê | De onde veio |
|---|---|---|
| `gps.svg` | a logo em fundo claro | o `GPS-B-v2.svg` aprovado, byte a byte |
| `gps-escuro.svg` | a logo em fundo escuro | o mesmo desenho, com as cores da p. 4 do estudo |
| `gps-simbolo.svg` | só o símbolo: barra recolhida, cartão de acesso, ícone da aba | o mesmo traço, com a haste inteira até 100 (p. 2) |
| `favicon.ico`, `apple-touch-icon.png` | os ícones para quem não lê SVG | rasterizados do `gps-simbolo.svg` |

O manual do sistema (`docs/visao-sistema/assets/`) leva cópias de três deles, porque abre sozinho, fora
do servidor. `tests/interface/test_marca_do_gps.py` cobra que continuem iguais.

## As regras

- **Cores.** Em fundo claro, caminho `#2F9E41`, ponto `#CD191E` e letras `#14241F`; em fundo escuro,
  `#57CA73`, `#FF373E` e branco. A versão clara não vai sobre verde: o ponto vermelho some.
- **A proporção é a do arquivo.** A folha fixa a altura, e a largura acompanha.
- **Ao lado da logo, de quem é.** Depois de um filete, a unidade (`109`). Na barra lateral o nome do
  produto não cabe, e fica para quem ouve a tela (`FR-1700` da `075`).

## Onde a marca não entra

- **Os atos oficiais em PDF/A.** Incluí-la exigiria decisão institucional, especificação e validação de
  cada tipo (p. 5 do estudo).
- **Os e-mails.** A moldura das mensagens não usa imagem, por decisão: a identificação em texto
  sobrevive ao bloqueio de imagens.
- **O kit de divulgação.** As peças são do Ifes e levam a assinatura institucional.

## O que o estudo deixou em aberto

A p. 8 lista o teste de leitura com cinco pessoas e, com a Comunicação do Ifes, o enquadramento do GPS na
Portaria nº 1.818/2012 e a assinatura institucional das peças. Nada disso foi decidido aqui.
