# Skill do GPS — arquivo de configuração do Edital

Versão 1.0.0 · formato `gps.edital.configuracao/1`

Este pacote ajuda uma ferramenta de inteligência artificial **escolhida por você** a ler o edital em
PDF e escrever o arquivo de configuração que o GPS importa. O GPS não usa IA: ele só lê o arquivo,
confere e pede a você o que o edital não decide. Você continua responsável por conferir tudo antes
de submeter o Edital.

## O que tem aqui

| Arquivo | Para quê |
|---|---|
| `NUCLEO.md` | As instruções. É o que a ferramenta precisa ler |
| `esquema.json` | O formato exato do arquivo (JSON Schema). O mesmo que o GPS usa para validar |
| `ambiguidades.md` | Os casos difíceis, com o jeito certo de escrevê-los |
| `exemplos/validos/` | Arquivos completos, fictícios |
| `exemplos/invalidos/` | Arquivos que o GPS recusa, e por quê |
| `embalagens/skill/SKILL.md` | O mesmo núcleo, no formato de *skill* de plataformas que aceitam skills |

## Como usar

**Em ferramentas que aceitam skills:** instale a pasta `embalagens/skill/`, mais os arquivos desta
pasta, como uma skill, e peça: "Gere o arquivo de configuração do GPS para este edital", anexando o
PDF.

**Em qualquer outra ferramenta** (chat com anexos):

1. Anexe o PDF do edital, o `NUCLEO.md`, o `esquema.json` e o `ambiguidades.md`.
2. Peça: "Siga o NUCLEO.md e produza o arquivo de configuração do GPS para este edital. Entregue só
   o JSON, validado contra o esquema."
3. Salve a resposta como `edital.json`. Se a ferramenta puder executar código, peça que valide o
   arquivo contra o esquema antes de entregar.

**Sem IA:** o arquivo pode ser escrito à mão ou por outro sistema. O esquema e os exemplos dizem
tudo o que ele precisa ter.

## No GPS

Na composição do Edital, etapa Identificação, com o Edital ainda vazio: **Partir de um arquivo de
configuração**. O GPS confere o arquivo sem gravar nada, mostra o que vai entrar e o que não vai,
pede as decisões que faltam (horas que o edital não diz, cadastro de reserva não declarado…) e só
grava quando você confirma.

## Limites

- **A ferramenta pode errar.** Confira com o PDF ao lado, sobretudo vagas, percentuais, datas,
  pontuações e quem precisa enviar cada documento.
- **PDF digitalizado.** Lido como imagem, um dígito pode sair trocado.
- **Fora do escopo.** O GPS não importa Classificação, sorteio, desempate, convocação nem anexos;
  eles vão como pendências, para você configurar nas etapas.
- **Compatibilidade.** O pacote foi escrito para qualquer assistente que leia PDF e escreva JSON,
  mas não há garantia para cada ferramenta.
