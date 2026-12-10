/* Barra de data e hora no topo de cada página (igual ao biblialivre.app.br).
   Usa a data e a hora LOCAIS do aparelho, em espanhol (es-419).
   Ex.: "jueves, 10 de diciembre de 2026 - 0:43". Atualiza na virada de cada minuto. */
(function () {
    var caixa = document.getElementById('data-hora');
    if (!caixa) return;
    function mostrar() {
        var agora = new Date();
        var data = agora.toLocaleDateString('es-419', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
        var hora = agora.toLocaleTimeString('es-419', { hour: 'numeric', minute: '2-digit' });
        caixa.textContent = data + ' - ' + hora;
        setTimeout(mostrar, 60000 - agora.getSeconds() * 1000 - agora.getMilliseconds() + 50);
    }
    mostrar();
})();
