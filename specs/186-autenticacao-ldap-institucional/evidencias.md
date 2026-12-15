# Evidências da implementação — demanda 186

Este arquivo registra provas sintéticas e o resultado mascarado da validação guiada autorizada.
Credencial, senha, endpoint, DN e resposta do diretório não integram o repositório nem estas
evidências.

## Resultado automatizado

| Data | Prova | Resultado |
|---|---|---|
| 09/12/2026 | `ruff check`, `ruff format --check`, `manage.py check` e migration seca | aprovado |
| 09/12/2026 | matriz isolada de configuração e produção | 93 aprovados |
| 09/12/2026 | recorte PostgreSQL da feature: entrada, identidade, comandos, autorização, concorrência, privilégio e throttle | 857 aprovados |
| 09/12/2026 | cliente LDAP falso, inclusive deadline global compartilhado entre quatro endpoints | 9 aprovados |
| 10/12/2026 | `slapd` descartável: LDAPS, StartTLS, CA/hostname, bind, escape, ambiguidade, ACL, renome e encerramento | 7 aprovados |
| 10/12/2026 | jornada Playwright LDAP: sem acesso, concessão, operação, revogação, suspensão, reativação, nova entrada, saída, seletor isolado, CSP e 375 px | 8 aprovados |
| 10/12/2026 | suíte canônica PostgreSQL, quatro workers, sem outra suíte concorrente | **22.225 aprovados, 44 pulados, zero falhas**, em 33 min 38 s |
| 10/12/2026 | build da imagem do zero, sem cache | aprovado; imagem `sha256:9750bc8c6b4770705c5b70f88ea51aa9200e9a24e2c20aede9d350f179365090` |
| 10/12/2026 | imagem final: import de `python-ldap`, ausência de headers/compiladores | versão 3.4.8; toolchain ausente |
| 10/12/2026 | `manage.py check --deploy --settings=config.settings.production` com valores e arquivos somente leitura sintéticos | zero avisos |
| 14/12/2026 | contrato focal do diagnóstico por etapa/categoria e lint/formato dos três arquivos envolvidos | 2 aprovados; lint e formato aprovados |
| 14/12/2026 | diagnóstico não intrusivo autorizado contra o LDAP institucional | CA inicialmente recusada; raiz vigente da loja institucional validada e montada; TLS/hostname aprovados; interrompido em `bind_tecnico/configuracao_recusada`, sem busca na base ou entrada de pessoa |
| 14/12/2026 | repetição autorizada do diagnóstico após ajuste informado no `.env` | mesma recusa no bind técnico; metadados confirmaram que o arquivo de segredo montado não havia sido alterado; nenhum valor foi lido ou registrado |
| 14/12/2026 | diagnóstico oficial pelo Compose após atualização local do arquivo de segredo | `TLS válido; bind técnico válido; base acessível`; nenhuma credencial de pessoa utilizada |
| 14/12/2026 | declarações institucionais prévias à primeira entrada | usuário confirmou estabilidade/não reutilização do `objectGUID`, leitura mínima da conta técnica, limites abaixo do lockout e duas contas designadas; nenhum identificador ou segredo registrado |
| 14/12/2026 | primeira entrada com conta LDAP válida, evidência visual fornecida pelo usuário | autenticação concluída, atributos mínimos apresentados e “Sem acesso vigente”; uma identidade LDAP criada, nenhum papel ou unidade concedido; PII não transcrita |
| 14/12/2026 | tentativa inicial de isolar o seletor de demonstração | inconclusiva porque a conta institucional foi usada antes do seletor; novo baseline agregado fixado em uma identidade para repetição isolada |
| 14/12/2026 | repetição isolada da entrada pelo seletor de demonstração | contagem agregada de identidades LDAP permaneceu em uma; seletor não criou identidade institucional |
| 14/12/2026 | autorização do bootstrap guiado em homologação | banco sem vínculos administrativos vigentes; usuário autorizou o comando oficial e confirmou três contas válidas; produção permaneceu fora do escopo |
| 14/12/2026 | bootstrap oficial da Administração institucional para a segunda conta válida | exatamente uma identidade nova e recente; comando oficial executado com motivo auditável e saída sanitizada; um vínculo institucional vigente |
| 14/12/2026 | entrada LDAP da terceira conta válida e verificação da segunda conta | três identidades LDAP agregadas; Administração de acessos visível para a segunda conta; terceira sem vínculo automático; zero Administradores de acessos antes da concessão |
| 14/12/2026 | concessão do Administrador de acessos à terceira conta pela interface | um vínculo institucional e um vínculo de unidade vigentes; escopo de unidade e motivo presentes; nenhum identificador registrado |
| 14/12/2026 | terceira conta confirmou “Acessos da unidade” e concedeu Elaborador à primeira conta | exatamente um Elaborador vigente no Cefor, associado à primeira identidade LDAP e com motivo presente |
| 14/12/2026 | primeira conta entrou novamente pelo LDAP após a concessão local | papel Elaborador visível e Processos Seletivos acessível; nenhuma alteração de domínio realizada |
| 14/12/2026 | terceira conta revogou Elaborador da primeira conta pela interface | zero vínculos Elaborador vigentes para a primeira identidade; uma revogação com motivo; histórico preservado |
| 14/12/2026 | primeira conta entrou novamente pelo LDAP após a revogação | “Sem acesso vigente” na entrada seguinte, sem nova tentativa; contagem agregada: três identidades LDAP, um Administrador institucional, um Administrador de acessos, zero Elaboradores vigentes, uma revogação |
| 14/12/2026 | segunda conta (Administração institucional) suspendeu a terceira pela interface | uma suspensão aberta, com motivo; o vínculo de Administrador de acessos da suspensa permanece sem revogação (parado, não revogado); zero reativações |
| 14/12/2026 | uma tentativa de entrada LDAP da terceira conta suspensa | recusa “acesso suspenso” com orientação de reativação, sem sessão aberta; identidades LDAP permaneceram em três, suspensão aberta mantida |
| 14/12/2026 | segunda conta reativou a terceira pela interface | zero suspensões abertas; uma reativação com motivo; vínculo de Administrador de acessos de volta, e a revogação anterior (Elaborador da primeira) preservada |
| 14/12/2026 | nova entrada LDAP da terceira conta reativada e saída | “Acessos da unidade” visível de novo; após “Sair”, o acesso direto à gestão levou à página de entrada; caso 8 aprovado |
| 14/12/2026 | uma tentativa com senha incorreta (primeira conta) e uma com a conta impedida designada | mesma mensagem neutra (“Não foi possível entrar com os dados informados.”) e mesmo HTTP 422 nas duas; identidades LDAP mantidas em três; reservas do limitador de 13 para 15, com dois logins distintos; zero ocorrências de “senha”/“password” no log da aplicação; caso 6 aprovado |
| 14/12/2026 | conferência agregada de origem dos vínculos (caso 5) | três vínculos de pessoas LDAP, todos concedidos depois da associação da identidade, com autor e motivo locais; cada conta entrou primeiro em “Sem acesso vigente”; nenhum papel ou unidade veio do diretório; caso 5 aprovado |
| 14/12/2026 | conferência agregada do identificador estável (caso 7, presença) | identificador presente nas três identidades, único, opaco (22 caracteres, sem forma de e-mail, login ou DN); renome/movimento em janela coordenada permanece pendente |
| 14/12/2026 | caso 9: endpoint da homologação trocado por endereço não roteável (RFC 5737) por arquivo Compose temporário fora do repositório, sem tocar o diretório nem o `.env` | sessão aberta antes da troca continuou servindo “Acessos da unidade” (HTTP 200 depois da recriação do contêiner); três entradas recusadas com HTTP 503 e “A autenticação institucional está temporariamente indisponível”, em 5 a 6 s cronometrados pelo usuário, sem oferecer o seletor; duas reenviadas com estado já consumido receberam a recusa de estado (403); nenhuma identidade nova, zero ocorrências de senha no log; configuração original restaurada e diagnóstico oficial aprovado (`TLS válido; bind técnico válido; base acessível`); caso 9 aprovado, com o achado A-186-01 |
| 14/12/2026 | caso 10: tentativas seguidas com um mesmo login até o limite por login (5 em 15 min) | cinco recusas neutras (HTTP 422, categoria `recusada`) e a sexta recusada pelo limitador antes do diretório (HTTP 429, categoria `limite`, “Há tentativas demais agora”, espera de cerca de 882 s); reservas de 22 para 27, sem reserva nem chamada LDAP na sexta; nenhuma identidade nova; zero ocorrências de senha no log; caso 10 aprovado |
| 14/12/2026 | correção do achado A-186-01 (queda de rede classificada como confiança recusada) | 8 casos novos de regressão no cliente LDAP falso, 4 dos quais falham com o comportamento anterior; recorte do cliente, comandos, contrato do provedor e higiene da entrada: 23 aprovados; lint e formato aprovados; python-ldap real contra endereço não roteável: diagnóstico `tls/indisponivel` |
| 14/12/2026 | correções da revisão de código do PR #601 (nove achados) | recorte da 186, identidade, homologação e produção contra PostgreSQL: 573 aprovados, 7 pulados (`slapd`) e uma falha na asserção do próprio teste novo da rotação (a pessoa sem vínculo vai a "Sem acesso"), corrigida; depois 142 aprovados no reteste dos arquivos tocados; regressão da sessão em rotação falha com o comportamento anterior; python-ldap real contra servidores locais descartáveis: StartTLS mudo `tls/indisponivel` em 3 s (antes não voltava), LDAPS com CA ou hostname recusados `tls/confianca_recusada`, porta fechada `tls/indisponivel`; lint e formato aprovados |
| 14/12/2026 | página de entrada da gestão em homologação, captura do usuário | “Entrar com a conta institucional” e “Acessar ambiente de demonstração” como métodos distintos; pré-condição atendida |
| 14/12/2026 | renumeração de `184` para `186` (número e faixas colidiam com a vaga acrescida e com a `183`); migrations aplicadas ao banco da homologação local e diagnóstico real repetido | `make preparar`: 83 de 83 tabelas append-only travadas e nenhuma migration pendente; diagnóstico aprovado em todas as posições; recorte de segurança, configuração de produção, origem e interface: 6.672 aprovados, 1 pulado e 2 falhas, uma da própria nota da renumeração (corrigida; 6 aprovados no reteste das citações) e uma de links do manual para arquivos não montados no contêiner (`AGENTS.md`, `.specify/`), limitação do ambiente; lint e formato aprovados |
| 15/12/2026 | correção do achado A-186-03 (aviso de demonstração na sessão LDAP), relatado na homologação | 3 testes novos na entrada LDAP, 2 dos quais falham sem a correção; segurança, lista e higiene contra PostgreSQL: 255 aprovados; lint e formato aprovados |

Os 44 pulos da suíte canônica são declarações deliberadas dos próprios testes para dependências ou
ensaios opcionais/externos: grupo de navegador, `slapd`, assistente/tokenizer, fotografias e bancos
do piloto, lote PDF/A, fonte real da Caixa e combinações de vocabulário não presentes em uma tela.
Os dois grupos que provam diretamente a 186 e ficaram fora dessa imagem canônica — navegador e
`slapd` — têm resultados verdes separados na tabela acima.

## Segurança e rastreabilidade

- A revisão de implementação automatizada em `seguranca.md` não encontrou P0 ou P1 de código. Os
  bloqueios operacionais da CA e do bind técnico foram resolvidos e o diagnóstico oficial foi
  aprovado. A raiz veio da loja `Root` institucional, nunca de confiança automática no certificado
  apresentado pelo servidor. Os quatro P2 e dois P3 permanecem como riscos/gates institucionais
  explícitos, não como pressupostos aceitos.
- A análise entre spec, plano e tarefas cobriu 47 requisitos mensuráveis com tarefas associadas e
  não encontrou violação constitucional.
- A configuração local fornecida pelo usuário está somente em arquivos ignorados. O arquivo de
  senha foi preenchido localmente pelo usuário sem compartilhar o valor.
- A produção continua bloqueada: não houve implantação nem tráfego de produção. As conexões ao
  LDAP institucional foram os diagnósticos técnicos autorizados e, em 14/12/2026, as entradas de
  pessoa da validação guiada em homologação, com as contas designadas e no máximo uma tentativa por
  caso, salvo o caso 10, que usou o limite aprovado abaixo do lockout.

## Gate humano e técnico

T061 foi atendida pela autorização explícita de 14/12/2026. T062 foi executada no mesmo dia, e T063
registrou o **aceite** em `validacao-guiada.md`: casos 1 a 6 e 8 a 10 aprovados, caso 7 aprovado
quanto à presença do identificador, com o renome/movimento real como pendência registrada, e o
achado A-186-01 corrigido. Implantação e liberação de tráfego exigem autorização e plano
posteriores.

