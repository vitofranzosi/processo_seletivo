# Quickstart: o pacote por dentro

1. Com um Edital de dois Perfis, aptos nos dois, documentos definidos e a pessoa do setor designada, abra **Formalização** e
   o Edital, e acione *Verificar e exportar todos os aptos* e *Baixar pacote*.
2. O arquivo se chama `formalizacao-‹edital›-‹data›-‹exportação›.zip`. Baixe outro logo em seguida: o nome é outro.
3. Extraia. A raiz tem uma pasta por Perfil e dois arquivos:

   ```text
   Técnico em Informática para Internet — Noturno/
     Alice Souza (INS-2026-MNBV2ZHS)/
       Alice Souza - CPF.pdf
       Alice Souza - Histórico escolar.pdf
   Técnico em Logística — Vespertino/
     Heitor Lima (INS-2026-5M3K3T58)/
       …
   Conferência técnica.csv
   Relação de pessoas e documentos.csv
   ```

4. Abra a relação com dois cliques, no Excel em português: uma linha por pessoa e uma coluna por documento, com ✓ no que está no
   pacote e a situação por extenso no que falta. Selecione uma célula da tabela e
   acione *Filtro*: ele pega só a tabela, porque há uma linha em branco depois do cabeçalho.
5. Calcule o SHA-256 de qualquer PDF e compare com a conferência técnica, pelo caminho.
6. Exporte uma pessoa só: ela sai na mesma pasta de Perfil.
7. Na página da pessoa, *Baixar* um documento: `‹Nome› - ‹documento›.pdf`.
8. Apague um arquivo do armazenamento de teste e exporte todos: o nome termina em `-parcial.zip`, e a relação diz quem ficou
   de fora e por quê.
