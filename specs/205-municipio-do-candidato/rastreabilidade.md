# Rastreabilidade: Município do candidato

Requisito → onde está → onde se prova. Implementada em 22/12/2026. `ps/` é `backend/processo_seletivo/`; `t/` é
`backend/tests/`. Os testes:

- `EDI` = `t/integration/editais/test_solicitar_municipio.py`; `COM` = `t/interface/test_compor_municipio.py`
- `DOC` = `t/unit/publicacoes/test_municipio_no_documento.py`; `DEG` = `t/contract/test_elevacao_degrau_30.py`
- `LIS` = `t/unit/shared/test_municipios.py`; `DOM` = `t/unit/inscricoes/test_residencia.py`; `REG` = `t/unit/editais/test_residencia.py`
- `INS` = `t/integration/inscricoes/test_residencia_na_inscricao.py`; `VAZ` = `t/integration/inscricoes/test_residencia_nao_vaza.py`
- `POR` = `t/integration/portal/test_residencia_no_portal.py`; `JS` = `t/javascript/municipio.test.js`; `NAV` = `t/navegador/test_jornada_do_municipio.py`
- `DEC` = `t/integration/requerimentos/test_declaracao_mais_recente.py`; `REQ` = `t/integration/requerimentos/test_municipio_no_requerimento.py`
- `LEI` = `t/integration/interface/test_distribuicao_geografica.py`; `REL` = `t/interface/test_relatorio_distribuicao.py`
- `REA` = `t/integration/editais/test_municipio_no_reaproveitamento.py`

| Requisito | Onde | Prova |
|---|---|---|
| FR-10900 | `ps/processos/models.py` (`solicita_municipio`), migration `0007` | EDI, COM |
| FR-10901 | `compor_inscricao.html`, antes do Requerimento | COM |
| FR-10902 | a tela tem só "Sim" e "Não" | COM |
| FR-10903 | `ps/editais/application/residencia.py` | EDI |
| FR-10904 | campo de raiz, fora de `replace_draft` | EDI |
| FR-10905 | `ps/publicacoes/domain/elevacao.py` (degrau 30), `publish_edital.py` | DEG, EDI |
| FR-10906 | `ps/editais/domain/residencia.py::frase_publicada`, `pdf.py` | DOC, REG |
| FR-10907 | `ps/editais/domain/mutabilidade.py` | EDI |
| FR-10908 | `ps/interface/revisao.py` | COM |
| FR-10909 | `ps/editais/domain/reaproveitamento.py::configuracao_da_inscricao`; as três telas da cópia | REA |
| FR-10910 | nenhuma mudança nos modelos lançados nem no contrato da importação | REA; `t/importacao/test_exemplos.py` |
| FR-10911 | `ps/editais/domain/residencia.py::onde_se_pergunta`; `portal/_onde_mora.html` | POR, REG |
| FR-10912 | `ps/inscricoes/domain/residencia.py`; `ck_inscricao_residencia` | DOM, INS |
| FR-10913 | `ps/shared/municipios.py::encontrar` | LIS, DOM |
| FR-10914 | `ps/portal/views.py` (a recusa devolve o digitado) | DOM, POR, NAV |
| FR-10915 | `portal/municipio.js` como melhoria sobre o campo de texto; a lista é arquivo estático | POR (sem script), JS, NAV (lista fora do ar) |
| FR-10916 | `ps/inscricoes/application/submissao.py` (`residence_required`) | INS, POR |
| FR-10917 | colunas da `Inscricao`, sob o gatilho da enviada | INS |
| FR-10918 | `ps/inscricoes/application/rascunho.py::_residencia_informada` | INS, POR |
| FR-10919 | `onde_se_pergunta` devolve o Requerimento | POR |
| FR-10920 | `ps/portal/requerimento.py::FINALIDADE_DO_MUNICIPIO` | POR |
| FR-10921 | `ps/requerimentos/application/residencia.py::declaracao_mais_recente` | DEC, POR, REQ |
| FR-10922 a FR-10924 | `ps/requerimentos/application/preencher.py::_endereco_pela_inscricao` | REQ |
| FR-10925 | a cópia só roda na criação do rascunho | REQ |
| FR-10926, FR-10927 | `ps/interface/distribuicao_geografica.py` | LEI, REL |
| FR-10928 | `ps/interface/relatorio.py` (`?oferta=`) | REL |
| FR-10929 | `ps/interface/relatorio_pdf.py` (`_distribuicao`, `_distribuicao_por_oferta`) | REL |
| FR-10930 | `distribuicao_geografica._do_requerimento` | LEI; REQ (o sucessor não muda a origem) |
| FR-10931 | `distribuicao_geografica._agrupar` e a omissão do relatório | LEI, REL |
| FR-10932 | `relatorio_pdf.nota_da_distribuicao` | REL |
| FR-10933 | a porta do relatório, sem outra | REL |
| FR-10934, FR-10935 | a lista de quem lê a resposta | VAZ |
| FR-10936 | `portal/_onde_mora.html` (a finalidade antes dos campos); nenhuma saída nominal | POR, VAZ |
| UX-2600 | dois campos, na mesma página | POR, NAV |
| UX-2601 | os textos do contrato | POR |
| UX-2602 | `aria-describedby`, `aria-invalid`, foco na recusa | POR, NAV |
| UX-2603 | `compor_inscricao.html` | COM |
| UX-2604 | a tabela em texto, sem gráfico | REL |
| SC-4700 | — | NAV |
| SC-4701 | — | DEC, POR, REQ |
| SC-4702 | — | POR, REL, DOC |
| SC-4703 | — | LEI, REL |
| SC-4704 | — | LEI, REL |
| SC-4705 | — | DEG |
| SC-4706 | — | NAV (a altura com e sem a pergunta) |
| SC-4707 | — | **Pendente**: teste com ao menos 5 pessoas do público (T052) |
