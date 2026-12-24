// Gera capturas em um navegador isolado usando apenas os dados de demonstração.
const { chromium } = require(process.env.PWLIB || "playwright");
const path = require("node:path");
const cp = require("node:child_process");
const assert = require("node:assert/strict");
const root = path.join(__dirname, "..");
const out = path.join(root, "vitrine");
const script = [
  "import sys",
  "sys.path.insert(0,sys.argv[1])",
  "import painel",
  "def negar(*args,**kwargs): raise AssertionError('Operação real no modo demonstrativo')",
  "painel.a.conexao=painel.a.auditar=painel.a.salvar=painel.rotinas.consultar=negar",
  "painel.webbrowser.open=lambda url,**kwargs: print(url,flush=True)",
  "painel.servir(demo=True,controlado=True)",
].join("\n");
const child = cp.spawn("python", ["-I", "-X", "utf8", "-c", script, root], {
  stdio: ["pipe", "pipe", "inherit"],
});
let browser;
(async () => {
  let data = "";
  for await (const chunk of child.stdout) {
    data += chunk;
    if (data.includes("\n")) break;
  }
  const url = data.trim();
  assert(url.startsWith("http://127.0.0.1:"));
  const u = new URL(url);
  const res = await fetch(u.origin + "/t3", {
    method: "POST",
    headers: { Origin: u.origin, "X-Central": u.hash.slice(1), "Content-Type": "application/json" },
    body: "{}",
  });
  assert.equal(res.status, 403);
  browser = await chromium.launch({ executablePath: process.env.HEADLESS, headless: true });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 960 },
    deviceScaleFactor: 1.5,
    locale: "pt-BR",
  });
  page.setDefaultTimeout(6000);
  await page.goto(url);
  await page.waitForSelector("#demo");
  await page.waitForFunction(() => document.querySelector("#usage").textContent.includes("simulado"));
  assert.equal(await page.textContent("#name"), "Aurora Agenda");
  assert.equal(await page.locator("#list button").count(), 8);
  const snap = async (name) =>
    page.screenshot({ path: path.join(out, name + ".png"), animations: "disabled" });
  await snap("painel");
  await page.getByRole("button", { name: /Com alertas/ }).click();
  assert.equal(await page.locator("#list button").count(), 2);
  assert.equal(await page.textContent("#name"), "Bosque Café");
  await snap("alertas");
  await page.getByRole("button", { name: /No inventário/ }).click();
  await page.locator("#list button").first().click();
  await page.locator("#historyTitle").click();
  await page.locator("#project").evaluate((el) => el.scrollIntoView());
  await page.locator("#historyTitle").evaluate((el) => el.blur());
  await page.setViewportSize({ width: 1440, height: 1010 });
  await snap("memoria");
  await page.fill("#nota", "Exemplo de edição temporária");
  await page.click("#save");
  await page.waitForFunction(() =>
    document.querySelector("#msg").textContent.includes("Registro salvo"),
  );
  await page.click("#check");
  await page.waitForFunction(() => document.querySelector("#msg").textContent.includes("concluída"));
  assert.equal(await page.inputValue("#nota"), "Exemplo de edição temporária");
  console.log("Demonstração isolada, 3 capturas, filtros, histórico e edição OK");
})()
  .catch((e) => {
    console.error(e.message.replace(/#\S{30,}/g, "[omitido]").slice(0, 280));
    process.exitCode = 1;
  })
  .finally(async () => {
    if (browser) await browser.close();
    child.stdin.end();
  });
