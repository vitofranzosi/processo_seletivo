/* A suspensão e a retomada das inscrições (194): o botão de publicar que espera a prévia nova.

   **Melhoria progressiva, e nada além.** Sem script, o servidor recusa a prévia desatualizada com
   `previa_desatualizada`, e a página volta com a prévia nova (FR-9679). O que o script acrescenta é
   avisar antes: mudou o motivo ou a autoridade depois da prévia, o botão desabilita (UX-1402) até
   "Ver a prévia" de novo, e a frase diz por quê. Voltar ao valor da prévia reabilita. */
(function () {
  var formulario = document.getElementById("form-da-suspensao");
  if (!formulario || formulario.getAttribute("data-com-previa") !== "1") return;
  var publicar = formulario.querySelector("[data-publicar]");
  if (!publicar) return;
  var desabilitadoDeInicio = publicar.disabled;
  var aviso = document.getElementById("mudou-depois-da-previa");
  var vigiados = formulario.querySelectorAll("#motivo, #autoridade");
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
