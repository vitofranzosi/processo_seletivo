# Revisão de 02/12/2026 da Visão do Sistema

Esta revisão incorpora à documentação a feature 182, de tratamento institucional das coincidências de CPF, na branch `feat/182-cpf-coincidente-comissao`, em `cb91357c`.

## O que mudou

- A Visão do Sistema ganhou a seção **Coincidências de CPF**, com:
  - a finalidade do tratamento;
  - a abertura automática do caso após o segundo envio;
  - os caminhos de acesso da presidência e do gestor;
  - o reaproveitamento e a complementação de documentos;
  - a consulta cadastral manual;
  - as manifestações, a decisão e a revisão append-only;
  - a explicação de grupo de pessoa;
  - os efeitos sobre inscrições no mesmo Perfil e em Perfis diferentes;
  - a incompatibilidade de identificação, o CPF informado incorretamente e a suspeita de uso indevido;
  - os gates de avaliação, sorteio, classificação, resultado e convocação;
  - a visão individual do candidato e os avisos por e-mail;
  - os cuidados de privacidade, auditoria e retenção.
- O catálogo de mensagens por e-mail passou a citar os avisos de acompanhamento, decisão e revisão relacionados à coincidência de CPF.
- O glossário ganhou os termos **Coincidência de CPF**, **Grupo de pessoa** e **Inscrição efetiva**.
- Foi criado o guia operacional para usuários em `doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md`.

## Como foi conferido

Os cenários S1 a S6 do roteiro da feature e os gates dos fluxos que usam inscrições foram percorridos no ambiente local até 02/12/2026. Foram conferidos:

- mesma pessoa no mesmo Perfil;
- pessoas distintas com o mesmo CPF;
- CPF informado incorretamente;
- possível uso indevido;
- a regra entre Perfis e o teto do Edital;
- decisão sem documento ou manifestação;
- revisão sucessora e preservação da trilha;
- visão individual do candidato;
- avisos por e-mail;
- bloqueios antes de avaliação, sorteio, classificação e publicações dependentes da efetividade.

Nenhuma publicação em produção foi feita.

## Limites registrados

- A consulta cadastral permanece manual; não há integração automática com a Receita Federal.
- O aceite do servidor de correio não comprova leitura; a Área do Candidato é a fonte da ação.
- A política definitiva de retenção dos arquivos, inclusive backups e cópias externas, ainda depende de decisão institucional antes de produção.
- A documentação descreve o funcionamento validado na branch da feature e não anuncia disponibilidade em produção.

# Atualização de 10/12/2026 da Visão do Sistema: a importação da configuração por arquivo (183)

A `main` recebeu o #593 (merge `01abac3c`), que implementou a spec 183: o Edital em elaboração pode partir de um arquivo de configuração no formato `gps.edital.configuracao/1`. A Visão não a descrevia. Esta atualização a descreve contra a `main` em `01abac3c`. A 183 não tem migration e não acrescenta componente de IA ao GPS.

## O que mudou na documentação

- **Seção nova, *Partir de um arquivo de configuração*** (`#importar-configuracao`), na página *Processo, Edital e publicação*, logo depois do reaproveitamento, com sete subseções:
  - os **três pontos de partida** do cartão *Como começar este Edital*, na Identificação com o rascunho vazio (`#importar-pontos-de-partida`);
  - a **conferência que não grava nada**, com a situação em texto e os grupos da tela (`#importar-conferencia`);
  - as **decisões humanas** para o que o edital não diz: hora de Evento, cadastro de reserva, caráter e forma da Etapa, data do fundamento (`#importar-decisoes`);
  - a **confirmação vinculada** ao que foi conferido, válida por duas horas e revalidada por inteiro, com as três saídas — expirou, revisão mudou, rascunho deixou de estar vazio (`#importar-confirmacao`);
  - o **painel *Da importação*** em toda etapa da composição, com a marca *“✓ conferido por”* (`#painel-da-importacao`);
  - a página ***Arquivo de configuração do Edital***, com a *skill* oficial, o esquema e o exemplo para baixar (`#arquivo-de-configuracao`);
  - **o que fica de fora e o que não foi validado** (`#importar-fora`).
- **Frases que ficaram falsas, corrigidas:** o tutorial (passo 2) citava o cartão *Este Edital está vazio* com um só ponto de partida; o aviso *A primeira oferta de cada família é composta do zero* passou a dizer que ela pode partir de um arquivo.
- **Tabelas:** a da Identificação, a do *O que eu consigo configurar?*, a de rotas da gestão e o catálogo de capacidades ganharam a importação; o glossário ganhou *Arquivo de configuração*.
- **Divergências, já corrigidas pelo #595:** esta revisão achou três pontos em que o código fazia menos do que a spec — a página de orientação fora da barra (FR-8555), a identificação que não comparava o título (FR-8525) e a marca única por item, que não deixava outra pessoa registrar a própria conferência (FR-8550). O #595 os corrigiu, e a Visão os descreve já corrigidos: o item *Arquivo de configuração* no grupo Ajuda da barra, antes das Novidades, também na tabela da barra; o aviso do título; e *Marcar que também conferi*. **Este PR deve entrar depois do #595**, para não descrever na `main` o que ela ainda não tem.
- **Revisões, a nota de alcance, a linha do topo e o rodapé** citam esta atualização.

## Como foi conferido

- Leitura direta da `spec.md`, do `ui.md` e do `evidencias.md` da 183 e do código da `main` em `01abac3c`, sem leituras paralelas. Os rótulos vêm dos *templates* (`compor_identificacao.html`, `importar.html`, `importar_conferencia.html`, `importar_conflito.html`, `_painel_da_importacao.html`, `_marca_da_importacao.html`, `arquivo_de_configuracao.html`); as mensagens, de `interface/importacao.py` e `editais/importacao/traducao.py`; os limites, de `config/settings/base.py`; a marca, de `marcar_conferido` em `editais/application/importacao.py`.
- Onde a spec e o código divergiram, valeu o código; as três divergências foram corrigidas no #595, e o texto delas foi conferido contra a branch `fix/183-divergencias` em `72d73e4f`.
- Verificações estruturais da página: nenhum `id` repetido, toda âncora interna com destino, tags fechadas.
- `tests/interface/test_documentacao_do_sistema.py`, `tests/test_vocabulario_dos_documentos_da_convocacao.py` e `tests/novidades/test_catalogo.py` rodaram contra PostgreSQL.

## Limites registrados

- **Não descrito como funcionalidade:** os achados A-1 a A-6 (`doc/achados-importacao-estruturada-2026-12-10.md`) aparecem só como registro, à espera de decisão do usuário.
- **Não validado pela 183:** a sessão cronometrada com a equipe (SC-2968) e a pessoa não técnica que segue a orientação (SC-2967); a *skill* final contra um modelo de linguagem real.
- **Não feito nesta atualização:** nenhuma tela foi percorrida — o percurso no navegador é o das capturas da spec —, a suíte inteira não rodou, os números de *Maturidade* não foram recontados e as Novidades do GPS não ganharam nota.
