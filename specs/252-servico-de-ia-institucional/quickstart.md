# Roteiro: conectar o GPS ao LiteLLM do Ifes, em homologação

Do usuário, pela interface. É a prova do SC-8606.

## Antes

| Precisa | Quem | Como saber |
|---|---|---|
| A versão com a `252` no ar | quem atualiza a homologação | a página "Assistente do Edital" abre com "Falta conectar o GPS ao serviço de IA" |
| Entrar como Administrador institucional, pela entrada institucional | você | a barra mostra "Assistente do Edital"; a sessão de demonstração não a alcança |
| O endereço, em `https` e terminado em `ifes.edu.br` | equipe do LiteLLM | se for outro domínio, a implantação o autoriza uma vez em `IA_DESTINOS_AUTORIZADOS` |
| A rede liberada do servidor do GPS até ele | infraestrutura | sem isso, o primeiro passo diz que o serviço não respondeu |
| A chave | equipe do LiteLLM | vai do cofre deles direto para a tela; não por mensagem |

A chave de cifra nasce sozinha na subida. Nada mais se configura no servidor.

## Conectar

1. **Assistente do Edital → Configurar o serviço.** Informe o endereço e a chave, e **Testar e continuar**.
2. **Escolha o modelo.** Prefira o de maior contexto: um Edital grande já ocupou 80 mil tokens.
3. **Aguarde a conferência**, de um a três minutos. Se reprovar, copie o recado e mande à equipe do LiteLLM.
4. **Usar este modelo**, com o motivo.

## Conversar

5. Em **Editais com página pública**, habilite um Edital.
6. Abra a página pública dele em outra janela, **Dúvidas sobre este Edital**, e pergunte. Não use dado pessoal.
7. Ao terminar, desabilite o Edital: em homologação, qualquer pessoa com o endereço conversa.

## O que pedir à equipe do LiteLLM, e quando

**Agora, para conectar:**

1. o endereço em `https` e a liberação de rede a partir do servidor de homologação do GPS;
2. uma chave só para a homologação do GPS, restrita aos modelos de conversa que rodam no Ifes, sem substituto (`metadata.disable_fallbacks: true`);
3. o nome de cada modelo, o original com a revisão, e o contexto efetivo;
4. a versão do LiteLLM: os avisos de segurança de dezembro de 2026 foram corrigidos até a 1.108.33.

**Antes de avaliar as respostas:** como avisam quando um modelo muda; se as perguntas são registradas, onde e por quanto tempo; quantas perguntas de 20 mil tokens atendem juntas; o horário do teste de carga.

**Antes de produção:** a declaração escrita de que os modelos da chave só rodam no Ifes; a chave de produção, com limites e validade; o contato em caso de parada.
