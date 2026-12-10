// Uso: npm i -D lighthouse@12 puppeteer-core@23 (fora do projeto) e BASE=http://localhost:8000 node scripts/lighthouse.mjs
// Ajuste executablePath para o Chrome da sua máquina.
// Lighthouse (mobile, padrão do Lighthouse) na build de produção, com a sessão do casal demo.
import fs from "node:fs";
import lighthouse from "lighthouse";
import puppeteer from "puppeteer-core";

const BASE = process.env.BASE || "http://localhost:8020";
const SENHA = process.env.DEMO_SENHA || "demo12345";
const browser = await puppeteer.launch({
  executablePath: "C:/Program Files/Google/Chrome/Application/chrome.exe",
  headless: "new",
  args: ["--no-first-run"],
});
const porta = Number(new URL(browser.wsEndpoint()).port);
const resultados = [];

async function medir(caminho, nome) {
  const r = await lighthouse(`${BASE}${caminho}`, { port: porta, output: ["html", "json"], disableStorageReset: true, logLevel: "error" });
  const c = r.lhr.categories;
  const a = r.lhr.audits;
  const linha = {
    pagina: nome,
    performance: Math.round(c.performance.score * 100),
    acessibilidade: Math.round(c.accessibility.score * 100),
    boas_praticas: Math.round(c["best-practices"].score * 100),
    seo: Math.round(c.seo.score * 100),
    lcp_ms: Math.round(a["largest-contentful-paint"].numericValue),
    tbt_ms: Math.round(a["total-blocking-time"].numericValue),
    cls: Number(a["cumulative-layout-shift"].numericValue.toFixed(3)),
    falhas_a11y: Object.values(a).filter((x) => x.score === 0 && r.lhr.categories.accessibility.auditRefs.some((ref) => ref.id === x.id)).map((x) => x.id),
  };
  resultados.push(linha);
  fs.writeFileSync(`relatorio-${nome}.html`, r.report[0]); fs.writeFileSync(`lhr-${nome}.json`, r.report[1]);
}

await medir("/login", "login");
const pagina = await browser.newPage();
await pagina.goto(`${BASE}/login`);
await pagina.evaluate(async (senha) => {
  const corpo = new URLSearchParams({ username: "eduardo@demo.dev", password: senha });
  const r = await fetch("/api/auth/login", { method: "POST", body: corpo });
  localStorage.setItem("token", (await r.json()).access_token);
}, SENHA);
await pagina.close();
for (const [caminho, nome] of [["/", "visao-geral"], ["/transacoes", "transacoes"], ["/pergunte", "assistente"], ["/importar", "importar"]]) {
  await medir(caminho, nome);
}
await browser.close();
fs.writeFileSync("resultado.json", JSON.stringify(resultados, null, 2));
console.table(resultados.map(({ falhas_a11y, ...r }) => r));
for (const r of resultados) if (r.falhas_a11y.length) console.log(r.pagina, "a11y:", r.falhas_a11y.join(", "));
