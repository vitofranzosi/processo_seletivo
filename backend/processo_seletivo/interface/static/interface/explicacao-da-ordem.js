/* A chave que mostra ou esconde por que cada pessoa está na posição (228, FR-13014).

   **Quem esconde é a folha de estilo**, pela caixa marcada ou não: sem este script a chave funciona
   do mesmo jeito, e só a memória entre telas se perde. A escolha mora no navegador, e não no
   servidor: é preferência de leitura, e não muda ordem, ato nem permissão.

   Carregado sem `defer`, logo depois da chave: quem a deixou ligada não vê a coluna aparecer depois
   da tabela. Daqui, `currentScript` está ao lado dela. */
(function () {
  var CHAVE = "gps.explicacao-da-ordem";
  var LIGADA = "ligada";
  var DESLIGADA = "desligada";

  function ler(armazenamento) {
    try {
      return Boolean(armazenamento) && armazenamento.getItem(CHAVE) === LIGADA;
    } catch (erro) {
      return false;
    }
  }

  function gravar(armazenamento, ligada) {
    try {
      if (armazenamento) armazenamento.setItem(CHAVE, ligada ? LIGADA : DESLIGADA);
    } catch (erro) {
      // Armazenamento cheio ou recusado: a escolha já valeu nesta tela, e é o que importa.
    }
  }

  function armazenamentoDoNavegador() {
    try {
      return window.localStorage;
    } catch (erro) {
      return null;
    }
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { CHAVE: CHAVE, ler: ler, gravar: gravar };
    return;
  }

  var bloco = document.currentScript && document.currentScript.parentElement;
  var caixa = bloco && bloco.querySelector("[data-explicar-a-ordem]");
  if (!caixa) return;
  var armazenamento = armazenamentoDoNavegador();
  caixa.checked = ler(armazenamento);
  caixa.addEventListener("change", function () {
    gravar(armazenamento, caixa.checked);
  });
})();
