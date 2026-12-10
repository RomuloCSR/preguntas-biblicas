// Teste real no Microsoft Edge (headless), sem dependências: Node 22 + Chrome DevTools Protocol.
// Sobe um servidor só local (127.0.0.1) com a pasta site/, abre o Edge e joga de verdade:
// 1 rodada de 3 John até o placar final, dica, certo/errado, cores, modo escuro, Share (PC e celular).
// Capturas: _docs/capturas/<tela>-pc.png (1360x768) e <tela>-celular.png (390x844).
// Uso (Windows):  node scripts\teste_navegador.js      Saída: _docs/teste-navegador.txt
"use strict";
const http = require("http");
const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawn } = require("child_process");

const RAIZ = path.dirname(__dirname);
const SITE = path.join(RAIZ, "site");
const OUT = path.join(RAIZ, "_docs", "capturas");
const PORTA = 8765, DEPURA = 9333;
const ORIGEM = `http://127.0.0.1:${PORTA}/bible-quiz/`;
const EDGE = path.join(process.env["ProgramFiles(x86)"] || "C:\\Program Files (x86)", "Microsoft", "Edge", "Application", "msedge.exe");
const UA_CEL = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36";
const TIPOS = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".xml": "application/xml" };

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
  dizer("  captura " + path.join(OUT, nome + ".png"));
}
async function tela(tipo) {
  if (tipo === "pc") {
    await cdp("Emulation.setDeviceMetricsOverride", { width: 1360, height: 768, deviceScaleFactor: 1, mobile: false });
    await cdp("Emulation.setTouchEmulationEnabled", { enabled: false });
    await cdp("Emulation.setUserAgentOverride", { userAgent: UA_PC });
  } else {
    await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
    await cdp("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
    await cdp("Emulation.setUserAgentOverride", { userAgent: UA_CEL });
  }
}
let UA_PC = "";
const visivel = (sel) => `(function(){var e=document.querySelector(${JSON.stringify(sel)});return !!e && !e.hidden && e.offsetParent!==null;})()`;
const texto = (sel) => `(function(){var e=document.querySelector(${JSON.stringify(sel)});return e?e.textContent:null;})()`;
// Botões de download dos apps (início e About), iguais aos do Quiz Bíblico (dono, 07/12/2026)
const BOTOES_APPS = "Array.from(document.querySelectorAll('.baixar-apps a')).map(a => a.textContent + ' ' + a.href.split('/').pop()).join(' | ')";
const BOTOES_ESPERADO = "Android.apk file BibleQuiz.apk | Windows.zip file BibleQuiz-Windows.zip | Linux.tar.gz file BibleQuiz-Linux.tar.gz";
const clicar = (sel) => js(`document.querySelector(${JSON.stringify(sel)}).click()`).then(() => espera(200));
// clica numa resposta certa (true) ou errada (false) da pergunta da tela
const responder = (certa) => js(`(function(){var c=QuizTeste.certo(QuizTeste.atual());var b=[].slice.call(document.querySelectorAll('#opcoes .opcao'));
  var alvo=b.filter(function(x){return (parseInt(x.getAttribute('data-original'),10)===c)===${certa};})[0];alvo.click();return alvo.textContent;})()`).then(async (t) => { await espera(200); return t; });

// ---------- roteiro ----------
async function rodada3Joao(sufixo, capturar) {
  await abrir(ORIGEM + "3-john/3-john-quiz.html");
  if (capturar) await captura("livro-" + sufixo);
  conferir(await js(texto("h1")) === "3 John Quiz", "página do livro: h1 '3 John Quiz'");
  await clicar('a[href="#quiz"]');
  conferir(await js(visivel("#telaQuiz")), "Start: abriu a pergunta");
  conferir(await js(texto("#indicador")) === "3 John · 1 of 6", "indicador: " + await js(texto("#indicador")));
  conferir(await js("document.querySelectorAll('#opcoes .opcao').length") === 3, "3 respostas na tela");
  if (capturar) await captura("pergunta-" + sufixo);
  // dica
  const dica = await js(texto("#textoDica"));
  conferir(/^Hint: read 3 John 1:\d+$/.test(dica), "botão da dica: " + dica);
  await clicar("#btnDica");
  conferir(await js(visivel("#caixaDica")) && (await js(texto("#dicaTexto"))).length > 20, "dica aberta mostra o versículo: " + await js(texto("#dicaRef")) + " " + await js(texto("#dicaTexto")));
  conferir(await js("document.querySelectorAll('#caixaDica a, #resultado a').length") === 0, "sem link 'ler o capítulo' (nenhum link externo)");
  if (capturar) await captura("dica-" + sufixo);
  // errada
  await responder(false);
  conferir(await js("document.querySelectorAll('#opcoes .errada').length===1 && document.querySelectorAll('#opcoes .certa').length===1"), "errada: marcou a errada (vermelho) e a certa (verde)");
  conferir(/^✗ Not this time/.test(await js(texto("#veredito"))), "veredito: " + await js(texto("#veredito")));
  conferir(await js(texto("#respTexto")) !== "" && await js(texto("#respAprendizado")) !== "", "versículo e lesson depois de responder: " + await js(texto("#respAprendizado")));
  conferir(await js(texto("#placar")) === "Correct: 0 of 1", "placar: " + await js(texto("#placar")));
  const cores = await js(`[getComputedStyle(document.querySelector('#opcoes .certa')).backgroundColor, getComputedStyle(document.querySelector('#opcoes .errada')).backgroundColor].join(' / ')`);
  dizer("  cores certa / errada: " + cores);
  if (capturar) await captura("resposta-" + sufixo);
  // 5 certas
  for (let i = 2; i <= 6; i++) {
    await clicar("#btnProxima");
    await responder(true);
    if (i === 2) conferir(/^✓ Very good/.test(await js(texto("#veredito"))), "certa: " + await js(texto("#veredito")));
  }
  conferir(/See the result/.test(await js(texto("#btnProxima"))), "última pergunta: botão 'See the result'");
  await clicar("#btnProxima");
  conferir(await js(visivel("#telaFim")), "placar final aberto");
  conferir(await js(texto("#fimFrase")) === "3 John: you got 5 of 6 right.", "placar final: " + await js(texto("#fimFrase")));
  dizer("  próximo desafio: " + await js(texto("#fimDesafio")) + " | botão: " + await js(texto("#btnDesafio")));
  conferir(/^Next challenge: how about /.test(await js(texto("#fimDesafio"))), "próximo desafio sugerido");
  conferir(await js("localStorage.getItem('bible-quiz-done-v1')") === '{"64":5}', "progresso no localStorage: " + await js("localStorage.getItem('bible-quiz-done-v1')"));
  if (capturar) await captura("placar-" + sufixo);
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  for (const f of fs.readdirSync(OUT)) if (f.endsWith(".png")) fs.unlinkSync(path.join(OUT, f));
  await new Promise((r) => servidor.listen(PORTA, "127.0.0.1", r));
  const perfil = fs.mkdtempSync(path.join(os.tmpdir(), "bible-quiz-edge-"));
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
    dizer("Edge: " + (await cdp("Browser.getVersion")).product + " | site em " + ORIGEM);
    const erros = [];
    ouvintesPermanentes(erros);

    // ===================== PC 1360x768 =====================
    dizer("\nPC 1360x768");
    await tela("pc");
    await abrir(ORIGEM);
    await js("localStorage.clear()");
    await abrir(ORIGEM);
    conferir(await js("document.title") === "Bible Quiz | Wisdom and Knowledge", "título do início: " + await js("document.title"));
    conferir(await js("document.documentElement.lang") === "en-US", "lang en-US");
    conferir(/^[A-Z][a-z]+day, [A-Z][a-z]+ \d{1,2}, \d{4} - \d{1,2}:\d\d [AP]M$/.test(await js(texto("#data-hora"))), "barra de data e hora en-US: " + await js(texto("#data-hora")));
    conferir(await js("document.querySelector('.banner-arc').getAttribute('href')") === "https://www.biblialivre.app.br/quiz-biblico/", "banner roxo leva à versão em português");
    conferir(await js("document.querySelectorAll('.modos .modo').length") === 4, "4 modos: General, OT, NT, By book");
    conferir(await js(BOTOES_APPS) === BOTOES_ESPERADO && await js(texto("#t-baixar")) === "Download Bible Quiz for free", "Início: 3 botões de download: " + await js(BOTOES_APPS));
    conferir(!(await js(visivel("#telaLivros"))), "com JS a lista de livros só abre em 'By book'");
    await captura("inicio-pc");
    await clicar('a[href="#livros"]');
    conferir(await js("document.querySelectorAll('#telaLivros .livro').length") === 66, "By book: 66 livros");
    await rodada3Joao("pc", true);
    await clicar("#btnOutro");
    await espera(300);
    conferir(await js("location.pathname + location.hash") === "/bible-quiz/index.html#livros" && await js(texto('.livro-feito[data-num="64"]')) === "✓ 5/6",
      "Choose another book: volta à lista com '✓ 5/6' em 3 John");
    // Geral
    await abrir(ORIGEM + "#quiz/geral");
    conferir(/^General · 1 of 1,338$/.test(await js(texto("#indicador"))), "General: " + await js(texto("#indicador")));
    conferir(/^Book: /.test(await js(texto("#livroDaPergunta"))), "General mostra o livro da pergunta: " + await js(texto("#livroDaPergunta")));
    await responder(true);
    conferir(await js(texto("#placar")) === "Correct: 1 of 1", "General: placar depois de 1 certa");
    // cores
    const seq = [];
    for (let i = 0; i < 4; i++) { await clicar("#btnCor"); seq.push(await js("document.documentElement.getAttribute('data-cor')")); }
    conferir(seq.join(",") === "azul,vinho,verde,padrao", "botão de cor: " + seq.join(" → "));
    await clicar("#btnCor");
    conferir(await js("localStorage.getItem('arc1911-cor')") === "azul", "cor guardada (mesma chave dos sites em português): azul");
    await abrir(ORIGEM + "about.html");
    conferir(await js("document.documentElement.getAttribute('data-cor')") === "azul", "cor continua em outra página");
    await captura("cor-azul-pc");
    await clicar("#btnCor"); await clicar("#btnCor"); await clicar("#btnCor");
    // About
    conferir(await js("document.querySelector('main a[href=\"https://github.com/RomuloCSR\"]').textContent") === "Open GitHub", "About: botão Open GitHub");
    conferir(/Voluntary donations to the ministry via PayPal: rocosari@gmail\.com/.test(await js("document.body.textContent")), "About: linha do PayPal");
    conferir(!/PIX/.test(await js("document.body.textContent")), "About: sem PIX");
    conferir(await js(BOTOES_APPS) === BOTOES_ESPERADO && await js(texto("#t-baixar")) === "Download Bible Quiz for free", "About: 3 botões de download: " + await js(BOTOES_APPS));
    await captura("sobre-pc");
    // Share no PC: copia
    await js("window.__copiado=null; navigator.clipboard.writeText=function(t){window.__copiado=t;return Promise.resolve();}");
    await clicar(".js-indicar");
    const cop = await js("window.__copiado") || "";
    // Só as 3 páginas dos apps são permitidas no texto (dono, 07/12/2026); "releases" e PIX continuam proibidos
    const REPOS_APPS = ["Android (phone): https://github.com/RomuloCSR/bible-quiz-android-app-apk",
      "Windows (computer): https://github.com/RomuloCSR/bible-quiz-windows-app",
      "Linux (computer): https://github.com/RomuloCSR/bible-quiz-linux-app"];
    const copSemApps = REPOS_APPS.reduce((t, l) => t.split(l + "\n").join(""), cop);
    conferir(cop.includes("https://www.biblialivre.app.br/bible-quiz/") && cop.includes("PayPal: rocosari@gmail.com")
      && REPOS_APPS.every(l => cop.includes(l + "\n")) && cop.indexOf(REPOS_APPS[2]) < cop.indexOf("https://www.biblialivre.app.br/bible-quiz/")
      && !/apk|releases|PIX/i.test(copSemApps),
      "Share (PC): copiou texto com os 3 apps (antes do site), o link do site e o PayPal, sem 'releases' e sem PIX");
    conferir(/^Copied!/.test(await js(texto("#aviso-copiado"))), "Share (PC): aviso '" + await js(texto("#aviso-copiado")) + "'");
    dizer("  texto do Share:\n    " + cop.split("\n").join("\n    "));
    await abrir(ORIGEM + "privacy-policy.html");
    conferir(/no ads/.test(await js("document.body.textContent")) && /rocosari@gmail\.com/.test(await js("document.body.textContent")), "Privacy Policy: sem anúncios, contato");
    await captura("politica-pc");
    // escuro
    await abrir(ORIGEM + "john/john-quiz.html#quiz");
    await clicar("#btnTema");
    conferir(await js("document.documentElement.getAttribute('data-modo')") === "escuro" && await js("localStorage.getItem('arc1911-modo')") === "escuro", "modo escuro ligado e guardado");
    await responder(false);
    await captura("escuro-pc");
    await clicar("#btnTema");
    conferir(await js("document.documentElement.getAttribute('data-modo')") === "claro", "volta ao modo claro");

    // ===================== Celular 390x844 =====================
    dizer("\nCelular 390x844");
    await tela("celular");
    await abrir(ORIGEM);
    await js("localStorage.clear()");
    await abrir(ORIGEM);
    conferir(await js("innerWidth") === 390, "largura da tela: " + await js("innerWidth") + " px");
    conferir(await js("document.documentElement.scrollWidth <= innerWidth"), "sem rolagem para o lado");
    await captura("inicio-celular");
    await rodada3Joao("celular", true);
    await abrir(ORIGEM + "about.html");
    await captura("sobre-celular");
    await js("window.__enviado=null; Object.defineProperty(navigator,'share',{configurable:true,value:function(d){window.__enviado=d;return Promise.resolve();}})");
    await clicar(".js-indicar");
    const env = await js("window.__enviado") || {};
    conferir(env.title === "Bible Quiz" && (env.text || "").includes("https://www.biblialivre.app.br/bible-quiz/"),
      "Share (celular): abriu o compartilhar (navigator.share) com o link");
    await abrir(ORIGEM + "john/john-quiz.html#quiz");
    await clicar("#btnTema");
    await responder(true);
    await captura("escuro-celular");
    await clicar("#btnTema");
    conferir(await js("document.documentElement.scrollWidth <= innerWidth"), "pergunta no celular sem rolagem para o lado");

    // ===================== Sem JS =====================
    dizer("\nSem JavaScript (PC)");
    await tela("pc");
    await cdp("Emulation.setScriptExecutionDisabled", { value: true });
    await abrir(ORIGEM);
    conferir(await js(visivel("#telaLivros")) && await js("document.querySelectorAll('#telaLivros .livro').length") === 66, "sem JS: os 66 livros aparecem como links");
    await cdp("Emulation.setScriptExecutionDisabled", { value: false });

    dizer("\nErros de JavaScript na página: " + erros.length + (erros.length ? " " + erros.join(" | ") : ""));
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
