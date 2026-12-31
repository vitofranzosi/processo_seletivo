# Estado da 259

**Primeira entrega implementada em 30/12/2026: o mecanismo e o Elaborador.** Uma migration, `seguranca/0005`; todo vínculo que já existia continua valendo na unidade inteira.

Provado com a mesma pessoa em três unidades cujos Processos têm códigos iguais: cada unidade só dá o que foi concedido nela. Os 23 comandos do Elaborador recusam outro Processo, também com a página do próprio aberta. Rota a rota, quem tem o papel só no Processo vê as mesmas ações de quem o tem na unidade.

Medido na tela real, com 120 Processos em andamento, 80 encerrados e 45 pessoas:

| | |
|---|---|
| Escolher o Processo | busca por código ou título, 20 por página, cerca de 30 ms no navegador da suíte |
| Página Toda a unidade | de 12.178 para 4.276 pixels de altura |
| Consultas com 3 e com 63 Processos | as mesmas |

Telas em [capturas/](capturas/), com nomes fictícios.

**Limite conhecido:** dar o mesmo papel em dez Processos são dez operações. Quem precisa disso costuma precisar do papel na unidade.

Falta: Homologador e Publicador; Julgador, depois da `256`; Novidades e Visão do Sistema, depois do merge; e o uso por quem administra acessos.
