# Verificação da Entrega A

*23/12/2026. Navegador de verdade, contra PostgreSQL, com dados fictícios. O curso aparece como "Perfil" porque é o nome do
cenário de teste.*

| Situação | 1280 px | 375 px |
|---|---|---|
| Fora do GPS, aberta | [ver](capturas/externo-1280.jpg) | [ver](capturas/externo-375.jpg) |
| Fora do GPS, prazo vencido | [ver](capturas/externo-vencido-1280.jpg) | [ver](capturas/externo-vencido-375.jpg) |
| Fora do GPS, Processo encerrado | [ver](capturas/externo-encerrado-1280.jpg) | [ver](capturas/externo-encerrado-375.jpg) |
| Fora do GPS, vaga aceita | [ver](capturas/externo-aceito-1280.jpg) | [ver](capturas/externo-aceito-375.jpg) |
| Só o Requerimento, a enviar | [ver](capturas/B-1280.jpg) | [ver](capturas/B-375.jpg) |
| Só o Requerimento, enviado | [ver](capturas/B2-1280.jpg) | [ver](capturas/B2-375.jpg) |
| Documentos, um a corrigir | [ver](capturas/F-1280.jpg) | [ver](capturas/F-375.jpg) |
| Documentos, todos conferidos | [ver](capturas/H-1280.jpg) | [ver](capturas/H-375.jpg) |
| Documentos, prazo vencido | [ver](capturas/G-1280.jpg) | [ver](capturas/G-375.jpg) |
| Documentos, vaga aceita | [ver](capturas/I1-1280.jpg) | [ver](capturas/I1-375.jpg) |

O acompanhamento do primeiro caso: [ver](capturas/externo-acompanhamento.jpg).

## O que se conferiu

- Sem rolagem horizontal a 320, 375, 768 e 1280 px, e nenhuma violação da política de conteúdo.
- A 375 × 812, a ação principal está na primeira tela.
- Uma ação principal onde há o que fazer; nas demais, um link.
- O trecho do Edital abre e fecha pelo teclado.

## O que mudou em relação ao desenho

- **Processo encerrado:** nenhum passo é *agora*. O desenho dizia que estava com a comissão, e ali ninguém mais registra.
- **Resultado desfavorável:** o bloco é neutro, e não verde.
- **Conferência terminada:** a frase que a `154` pedia e que não existia no código entrou.
- **"Minhas inscrições":** com o Processo encerrado, o cartão deixa de mostrar prazo.
- **Sem canal de atendimento cadastrado:** a página não diz *"o atendimento institucional"* (`156`).

## O que não se conferiu

- **A desistência recolhida**: nas capturas ela ainda é a de antes. A nova está na sessão do refinamento da `208`.
- **Zoom de 200%** e leitor de tela.
- **O percurso inteiro do e-mail ao envio do Requerimento num teste só** (E2E-3).
- **A leitura comum com a gestão** (FR-11807), que espera a `211`.
