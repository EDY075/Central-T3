const { chromium } = require(process.env.PWLIB || "playwright");
const path = require("node:path"),
  fs = require("node:fs"),
  cp = require("node:child_process");
const assert = require("node:assert/strict");
const dir = __dirname;
const matrix = JSON.parse(fs.readFileSync(path.join(dir, "viewports.json"), "utf8")).viewports;
const child = cp.spawn("python", ["-I", "-X", "utf8", path.join(dir, "validar.py"), "--ui"], {
  stdio: ["pipe", "pipe", "inherit"],
});
let browser;
(async () => {
  let data = "";
  for await (const chunk of child.stdout) {
    data += chunk;
    if (data.includes("http://")) break;
  }
  const url = data.trim().split("\n").at(-1).trim();
  assert(url.startsWith("http://127.0.0.1:"));
  const u = new URL(url);
  assert.equal((await fetch(u.origin + "/dados", { method: "POST" })).status, 403);
  assert.equal(
    (
      await fetch(u.origin + "/dados", {
        method: "POST",
        headers: {
          Origin: "https://invalid.example",
          "X-Central": u.hash.slice(1),
          "Content-Type": "application/json",
        },
        body: "{}",
      })
    ).status,
    403,
  );
  browser = await chromium.launch({ executablePath: process.env.HEADLESS, headless: true });
  const page = await browser.newPage();
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(url);
  await page.waitForSelector("#list button");
  const cases = [
    ...matrix,
    { width: 849, height: 790 },
    { width: 850, height: 790 },
    { width: 851, height: 790 },
    { width: 480, height: 780 },
    { width: 481, height: 780 },
    { width: 479, height: 780 },
    { width: 800, height: 360 },
    { width: 1102, height: 781 },
  ];
  let results = [];
  for (const size of cases) {
    const { width, height } = size;
    await page.setViewportSize({ width, height });
    for (const factor of [100, 200]) {
      await page.evaluate((z) => (document.documentElement.style.fontSize = z + "%"), factor);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      results.push({ width, height, factor, overflow });
      if (factor === 100 && [390, 1366].includes(width))
        await page.screenshot({ path: path.join(dir, "sintetico-" + width + ".png"), fullPage: true });
    }
  }
  console.log("Casos", results.length, "falhas", results.filter((x) => x.overflow > 1).length);
  fs.writeFileSync(path.join(dir, "matriz.json"), JSON.stringify(results, null, 2));
  await page.evaluate(() => (document.documentElement.style.fontSize = "100%"));
  await page.click("#archive");
  assert.equal(await page.locator("#list button").count(), 1);
  assert(await page.isDisabled("#cliente"));
  await page.click("#archive");
  assert.equal(await page.locator("#list button").count(), 46);
  await page.evaluate(() => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: () => new Promise((_, reject) => (window.failCopy = reject)) },
    });
  });
  await page.click("#copy");
  await page.locator("#list button").nth(1).click();
  await page.evaluate(() => window.failCopy(new Error("sem permissão")));
  assert.equal(await page.textContent("#feedback"), "");
  await page.fill("#search", "sem correspondencia");
  assert(await page.isVisible("#empty"));
  await page.fill("#search", "Teste 02");
  await page.fill("#cliente", "Empresa exemplo");
  await page.fill("#nota", "<b>Texto literal</b>");
  await page.selectOption("#status", { label: "Em andamento" });
  await page.fill("#proximo", "Testar registro");
  await page.click("#save");
  await page.waitForFunction(() =>
    document.querySelector("#msg").textContent.includes("Registro salvo"),
  );
  await page.reload();
  await page.waitForSelector("#list button");
  await page.fill("#search", "Empresa exemplo");
  assert.equal(await page.inputValue("#nota"), "<b>Texto literal</b>");
  await page.fill("#search", "Teste 03");
  await page.fill("#goal", "Rascunho isolado");
  await page.click("#check");
  await page.waitForFunction(() => document.querySelector("#msg").textContent.includes("concluída"));
  assert.equal(await page.textContent("#name"), "Teste 03");
  assert.equal(await page.inputValue("#goal"), "Rascunho isolado");
  assert(await page.isDisabled("#save"));
  assert(await page.isDisabled("#copy"));
  assert(await page.isDisabled("#nota"));
  await page.fill("#goal", "");
  await page.fill("#search", "Empresa exemplo");
  await page.click("#historyTitle");
  assert.equal(await page.locator("#history b").count(), 0);
  assert.equal(await page.locator("#history p").count(), 1);
  assert.deepEqual(errors, []);
  assert(!results.some((x) => x.overflow > 1));
  console.log("Acesso, busca, estado vazio, histórico persistente, escape, auditoria e matriz OK");
})()
  .catch((e) => {
    console.error(e.message.slice(0, 220));
    process.exitCode = 1;
  })
  .finally(async () => {
    if (browser) await browser.close();
    child.stdin.end();
  });
