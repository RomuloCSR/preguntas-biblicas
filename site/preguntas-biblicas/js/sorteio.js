/* Quiz Bíblico ARC-1911 - sorteio sem repetir.
   Cada modo (Geral, AT, NT, um livro) tem uma fila embaralhada com todos os ids.
   As perguntas saem na ordem da fila; nenhuma repete até a fila acabar.
   Quando acaba, a fila é embaralhada de novo (volta + 1), sem começar com a última que saiu.
   Sem dependências; funciona no navegador e no teste (teste-sorteio.html). */
(function (g) {
  "use strict";

  function embaralhar(lista, rnd) {
    rnd = rnd || Math.random;
    var a = lista.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(rnd() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  /* Estado guardado: { ordem: [ids], pos: n, voltas: k, aberta: bool }
     pos = quantas já saíram nesta volta; a pergunta da tela é ordem[pos - 1].
     aberta = a pergunta da tela ainda não foi respondida. */
  function estadoValido(estado, ids) {
    if (!estado || !estado.ordem || estado.ordem.length !== ids.length) return false;
    if (typeof estado.pos !== "number" || estado.pos < 0 || estado.pos > ids.length) return false;
    var mapa = {};
    for (var i = 0; i < ids.length; i++) mapa[ids[i]] = 1;
    for (var k = 0; k < estado.ordem.length; k++) {
      if (mapa[estado.ordem[k]] !== 1) return false;
      mapa[estado.ordem[k]] = 2; /* também pega id repetido */
    }
    return true;
  }

  function Sorteio(ids, estado, rnd) {
    this.ids = ids.slice();
    this.rnd = rnd || Math.random;
    if (estadoValido(estado, this.ids)) {
      this.estado = { ordem: estado.ordem.slice(), pos: estado.pos, voltas: estado.voltas || 0, aberta: !!estado.aberta, acertos: estado.acertos || 0 };
    } else {
      this.estado = { ordem: embaralhar(this.ids, this.rnd), pos: 0, voltas: 0, aberta: false, acertos: 0 };
    }
    this.recomecou = false;
  }

  Sorteio.prototype.total = function () { return this.estado.ordem.length; };
  /* Quantas já foram respondidas nesta volta (acertos = certas nesta volta, zera ao embaralhar). */
  Sorteio.prototype.respondidas = function () { return this.estado.pos - (this.estado.aberta ? 1 : 0); };
  /* A volta acabou: todas saíram e a última já foi respondida (hora do placar final). */
  Sorteio.prototype.acabou = function () { var e = this.estado; return e.pos >= e.ordem.length && !e.aberta; };

  /* A pergunta que está na tela (ou null). */
  Sorteio.prototype.atual = function () {
    var e = this.estado;
    return e.pos > 0 ? e.ordem[e.pos - 1] : null;
  };

  /* Tira a próxima pergunta da fila. Ao acabar a fila, embaralha de novo. */
  Sorteio.prototype.proximo = function () {
    var e = this.estado;
    this.recomecou = false;
    if (e.pos >= e.ordem.length) {
      var ultima = e.ordem[e.ordem.length - 1];
      var nova = embaralhar(this.ids, this.rnd);
      if (nova.length > 1 && nova[0] === ultima) {
        var t = nova[0]; nova[0] = nova[nova.length - 1]; nova[nova.length - 1] = t;
      }
      e.ordem = nova;
      e.pos = 0;
      e.voltas += 1;
      e.acertos = 0;
      this.recomecou = true;
    }
    e.pos += 1;
    e.aberta = true;
    return e.ordem[e.pos - 1];
  };

  g.QuizSorteio = { Sorteio: Sorteio, embaralhar: embaralhar, estadoValido: estadoValido };
})(typeof window !== "undefined" ? window : this);
