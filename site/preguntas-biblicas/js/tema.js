/* Preguntas Bíblicas (site) - applies the color and the mode before the page is drawn (no flicker).
   Same keys as the Portuguese sites on this domain (arc1911-cor, arc1911-modo): the choice is shared.
   Order: ?cor= and ?tema= in the URL (screenshots only) > saved choice > Default light. */
(function () {
  "use strict";
  var CORES = ["padrao", "azul", "vinho", "verde"];
  function ler(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  var raiz = document.documentElement;
  var m = /[?&]tema=(claro|escuro)/.exec(location.search);
  var modo = m ? m[1] : ler("arc1911-modo");
  if (modo !== "claro" && modo !== "escuro") modo = "claro";
  var c = /[?&]cor=(padrao|azul|vinho|verde)/.exec(location.search);
  var cor = c ? c[1] : ler("arc1911-cor");
  if (CORES.indexOf(cor) < 0) cor = "padrao";
  raiz.setAttribute("data-modo", modo);
  raiz.setAttribute("data-cor", cor);
  raiz.className += " js";
})();
