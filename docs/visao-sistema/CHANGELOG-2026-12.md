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
