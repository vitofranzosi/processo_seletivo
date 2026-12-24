# Quickstart: A planilha de matrícula só com quem foi aceito (219)

Banco próprio, nunca o de desenvolvimento.

```bash
cd backend && make test-pg DB_NAME=ps_219 PYTEST_ADDOPTS="tests/integration/matriculas tests/interface/test_exportacao_de_matriculas.py"
```

## O cenário

Um Edital que pede o Requerimento de Matrícula na convocação, com três convocados do mesmo marco, os três com Requerimento
enviado:

- **Alice**, aceita;
- **Cecília**, com um documento pendente;
- **Davi**, sem decisão.

## O percurso, com o papel *Exportador de matrículas*

1. Página do Edital → **Exportar para matrícula**. A tela diz que os documentos saem por *Documentos para formalização*.
2. Escolher os convocados do marco. A prévia diz 1 linha, *2 convocações ainda sem decisão não vão neste arquivo* e os dois
   protocolos. Não há marca a confirmar.
3. Baixar e **abrir** o arquivo: uma linha de dados, com o protocolo da Alice. O nome traz a hora do relógio da parede.
4. Registrar o aceite do Davi na convocação e repetir: duas linhas, Alice inclusive, e um protocolo de fora.
5. Num marco sem nenhum aceite: a recusa diz que ninguém pode ir no arquivo agora e quem está sem decisão.
