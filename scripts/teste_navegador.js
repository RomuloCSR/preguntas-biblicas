// Teste real no Microsoft Edge (headless), sem dependências: Node 22 + Chrome DevTools Protocol.
// Sobe um servidor só local (127.0.0.1) com a pasta site/, abre o Edge e joga de verdade:
// 1 rodada de 3 Juan até o placar final, Pista, certo/errado, cores, modo escuro, Compartir (PC e celular), 404.
// Prints: _docs/prints/<tela>-pc.png (1360x768) e <tela>-celular.png (412x915).
// Uso (Windows):  node scripts\teste_navegador.js      Saída: _docs/teste-navegador.txt
"use strict";
const http = require("http");
const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawn } = require("child_process");

const RAIZ = path.dirname(__dirname);
const SITE = path.join(RAIZ, "site");
const OUT = path.join(RAIZ, "_docs", "prints");
const PORTA = 8766, DEPURA = 9334;
const ORIGEM = `http://127.0.0.1:${PORTA}/preguntas-biblicas/`;
const SITE_URL = "https://www.biblialivre.app.br/preguntas-biblicas/";
const EDGE = path.join(process.env["ProgramFiles(x86)"] || "C:\\Program Files (x86)", "Microsoft", "Edge", "Application", "msedge.exe");
const UA_CEL = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";
const TIPOS = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".xml": "application/xml" };
const CEL = { w: 412, h: 915 };

const log = [];
let falhas = 0;
function dizer(s) { console.log(s); log.push(s); }
function conferir(ok, txt) { if (!ok) falhas++; dizer((ok ? "  OK    " : "  FALHA ") + txt); }
const espera = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------- servidor local ----------
const servidor = http.createServer((req, res) => {
  let p = decodeURIComponent(req.url.split("?")[0].split("#")[0]);
  if (p.endsWith("/")) p += "index.html";
  const arq = path.normalize(path.join(SITE, p));
  if (!arq.startsWith(SITE) || !fs.existsSync(arq) || fs.statSync(arq).isDirectory()) { res.writeHead(404); res.end("404"); return; }
  res.writeHead(200, { "Content-Type": TIPOS[path.extname(arq)] || "application/octet-stream" });
  fs.createReadStream(arq).pipe(res);
});

// ---------- CDP ----------
let ws, seq = 0;
const pend = new Map(), ouvintes = [];
function cdp(method, params = {}) {
  const id = ++seq;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((ok, erro) => pend.set(id, { ok, erro }));
}
function evento(nome, ms = 15000) {
  return new Promise((ok, erro) => {
    const t = setTimeout(() => erro(new Error("tempo esgotado: " + nome)), ms);
    ouvintes.push({ nome, f: (p) => { clearTimeout(t); ok(p); } });
  });
}
async function js(expr) {
  const r = await cdp("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error("JS: " + (r.exceptionDetails.exception && r.exceptionDetails.exception.description || r.exceptionDetails.text));
  return r.result.value;
}
async function abrir(url) {
  const carregou = evento("Page.loadEventFired");
  await cdp("Page.navigate", { url });
  await carregou;
  await espera(250);
}
async function captura(nome) {
  const r = await cdp("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(OUT, nome + ".png"), Buffer.from(r.data, "base64"));
  dizer("  print " + path.join(OUT, nome + ".png"));
}
async function tela(tipo) {
  if (tipo === "pc") {
    await cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 768, deviceScaleFactor: 1, mobile: false });
    await cdp("Emulation.setTouchEmulationEnabled", { enabled: false });
    await cdp("Emulation.setUserAgentOverride", { userAgent: UA_PC });
  } else {
    await cdp("Emulation.setDeviceMetricsOverride", { width: CEL.w, height: CEL.h, deviceScaleFactor: 1, mobile: true });
    await cdp("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
    await cdp("Emulation.setUserAgentOverride", { userAgent: UA_CEL });
  }
}
let UA_PC = "";
const visivel = (sel) => `(function(){var e=document.querySelector(${JSON.stringify(sel)});return !!e && !e.hidden && e.offsetParent!==null;})()`;
const texto = (sel) => `(function(){var e=document.querySelector(${JSON.stringify(sel)});return e?e.textContent:null;})()`;
const clicar = (sel) => js(`document.querySelector(${JSON.stringify(sel)}).click()`).then(() => espera(200));
// clica numa resposta certa (true) ou errada (false) da pergunta da tela
const responder = (certa) => js(`(function(){var c=QuizTeste.certo(QuizTeste.atual());var b=[].slice.call(document.querySelectorAll('#opcoes .opcao'));
  var alvo=b.filter(function(x){return (parseInt(x.getAttribute('data-original'),10)===c)===${certa};})[0];alvo.click();return alvo.textContent;})()`).then(async (t) => { await espera(200); return t; });
// Botões de download dos apps só no Inicio e no Acerca de, iguais aos do bible-quiz (dono, 10/12/2026)
const BOTOES_APPS = "Array.from(document.querySelectorAll('.baixar-apps a')).map(a => a.textContent + ' ' + a.href).join(' | ')";
const BOTOES_ESPERADO = [
  "Androidarchivo .apk https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk/releases/latest/download/PreguntasBiblicas.apk",
  "Windowsarchivo .zip https://github.com/RomuloCSR/preguntas-biblicas-windows-app/releases/latest/download/PreguntasBiblicas-Windows.zip",
  "Linuxarchivo .tar.gz https://github.com/RomuloCSR/preguntas-biblicas-linux-app/releases/latest/download/PreguntasBiblicas-Linux.tar.gz"].join(" | ");
const TITULO_BAIXAR = "Descargue Preguntas Bíblicas gratis";
// Páginas de libro: sin sección de descarga ni enlaces de apps
const SEM_APPS = "!document.querySelector('.baixar-apps') && !/\\.apk|releases|Descargue/i.test(document.documentElement.outerHTML)";
const EDICAO = "Texto bíblico: Reina-Valera 1909 (ortografía actualizada) · Dominio público";

// ---------- roteiro ----------
async function rodada3Juan(sufixo, capturar) {
  await abrir(ORIGEM + "3-juan/preguntas-de-3-juan.html");
  conferir(await js(texto("h1")) === "Preguntas de 3 Juan", "página del libro: h1 '" + await js(texto("h1")) + "'");
  conferir(await js(SEM_APPS), "página del libro: sin sección de descarga de apps");
  await clicar('a[href="#quiz"]');
  conferir(await js(visivel("#telaQuiz")), "Comenzar: abrió la pregunta");
  conferir(await js(texto("#indicador")) === "3 Juan · 1 de 6", "indicador: " + await js(texto("#indicador")));
  conferir(await js("document.querySelectorAll('#opcoes .opcao').length") === 3, "3 respuestas en la pantalla");
  // Pista
  const dica = await js(texto("#textoDica"));
  conferir(/^Pista: lea 3 Juan 1:\d+(-\d+)?$/.test(dica), "botón 💡 de la Pista: " + dica);
  conferir((await js(texto("#btnDica"))).indexOf("💡") === 0, "botón con 💡");
  await clicar("#btnDica");
  const ref = await js(texto("#dicaRef")), verso = await js(texto("#dicaTexto"));
  conferir(await js(visivel("#caixaDica")) && verso.length > 20 && "Pista: lea " + ref === dica, "Pista abierta muestra el versículo RV1909: " + ref + " " + verso);
  conferir(await js("document.querySelectorAll('#caixaDica a, #resultado a').length") === 0, "sin enlaces en la Pista");
  if (capturar) await captura("pista-abierta-" + sufixo);
  // errada
  await responder(false);
  conferir(await js("document.querySelectorAll('#opcoes .errada').length===1 && document.querySelectorAll('#opcoes .certa').length===1"), "incorrecta: marcó la incorrecta (rojo) y la correcta (verde)");
  conferir(/^✗ Esta vez no/.test(await js(texto("#veredito"))), "veredicto: " + await js(texto("#veredito")));
  conferir(await js(texto("#respTexto")) === verso && await js(texto("#respAprendizado")) !== "", "versículo y aprendizaje después de responder: " + await js(texto("#respAprendizado")));
  conferir(await js(texto("#placar")) === "Aciertos: 0 de 1", "marcador: " + await js(texto("#placar")));
  if (capturar) await captura("respuesta-" + sufixo);
  // 5 certas
  for (let i = 2; i <= 6; i++) {
    await clicar("#btnProxima");
    await responder(true);
    if (i === 2) conferir(/^✓ ¡Muy bien!/.test(await js(texto("#veredito"))), "correcta: " + await js(texto("#veredito")));
  }
  conferir(/Ver el resultado/.test(await js(texto("#btnProxima"))), "última pregunta: botón 'Ver el resultado'");
  await clicar("#btnProxima");
  conferir(await js(visivel("#telaFim")), "resultado final abierto");
  conferir(await js(texto("#fimFrase")) === "3 Juan: acertó 5 de 6.", "resultado final: " + await js(texto("#fimFrase")));
  dizer("  próximo desafío: " + await js(texto("#fimDesafio")) + " | botón: " + await js(texto("#btnDesafio")));
  conferir(/^Próximo desafío: ¿qué tal /.test(await js(texto("#fimDesafio"))), "próximo desafío sugerido");
  conferir(await js("localStorage.getItem('preguntas-biblicas-hechos-v1')") === '{"64":5}', "progreso en localStorage: " + await js("localStorage.getItem('preguntas-biblicas-hechos-v1')"));
  if (capturar) await captura("resultado-" + sufixo);
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  for (const f of fs.readdirSync(OUT)) if (f.endsWith(".png")) fs.unlinkSync(path.join(OUT, f));
  await new Promise((r) => servidor.listen(PORTA, "127.0.0.1", r));
  const perfil = fs.mkdtempSync(path.join(os.tmpdir(), "preguntas-biblicas-edge-"));
  const edge = spawn(EDGE, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
    `--remote-debugging-port=${DEPURA}`, `--user-data-dir=${perfil}`, "about:blank"], { stdio: "ignore" });
  try {
    let alvo = null;
    for (let i = 0; i < 50 && !alvo; i++) {
      await espera(200);
      try { alvo = (await (await fetch(`http://127.0.0.1:${DEPURA}/json/list`)).json()).find((t) => t.type === "page"); } catch (e) { /* ainda abrindo */ }
    }
    if (!alvo) throw new Error("o Edge não abriu");
    ws = new WebSocket(alvo.webSocketDebuggerUrl);
    await new Promise((ok, erro) => { ws.onopen = ok; ws.onerror = erro; });
    ws.onmessage = (m) => {
      const d = JSON.parse(m.data);
      if (d.id && pend.has(d.id)) { const p = pend.get(d.id); pend.delete(d.id); d.error ? p.erro(new Error(d.error.message)) : p.ok(d.result); }
      else if (d.method) for (let i = ouvintes.length - 1; i >= 0; i--) if (ouvintes[i].nome === d.method) { ouvintes.splice(i, 1)[0].f(d.params); }
    };
    await cdp("Page.enable");
    await cdp("Runtime.enable");
    UA_PC = (await cdp("Browser.getVersion")).userAgent.replace("HeadlessChrome", "Chrome");
    dizer("Edge: " + (await cdp("Browser.getVersion")).product + " | sitio en " + ORIGEM);
    const erros = [];
    ouvintesPermanentes(erros);

    // ===================== PC 1360x768 =====================
    dizer("\nPC 1360x768");
    await tela("pc");
    await abrir(ORIGEM);
    await js("localStorage.clear()");
    await abrir(ORIGEM);
    conferir(await js("document.title") === "Preguntas Bíblicas | Sabiduría y Conocimiento", "título del inicio: " + await js("document.title"));
    conferir(await js("document.documentElement.lang") === "es", "lang es");
    conferir(/^[a-záéíóúñ]+, \d{1,2} de [a-z]+ de \d{4} - \d{1,2}:\d\d/.test(await js(texto("#data-hora"))), "barra de fecha y hora en español: " + await js(texto("#data-hora")));
    conferir((await js(texto(".edicao"))) === EDICAO, "arriba: " + await js(texto(".edicao")));
    conferir(await js("document.querySelector('.banner-arc').getAttribute('href')") === "https://www.biblialivre.app.br/quiz-biblico/", "banner morado lleva a la versión en portugués");
    conferir(await js("document.querySelectorAll('.modos .modo').length") === 4, "4 modos: General, AT, NT, Por libro");
    conferir(await js(BOTOES_APPS) === BOTOES_ESPERADO && await js(texto("#t-baixar")) === TITULO_BAIXAR, "Inicio: 3 botones de descarga: " + await js(BOTOES_APPS));
    conferir(!(await js(visivel("#telaLivros"))), "con JS la lista de libros solo abre en 'Por libro'");
    await captura("inicio-pc");
    await clicar('a[href="#livros"]');
    conferir(await js("document.querySelectorAll('#telaLivros .livro').length") === 66, "Por libro: 66 libros");
    await rodada3Juan("pc", false);
    await clicar("#btnOutro");
    await espera(300);
    conferir(await js("location.pathname + location.hash") === "/preguntas-biblicas/index.html#livros" && await js(texto('.livro-feito[data-num="64"]')) === "✓ 5/6",
      "Elegir otro libro: vuelve a la lista con '✓ 5/6' en 3 Juan");
    // Geral
    await abrir(ORIGEM + "#quiz/geral");
    conferir(/^General · 1 de 1338$/.test(await js(texto("#indicador"))), "General: " + await js(texto("#indicador")));
    conferir(/^Libro: /.test(await js(texto("#livroDaPergunta"))), "General muestra el libro de la pregunta: " + await js(texto("#livroDaPergunta")));
    await responder(true);
    conferir(await js(texto("#placar")) === "Aciertos: 1 de 1", "General: marcador después de 1 correcta");
    // Pergunta com ref próprio (numeração RV1909): Jonás 2:1
    await abrir(ORIGEM + "jonas/preguntas-de-jonas.html?q=JON-005&dica=1#quiz");
    conferir(await js(texto("#dicaRef")) === "Jonás 2:1" && await js(texto("#textoDica")) === "Pista: lea Jonás 2:1" && (await js(texto("#dicaTexto"))).length > 20,
      "pregunta con 'ref' (JON-005): Pista usa " + await js(texto("#dicaRef")));
    // cores
    await abrir(ORIGEM);
    const seq = [];
    for (let i = 0; i < 4; i++) { await clicar("#btnCor"); seq.push(await js("document.documentElement.getAttribute('data-cor')")); }
    conferir(seq.join(",") === "azul,vinho,verde,padrao", "botón de color: " + seq.join(" → "));
    await clicar("#btnCor");
    conferir(await js("localStorage.getItem('arc1911-cor')") === "azul", "color guardado (misma clave de los sitios en portugués): azul");
    await abrir(ORIGEM + "acerca-de.html");
    conferir(await js("document.documentElement.getAttribute('data-cor')") === "azul", "el color sigue en otra página");
    await clicar("#btnCor"); await clicar("#btnCor"); await clicar("#btnCor");
    // Acerca de
    conferir(await js("document.querySelector('main a[href=\"https://github.com/RomuloCSR/preguntas-biblicas\"]').textContent") === "Abrir GitHub", "Acerca de: botón Abrir GitHub");
    conferir(!!(await js("document.querySelector('main a[href=\"https://github.com/RomuloCSR/preguntas-biblicas/issues\"]') && 1")), "Acerca de: errores solo por GitHub Issues");
    conferir(/Donativos voluntarios al ministerio por PayPal: rocosari@gmail\.com/.test(await js("document.body.textContent")), "Acerca de: línea de PayPal");
    conferir(!/PIX/.test(await js("document.body.textContent")), "Acerca de: sin PIX");
    conferir(await js(BOTOES_APPS) === BOTOES_ESPERADO && await js(texto("#t-baixar")) === TITULO_BAIXAR, "Acerca de: 3 botones de descarga: " + await js(BOTOES_APPS));
    // Compartir no PC: copia
    await js("window.__copiado=null; navigator.clipboard.writeText=function(t){window.__copiado=t;return Promise.resolve();}");
    await clicar(".js-indicar");
    const cop = await js("window.__copiado") || "";
    // Só as 3 páginas dos apps (antes do site) e o link do site; "releases" e PIX continuam proibidos
    const REPOS_APPS = ["Android (celular): https://github.com/RomuloCSR/preguntas-biblicas-celular-android-apk",
      "Windows (computadora): https://github.com/RomuloCSR/preguntas-biblicas-windows-app",
      "Linux (computadora): https://github.com/RomuloCSR/preguntas-biblicas-linux-app"];
    const links = cop.match(/https?:\/\/\S+/g) || [];
    const copSemApps = REPOS_APPS.reduce((t, l) => t.split(l + "\n").join(""), cop);
    conferir(links.length === 4 && links[3] === SITE_URL && cop.includes("Descargue la app:\n" + REPOS_APPS.join("\n") + "\n")
      && cop.indexOf(REPOS_APPS[2]) < cop.indexOf(SITE_URL) && cop.includes("PayPal: rocosari@gmail.com")
      && !/apk|releases|github|PIX|Android|Windows|Linux/i.test(copSemApps),
      "Compartir (PC): las 3 páginas de las apps (antes del sitio), el enlace del sitio y el PayPal, sin 'releases' y sin PIX");
    conferir(/^¡Copiado!/.test(await js(texto("#aviso-copiado"))), "Compartir (PC): aviso '" + await js(texto("#aviso-copiado")) + "'");
    dizer("  texto de Compartir:\n    " + cop.split("\n").join("\n    "));
    await abrir(ORIGEM + "politica-de-privacidad.html");
    conferir(/No muestra anuncios/.test(await js("document.body.textContent")) && /rocosari@gmail\.com/.test(await js("document.body.textContent")), "Política de privacidad: sin anuncios, contacto");
    // 404
    await abrir(ORIGEM + "404.html");
    conferir(await js(texto("h1")) === "Página no encontrada" && await js("document.styleSheets.length>0 && document.styleSheets[0].cssRules.length>50"), "404: título y estilos cargados");
    // escuro
    await abrir(ORIGEM + "juan/preguntas-de-juan.html#quiz");
    await clicar("#btnTema");
    conferir(await js("document.documentElement.getAttribute('data-modo')") === "escuro" && await js("localStorage.getItem('arc1911-modo')") === "escuro", "modo oscuro encendido y guardado");
    await responder(false);
    await clicar("#btnTema");
    conferir(await js("document.documentElement.getAttribute('data-modo')") === "claro", "vuelve al modo claro");

    // ===================== Celular 412x915 =====================
    dizer(`\nCelular ${CEL.w}x${CEL.h}`);
    await tela("celular");
    await abrir(ORIGEM);
    await js("localStorage.clear()");
    await abrir(ORIGEM);
    conferir(await js("innerWidth") === CEL.w, "ancho de la pantalla: " + await js("innerWidth") + " px");
    conferir(await js("document.documentElement.scrollWidth <= innerWidth"), "sin desplazamiento lateral");
    await captura("inicio-celular");
    await js("document.getElementById('t-baixar').scrollIntoView({block: 'center'})");
    await espera(200);
    conferir(await js(visivel(".baixar-apps")), "celular: sección de descarga visible");
    await captura("descarga-celular");
    await js("scrollTo(0, 0)");
    await rodada3Juan("celular", true);
    await abrir(ORIGEM + "acerca-de.html");
    conferir(await js("document.documentElement.scrollWidth <= innerWidth"), "Acerca de en el celular sin desplazamiento lateral");
    await captura("acerca-de-celular");
    await js("window.__enviado=null; Object.defineProperty(navigator,'share',{configurable:true,value:function(d){window.__enviado=d;return Promise.resolve();}})");
    await clicar(".js-indicar");
    const env = await js("window.__enviado") || {};
    conferir(env.title === "Preguntas Bíblicas" && (env.text || "").includes(SITE_URL),
      "Compartir (celular): abrió el compartir (navigator.share) con el enlace");
    await abrir(ORIGEM + "juan/preguntas-de-juan.html#quiz");
    await clicar("#btnTema");
    await responder(true);
    await clicar("#btnTema");
    conferir(await js("document.documentElement.scrollWidth <= innerWidth"), "pregunta en el celular sin desplazamiento lateral");

    // ===================== Sem JS =====================
    dizer("\nSin JavaScript (PC)");
    await tela("pc");
    await cdp("Emulation.setScriptExecutionDisabled", { value: true });
    await abrir(ORIGEM);
    conferir(await js(visivel("#telaLivros")) && await js("document.querySelectorAll('#telaLivros .livro').length") === 66, "sin JS: los 66 libros aparecen como enlaces");
    await cdp("Emulation.setScriptExecutionDisabled", { value: false });

    dizer("\nErrores de JavaScript en la página: " + erros.length + (erros.length ? " " + erros.join(" | ") : ""));
    if (erros.length) falhas++;
  } finally {
    try { ws && ws.close(); } catch (e) { /* */ }
    edge.kill();
    servidor.close();
    await espera(500);
    try { fs.rmSync(perfil, { recursive: true, force: true }); } catch (e) { /* o Edge pode segurar a pasta */ }
  }
  dizer("\nRESULTADO: " + (falhas ? `FALHOU (${falhas})` : "PASSOU"));
  fs.writeFileSync(path.join(RAIZ, "_docs", "teste-navegador.txt"), log.join("\n") + "\n", "utf8");
  process.exit(falhas ? 1 : 0);
}

function ouvintesPermanentes(erros) {
  const f = ws.onmessage;
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.method === "Runtime.exceptionThrown") erros.push(d.params.exceptionDetails.exception ? d.params.exceptionDetails.exception.description.split("\n")[0] : d.params.exceptionDetails.text);
    f(m);
  };
}

main().catch((e) => { dizer("ERRO: " + e.stack); fs.writeFileSync(path.join(RAIZ, "_docs", "teste-navegador.txt"), log.join("\n") + "\n", "utf8"); process.exit(2); });
