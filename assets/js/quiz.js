/* Preguntas Bíblicas (site /preguntas-biblicas/) - versão em espanhol do /quiz-biblico/, mesma lógica e visual do /bible-quiz/.
     index.html                 Home, By book, General, OT and NT  (#livros, #quiz/geral, #quiz/at, #quiz/nt)
     <libro>/preguntas-de-<libro>.html    the quiz of that book    (#quiz)
     acerca-de.html, politica-de-privacidad.html, 404.html   only color, mode and Share (no questions)
   "/novo" at the end of the route (#quiz/at/novo) = challenge accepted: starts over if the mode is finished.
   Data: dados/livros.js (book list) and dados/todas.js or dados/livro-NN.js (questions).
   Progress in localStorage, own keys (preguntas-biblicas-*). Color and mode use the same keys as the
   Portuguese sites (arc1911-cor, arc1911-modo), so the choice is the same on the whole domain.
   Parameters only for screenshots and tests (nothing is saved with them):
     ?q=JHN-002  ?resp=certa|errada  ?dica=1  ?fim=N  ?indicar=1  ?tema=  ?cor= */
(function () {
  "use strict";

  var Q = window.QUIZ || { livros: [], p: {} };
  var S = window.QuizSorteio;
  var LETRAS = ["A", "B", "C"];
  var CHAVE = "preguntas-biblicas-progreso-v1";
  var CHAVE_FEITOS = "preguntas-biblicas-hechos-v1";
  var CHAVE_MODO = "arc1911-modo";
  var CHAVE_COR = "arc1911-cor";
  var SITE = "https://www.biblialivre.app.br/preguntas-biblicas/";
  var PAYPAL = "rocosari@gmail.com";
  var LIVRO = parseInt(document.body.getAttribute("data-livro") || "0", 10); /* 0 = not a book page */
  var PRE = LIVRO ? "../" : "";

  function $(id) { return document.getElementById(id); }
  function milhar(n) { return n < 10000 ? String(n) : String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); } /* espanhol: 1338, 12.345 */
  function plural(n, um, varios) { return milhar(n) + " " + (n === 1 ? um : varios); }

  /* Visible focus only for keyboard users (same as the apps). */
  var raiz = document.documentElement;
  function marcarToque() { raiz.classList.add("toque"); }
  document.addEventListener("pointerdown", marcarToque, true);
  document.addEventListener("touchstart", marcarToque, true);
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Tab" || ev.key.indexOf("Arrow") === 0 || ev.key === "Enter" || ev.key === " ") raiz.classList.remove("toque");
  }, true);

  /* ---------- Screenshot parameters ---------- */
  var params = {};
  location.search.replace(/^\?/, "").split("&").forEach(function (par) {
    if (!par) return;
    var kv = par.split("=");
    try { params[decodeURIComponent(kv[0])] = decodeURIComponent(kv[1] || ""); } catch (e) { /* malformed parameter (?x=%): ignored */ }
  });
  var demo = !!(params.q || params.resp || params.dica || params.tema || params.cor || params.fim || params.indicar);

  /* ---------- Storage (with an in-memory fallback) ---------- */
  var memoria = {};
  var armazem = {
    ler: function (k) {
      if (demo) return memoria[k] || null;
      try { return window.localStorage.getItem(k); } catch (e) { return memoria[k] || null; }
    },
    gravar: function (k, v) {
      memoria[k] = v;
      if (demo) return;
      try { window.localStorage.setItem(k, v); } catch (e) { /* no localStorage: stays in memory */ }
    }
  };

  /* ---------- Light/dark mode and color (all pages) ---------- */
  var LUA = '<svg class="simbolo" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M20.6 14.9A8.8 8.8 0 0 1 9.1 3.4a9 9 0 1 0 11.5 11.5Z"/></svg>';
  var SOL = '<svg class="simbolo" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.6" fill="currentColor"/>' +
    '<path fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" d="M12 1.8v2.6M12 19.6v2.6M1.8 12h2.6M19.6 12h2.6M4.8 4.8l1.8 1.8M17.4 17.4l1.8 1.8M4.8 19.2l1.8-1.8M17.4 6.6l1.8-1.8"/></svg>';
  function rotuloTema() {
    var escuro = raiz.getAttribute("data-modo") === "escuro";
    var b = $("btnTema");
    b.innerHTML = escuro ? SOL : LUA;
    b.setAttribute("aria-label", escuro ? "Modo claro" : "Modo oscuro");
  }
  $("btnTema").addEventListener("click", function () {
    var novo = raiz.getAttribute("data-modo") === "escuro" ? "claro" : "escuro";
    raiz.setAttribute("data-modo", novo);
    armazem.gravar(CHAVE_MODO, novo);
    rotuloTema();
  });
  rotuloTema();

  var CORES = ["padrao", "azul", "vinho", "verde"];
  var NOMES_COR = { padrao: "Predeterminado", azul: "Azul", vinho: "Vino", verde: "Verde" };
  function rotuloCor() {
    var cor = raiz.getAttribute("data-cor") || "padrao";
    $("btnCor").setAttribute("aria-label", "Cambiar el color (ahora: " + NOMES_COR[cor] + ")");
  }
  $("btnCor").addEventListener("click", function () {
    var atual = raiz.getAttribute("data-cor");
    var nova = CORES[(CORES.indexOf(atual) + 1) % CORES.length];
    raiz.setAttribute("data-cor", nova);
    armazem.gravar(CHAVE_COR, nova);
    rotuloCor();
  });
  rotuloCor();

  /* ---------- Share ----------
     Phone with navigator.share: the system share sheet (WhatsApp, Telegram, email).
     Computer: copies the text and says "Copied". */
  function textoIndicar() {
    /* As 3 páginas dos apps (uma por linha) antes do link do site, como no bible-quiz (dono, 10/12/2026) */
    return "Preguntas Bíblicas - Sabiduría y Conocimiento\n" +
      milhar(Q.total || 0) + " preguntas de los 66 libros de la Biblia, con pista y el versículo.\n" +
      "Texto bíblico: Reina-Valera 1909, ortografía actualizada (dominio público).\n" +
      "Gratis y sin anuncios. Las apps funcionan sin internet.\n\n" +
      "Descargue la app:\n" +
      "Android (celular): https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk\n" +
      "Windows (computadora): https://github.com/RomuloCSR/preguntas-biblicas-windows-app\n" +
      "Linux (computadora): https://github.com/RomuloCSR/preguntas-biblicas-linux-app\n\n" +
      "Juegue en el sitio: " + SITE + "\n\n" +
      "Donativos voluntarios al ministerio por PayPal: " + PAYPAL;
  }
  var tempoAviso = null;
  function avisar(msg) {
    var a = $("aviso-copiado");
    a.textContent = msg;
    a.hidden = false;
    clearTimeout(tempoAviso);
    tempoAviso = setTimeout(function () { a.hidden = true; }, 2600);
  }
  function copiarTexto(t) {
    var ok = "¡Copiado! Péguelo en WhatsApp, en un correo o donde prefiera.";
    function reserva() {
      var area = document.createElement("textarea");
      area.value = t;
      area.setAttribute("readonly", "");
      area.style.position = "fixed"; area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      var deu = false;
      try { deu = document.execCommand("copy"); } catch (e) { deu = false; }
      document.body.removeChild(area);
      avisar(deu ? ok : "No se pudo copiar.");
    }
    if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
      navigator.clipboard.writeText(t).then(function () { avisar(ok); }, reserva);
    } else {
      reserva();
    }
  }
  function indicar() {
    var t = textoIndicar();
    if (navigator.share && /Android|iPhone|iPad|Mobile/i.test(navigator.userAgent)) {
      navigator.share({ title: "Preguntas Bíblicas", text: t }).catch(function () { /* cancelled */ });
      return;
    }
    copiarTexto(t);
  }
  window.QuizIndicarTexto = textoIndicar;
  Array.prototype.forEach.call(document.querySelectorAll(".js-indicar"), function (b) {
    b.addEventListener("click", indicar);
  });
  if (params.indicar) avisar("¡Copiado! Péguelo en WhatsApp, en un correo o donde prefiera.");

  /* Page without a quiz (Acerca de, Privacidad, 404): stop here. */
  if (!$("telaQuiz")) return;

  /* ---------- Data ---------- */
  var porId = {};
  var livroDe = {};
  var modos = {};
  var completo = Q.livros.every(function (l) { return !!Q.p[l.n]; }); /* index: all questions */
  if (completo) { modos.geral = []; modos.at = []; modos.nt = []; }
  Q.livros.forEach(function (l) {
    var lista = Q.p[l.n];
    if (!lista) return;
    modos["livro-" + l.n] = [];
    lista.forEach(function (q) {
      porId[q.id] = q;
      livroDe[q.id] = l;
      modos["livro-" + l.n].push(q.id);
      if (completo) {
        modos.geral.push(q.id);
        modos[l.t === "AT" ? "at" : "nt"].push(q.id);
      }
    });
  });
  function livroNum(n) { return Q.livros[n - 1]; }
  function qtd(m) {
    if (modos[m]) return modos[m].length;
    if (m === "geral") return Q.total;
    var t = m === "at" ? "AT" : "NT";
    return Q.livros.reduce(function (s, l) { return s + (l.t === t ? l.q : 0); }, 0);
  }

  /* The right answer is encoded in the data file (it is not written as text).
     shortcut: hides it only from a plain reading of the file, not from someone decoding the JS; enough for a pastime. */
  function indiceCerto(q) {
    var s = 0;
    for (var i = 0; i < q.id.length; i++) s += q.id.charCodeAt(i);
    return (q.c - (s % 3) + 3) % 3;
  }

  function nomeModo(m) {
    if (m === "geral") return "General";
    if (m === "at") return "Antiguo Testamento";
    if (m === "nt") return "Nuevo Testamento";
    var l = livroNum(parseInt(m.slice(6), 10));
    return l ? l.nome : "";
  }

  /* ---------- Progress and finished books ---------- */
  var progresso = {};
  try { progresso = JSON.parse(armazem.ler(CHAVE) || "{}") || {}; } catch (e) { progresso = {}; }
  function salvar() { armazem.gravar(CHAVE, JSON.stringify(progresso)); }
  var feitos = {};
  try { feitos = JSON.parse(armazem.ler(CHAVE_FEITOS) || "{}") || {}; } catch (e) { feitos = {}; }
  function salvarFeitos() { armazem.gravar(CHAVE_FEITOS, JSON.stringify(feitos)); }

  /* Small mark on finished books (By book list on the home page): "✓ 6/6". */
  function marcarFeitos() {
    Array.prototype.forEach.call(document.querySelectorAll(".livro-feito[data-num]"), function (el) {
      var l = livroNum(parseInt(el.getAttribute("data-num"), 10));
      var melhor = feitos[l.n];
      if (melhor === undefined) { el.hidden = true; return; }
      el.textContent = "✓ " + melhor + "/" + l.q;
      el.setAttribute("aria-label", "terminado, mejor resultado " + melhor + " de " + l.q);
      el.hidden = false;
    });
  }
  marcarFeitos();

  /* ---------- Next challenge (always bigger), same as the apps ----------
     After a book: another 30-question book of the same Testament, not finished yet.
     If none: the whole Testament. After OT or NT: General. After General: again. */
  function hrefLivro(l) { return PRE + l.s + "/preguntas-de-" + l.s + ".html#quiz/novo"; }
  function sugerirDesafio(m) {
    if (m === "geral") {
      return { texto: "¡Muy bien! Usted recorrió toda la Biblia. ¿Qué tal seguir y acertar todavía más?", botao: "Jugar General otra vez ›", modo: "geral" };
    }
    if (m === "at" || m === "nt") {
      return { texto: "Próximo desafío: ¿qué tal el modo General, con " + milhar(qtd("geral")) + " preguntas de toda la Biblia?", botao: "Acepte el desafío ›", modo: "geral" };
    }
    var atual = livroNum(parseInt(m.slice(6), 10));
    var opcoes = Q.livros.filter(function (b) {
      return b.n !== atual.n && b.t === atual.t && b.q === 30 && feitos[b.n] === undefined;
    });
    if (opcoes.length) {
      var b = opcoes[Math.floor(Math.random() * opcoes.length)];
      return { texto: "Próximo desafío: ¿qué tal " + b.nome + ", con " + b.q + " preguntas?", botao: "Acepte el desafío ›", modo: "livro-" + b.n, href: hrefLivro(b) };
    }
    var t = atual.t === "AT" ? "at" : "nt";
    return { texto: "Próximo desafío: ¿qué tal todo el " + nomeModo(t) + ", con " + milhar(qtd(t)) + " preguntas?", botao: "Acepte el desafío ›", modo: t, href: PRE + "index.html#quiz/" + t + "/novo" };
  }
  window.QuizTeste = { sugerir: sugerirDesafio, feitos: feitos, certo: function (id) { return porId[id] ? indiceCerto(porId[id]) : -1; },
    atual: function () { return perguntaAtual ? perguntaAtual.id : null; } };

  /* ---------- Screens ---------- */
  var telas = ["telaInicio", "telaLivros", "telaQuiz", "telaFim"].filter(function (t) { return !!$(t); });
  function mostrar(id) {
    telas.forEach(function (t) { $(t).hidden = (t !== id); });
    if (id !== "telaQuiz") $("barraProxima").hidden = true;
    window.scrollTo(0, 0);
  }

  /* ---------- Verse numbers (same as the apps) ---------- */
  function numerosDaRef(ref) {
    var m = /:([\d,\s\-–]+)\s*$/.exec(ref || "");
    if (!m) return [];
    var lista = [];
    m[1].split(",").forEach(function (parte) {
      var ab = parte.split(/[-–]/);
      var a = parseInt(ab[0], 10), b = parseInt(ab[ab.length - 1], 10);
      if (isNaN(a)) return;
      if (isNaN(b) || b < a || b - a > 60) b = a;
      for (var n = a; n <= b; n++) lista.push(n);
    });
    return lista;
  }
  function montarVersos(el, texto, ref) {
    el.innerHTML = "";
    var nums = numerosDaRef(ref);
    if (nums.length < 2) { el.textContent = texto; return; }
    var pos = 0, partes = [];
    nums.forEach(function (n) {
      var re = new RegExp("(^|\\s)(" + n + ")\\s", "g");
      re.lastIndex = pos;
      var achou = re.exec(texto);
      if (!achou) return;
      var ini = achou.index + achou[1].length;
      partes.push({ ini: ini, fim: re.lastIndex, n: n });
      pos = re.lastIndex;
    });
    if (partes.length < 2) { el.textContent = texto; return; }
    var cursor = 0;
    partes.forEach(function (p) {
      if (p.ini > cursor) el.appendChild(document.createTextNode(texto.slice(cursor, p.ini)));
      var sup = document.createElement("sup");
      sup.className = "vn";
      sup.textContent = String(p.n);
      el.appendChild(sup);
      cursor = p.fim;
    });
    el.appendChild(document.createTextNode(texto.slice(cursor)));
  }

  /* ---------- Quiz ---------- */
  var modoAtual = null;
  var sorteio = null;
  var perguntaAtual = null;
  var respondida = false;
  var desafio = null;

  function abrirModo(m, recomecar) {
    if (!modos[m]) { location.hash = ""; return; }
    modoAtual = m;
    sorteio = new S.Sorteio(modos[m], progresso[m]);
    if (params.fim) {
      /* screenshots only: pretend the round ended with this many right answers */
      sorteio.estado.pos = sorteio.estado.ordem.length;
      sorteio.estado.aberta = false;
      sorteio.estado.acertos = Math.min(parseInt(params.fim, 10) || 0, sorteio.estado.ordem.length);
    }
    if (sorteio.acabou() && !params.q) {
      if (!recomecar) { mostrarFim(); return; }
      sorteio.proximo(); /* challenge accepted on a finished mode: start again */
      sorteio.estado.aberta = false;
      sorteio.estado.pos = 0;
    }
    mostrar("telaQuiz");
    var id = (sorteio.estado.aberta && sorteio.atual()) ? sorteio.atual() : sorteio.proximo();
    if (params.q && porId[params.q]) id = params.q;
    guardar();
    desenharPergunta(id);
    if (params.resp) {
      var certa = indiceCerto(porId[id]);
      var escolha = params.resp === "certa" ? certa : (certa + 1) % 3;
      var botoes = $("opcoes").children;
      for (var i = 0; i < botoes.length; i++) {
        if (parseInt(botoes[i].getAttribute("data-original"), 10) === escolha) { responder(botoes[i], false); break; }
      }
    } else if (params.dica) {
      alternarDica();
    }
  }

  function guardar() { progresso[modoAtual] = sorteio.estado; salvar(); }

  function desenharPergunta(id) {
    var q = porId[id];
    var l = livroDe[id];
    perguntaAtual = q;
    respondida = false;
    var e = sorteio.estado;
    $("indicador").textContent = nomeModo(modoAtual) + " · " + milhar(e.pos) + " de " + milhar(e.ordem.length);
    atualizarPlacar();
    var aviso = $("aviso");
    if (sorteio.recomecou) {
      aviso.textContent = "Usted ya vio las " + milhar(e.ordem.length) + " preguntas de este modo. Se mezclaron de nuevo.";
      aviso.hidden = false;
    } else {
      aviso.hidden = true;
    }
    var lp = $("livroDaPergunta");
    if (modoAtual.indexOf("livro-") === 0) { lp.hidden = true; } else { lp.textContent = "Libro: " + l.nome; lp.hidden = false; }
    $("pergunta").textContent = q.p;

    var caixa = $("opcoes");
    caixa.innerHTML = "";
    S.embaralhar([0, 1, 2]).forEach(function (original, pos) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "opcao";
      b.setAttribute("data-original", String(original));
      var letra = document.createElement("span");
      letra.className = "letra";
      letra.setAttribute("aria-hidden", "true");
      letra.textContent = LETRAS[pos];
      var texto = document.createElement("span");
      texto.className = "opcao-texto";
      texto.textContent = q.o[original];
      var marca = document.createElement("span");
      marca.className = "marca-resp";
      marca.setAttribute("aria-hidden", "true");
      b.setAttribute("aria-label", LETRAS[pos] + ": " + q.o[original]);
      b.appendChild(letra);
      b.appendChild(texto);
      b.appendChild(marca);
      b.addEventListener("click", function () { responder(b, true); });
      caixa.appendChild(b);
    });

    $("textoDica").textContent = q.d;
    $("btnDica").hidden = false;
    $("btnDica").setAttribute("aria-expanded", "false");
    $("caixaDica").hidden = true;
    $("dicaRef").textContent = q.v;
    montarVersos($("dicaTexto"), q.t, q.v);
    $("resultado").hidden = true;
    $("barraProxima").hidden = true;
  }

  function atualizarPlacar() {
    $("placar").textContent = "Aciertos: " + milhar(sorteio.estado.acertos) + " de " + milhar(sorteio.respondidas());
  }

  /* ---------- Final score ---------- */
  function mostrarFim() {
    var e = sorteio.estado;
    var nome = nomeModo(modoAtual);
    var livro = modoAtual.indexOf("livro-") === 0;
    mostrar("telaFim");
    $("fimModo").textContent = nome;
    $("fimAcertos").textContent = milhar(e.acertos);
    $("fimTotal").textContent = milhar(e.ordem.length);
    $("fimFrase").textContent = nome + ": acertó " + milhar(e.acertos) + " de " + milhar(e.ordem.length) + ".";
    var parte = e.ordem.length ? e.acertos / e.ordem.length : 0;
    $("fimMsg").textContent = parte >= 0.9 ? "¡Excelente! Siga leyendo la Biblia." :
      parte >= 0.6 ? "¡Muy bien! La lectura nos ayuda a crecer en conocimiento." :
      "¡Buen comienzo! Lea los versículos de las pistas y juegue otra vez.";
    var outro = $("btnOutro");
    if (livro) { outro.textContent = "Elegir otro libro"; outro.href = PRE + "index.html#livros"; }
    else { outro.textContent = "Volver al inicio"; outro.href = "#inicio"; }
    if (livro) {
      var num = modoAtual.slice(6);
      if (feitos[num] === undefined || e.acertos > feitos[num]) feitos[num] = e.acertos;
      salvarFeitos();
      marcarFeitos();
    }
    desafio = sugerirDesafio(modoAtual);
    $("fimDesafio").textContent = desafio.texto;
    $("btnDesafio").textContent = desafio.botao;
    $("btnDeNovo").hidden = (desafio.modo === modoAtual);
    $("fimTitulo").focus();
  }

  $("btnDesafio").addEventListener("click", function () {
    if (!desafio) return;
    if (desafio.modo === modoAtual) { $("btnDeNovo").click(); return; }
    if (desafio.href) { location.href = desafio.href; return; }
    location.hash = "#quiz/" + desafio.modo + "/novo";
  });

  $("btnDeNovo").addEventListener("click", function () {
    params.q = params.resp = params.dica = params.fim = "";
    var id = sorteio.proximo(); /* round finished: shuffle again and reset the score */
    guardar();
    mostrar("telaQuiz");
    desenharPergunta(id);
    $("pergunta").focus();
  });

  function alternarDica() {
    var cx = $("caixaDica");
    cx.hidden = !cx.hidden;
    $("btnDica").setAttribute("aria-expanded", cx.hidden ? "false" : "true");
  }

  function responder(botao, focar) {
    if (respondida) return;
    respondida = true;
    var q = perguntaAtual;
    var certa = indiceCerto(q);
    var escolha = parseInt(botao.getAttribute("data-original"), 10);
    var acertou = escolha === certa;
    var letraCerta = "";
    var botoes = $("opcoes").children;
    for (var i = 0; i < botoes.length; i++) {
      var b = botoes[i];
      var orig = parseInt(b.getAttribute("data-original"), 10);
      b.disabled = true;
      if (orig === certa) {
        b.className += " certa";
        b.lastChild.textContent = "✓";
        letraCerta = LETRAS[i];
      } else if (b === botao) {
        b.className += " errada";
        b.lastChild.textContent = "✗";
      }
    }
    sorteio.estado.aberta = false;
    if (acertou) sorteio.estado.acertos += 1;
    atualizarPlacar();
    guardar();

    var v = $("veredito");
    v.className = "veredito " + (acertou ? "ok" : "erro");
    v.textContent = acertou ? "✓ ¡Muy bien! Es la respuesta correcta." : "✗ Esta vez no. La respuesta correcta es la letra " + letraCerta + ".";
    $("respRef").textContent = "\uD83D\uDCD6 " + q.v;
    montarVersos($("respTexto"), q.t, q.v);
    $("respAprendizado").textContent = q.a;
    $("btnDica").hidden = true;
    $("caixaDica").hidden = true;
    $("resultado").hidden = false;
    $("btnProxima").innerHTML = sorteio.acabou() ? "Ver el resultado &#8250;" : "Siguiente pregunta &#8250;";
    $("barraProxima").hidden = false;
    if (focar) v.focus({ preventScroll: true });
  }

  $("btnDica").addEventListener("click", alternarDica);
  $("btnProxima").addEventListener("click", function () {
    params.q = params.resp = params.dica = "";
    if (sorteio.acabou()) { mostrarFim(); return; }
    var id = sorteio.proximo();
    guardar();
    desenharPergunta(id);
    window.scrollTo(0, 0);
    $("pergunta").focus();
  });

  /* ---------- Routes ---------- */
  function rota() {
    var h = location.hash.replace(/^#/, "");
    var partes = h.split("/");
    var novo = partes[partes.length - 1] === "novo";
    if (novo && history.replaceState) {
      /* "/novo" counts once: on reload the quiz continues where it stopped */
      history.replaceState(null, "", location.pathname + location.search + "#" + partes.slice(0, -1).join("/"));
    }
    if (h === "livros" && $("telaLivros")) { modoAtual = null; marcarFeitos(); mostrar("telaLivros"); return; }
    if (partes[0] === "quiz") {
      if (LIVRO) { abrirModo("livro-" + LIVRO, novo); return; }
      if (partes[1]) { abrirModo(partes[1], novo); return; }
    }
    modoAtual = null;
    mostrar("telaInicio");
  }
  window.addEventListener("hashchange", rota);
  rota();
})();
