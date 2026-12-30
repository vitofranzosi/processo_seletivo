# Estado da 253

**Implementada em 30/12/2026, em PR aberto; sem migration, sem tabela, sem papel.** A configuração vigente de um Edital publicado ou encerrado sai de uma instalação do GPS num arquivo `.gps`, com os anexos, e entra no rascunho vazio de um Edital de outra instalação pela porta "Partir de um arquivo". A importação é a quarta origem de `copiar_conteudo`; a única mudança em código compartilhado é a cópia dos anexos, que passou a receber de onde vêm os bytes. A conferência mostra o que entra, o que está no arquivo e não se aplica, as diferenças entre as duas instalações que alcançam o Edital e o que a origem tinha configurado depois de publicar. Na Revisão, o GPS diz o que mudou desde a importação.

Uma decisão nasceu na implementação (D-013): a fonte do sorteio que a instalação de destino não oferece é escolhida na conferência, porque o rascunho a recusa.

A revisão de código do PR, em 30/12, corrigiu dez pontos, todos com teste: a comparação desde a importação contava a renumeração e a retirada como alterações (D-015); o conteúdo montado à mão, com o resumo refeito, derrubava a conferência em vez de ser recusado; o nome do anexo e o que a conferência lista dos anexos vinham do manifesto, que ninguém confere; a leitura não limitava a profundidade; e o script da conferência dizia toda recusa como falha de conexão, não importava em navegador antigo e apagava a conferência que a própria página mandava refazer.

Pendente, e humano: a sessão com uma pessoa da equipe (SC-8656). Depois do merge: a nota das Novidades e a Visão do Sistema. Fora, por decisão: exportar rascunho, transportar o que se configura depois de publicar e arquivo como modelo da biblioteca.
