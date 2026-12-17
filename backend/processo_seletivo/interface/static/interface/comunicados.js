/* O comunicado do Edital (192): o contador e o botão de publicar que espera a prévia nova.

   **Melhoria progressiva, e nada além.** Sem script, o limite está escrito junto do campo e o
   servidor recusa; a prévia desatualizada é recusada com `previa_desatualizada`, e a página volta
   com a prévia nova (FR-9452). O que o script acrescenta é avisar antes.

   - **O contador só fala perto do limite** (UX-1204): a região viva educada anuncia quando faltam
     menos de 10% dos caracteres, e cala antes disso. Um contador que fala a cada tecla é ruído.
   - **Mudou o texto depois da prévia, o botão de publicar desabilita** (UX-1206) até "Guardar e ver
     a prévia" de novo, e a frase diz por quê. A comparação é com o valor que a página trouxe: voltar
     ao texto da prévia reabilita. */
(function () {
  var formulario = document.getElementById("form-do-comunicado");
  if (!formulario) return;

  function restantes(campo) {
    var limite = parseInt(campo.getAttribute("data-limite"), 10);
    return limite - String(campo.value || "").trim().length;
  }

  function contar(campo) {
    var saida = document.getElementById("contador-" + campo.id);
    if (!saida) return;
    var limite = parseInt(campo.getAttribute("data-limite"), 10);
    var faltam = restantes(campo);
    if (faltam < 0) {
      saida.textContent = "Passou do limite em " + -faltam + " caracteres.";
    } else if (faltam < limite / 10) {
      saida.textContent = "Restam " + faltam + " caracteres.";
    } else {
      saida.textContent = "";
    }
  }

  var campos = formulario.querySelectorAll("[data-limite]");
  [].forEach.call(campos, function (campo) {
    contar(campo);
    campo.addEventListener("input", function () { contar(campo); });
  });

  var publicar = formulario.querySelector("[data-publicar]");
  if (!publicar || formulario.getAttribute("data-com-previa") !== "1") return;
  var desabilitadoDeInicio = publicar.disabled;
  var aviso = document.getElementById("mudou-depois-da-previa");
  var vigiados = formulario.querySelectorAll("#titulo, #texto, #motivo, #autoridade");
  var originais = [].map.call(vigiados, function (campo) { return campo.value; });

  function conferir() {
    var mudou = [].some.call(vigiados, function (campo, indice) {
      return campo.value !== originais[indice];
    });
    publicar.disabled = desabilitadoDeInicio || mudou;
    if (aviso) aviso.hidden = !mudou;
  }

  [].forEach.call(vigiados, function (campo) {
    campo.addEventListener("input", conferir);
    campo.addEventListener("change", conferir);
  });
})();
