/* Date and time bar at the top of every page (same as biblialivre.app.br).
   Uses the LOCAL date and time of the device, in en-US.
   E.g. "Thursday, December 3, 2026 - 10:52 AM". Updates at the turn of each minute. */
(function () {
    var caixa = document.getElementById('data-hora');
    if (!caixa) return;
    function mostrar() {
        var agora = new Date();
        var data = agora.toLocaleDateString('en-US', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
        var hora = agora.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
        caixa.textContent = data + ' - ' + hora;
        setTimeout(mostrar, 60000 - agora.getSeconds() * 1000 - agora.getMilliseconds() + 50);
    }
    mostrar();
})();
