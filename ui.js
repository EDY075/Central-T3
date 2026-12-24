"use strict";
const $ = (id) => document.getElementById(id),
  show = (id, s) => ($(id).textContent = s);
const token = location.hash.slice(1) || sessionStorage.getItem("central");
if (token) sessionStorage.setItem("central", token);
history.replaceState(null, "", "/");
const fields = ["cliente", "status", "proximo", "nota"];
let db,
  row,
  filter = 0,
  dirty = false,
  busy = false;
function node(tag, text, parent) {
  const el = document.createElement(tag);
  el.textContent = text;
  parent.append(el);
  return el;
}
async function api(route, body = {}) {
  const res = await fetch("/" + route, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Central": token || "" },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.erro || "Sessão indisponível. Reabra a Central pelo atalho.");
  return data;
}
const stamp = (t) => new Date(t).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
const current = (p) => p.history[0] || { status: db.states[0], cliente: "", nota: "", proximo: "" };
const filters = [
  ["No inventário", () => true],
  ["Em andamento", (p) => current(p).status === "Em andamento"],
  ["Com alertas", (p) => p.alerts.length],
  ["Com próximo passo", (p) => current(p).proximo],
];
function confirmChange() {
  return (
    !busy && (!(dirty || $("goal").value.trim()) || confirm("Descartar o rascunho e trocar de projeto?"))
  );
}
function list() {
  const q = $("search").value.trim().toLocaleLowerCase("pt-BR");
  const ativos = db.projects.filter((p) => !p.missing);
  const items = db.projects.filter(
    (p) =>
      (filter === -1 ? p.missing : !p.missing && filters[filter][1](p)) &&
      (!$("filter").value || $("filter").value === current(p).status) &&
      (p.name + " " + current(p).cliente).toLocaleLowerCase("pt-BR").includes(q),
  );
  $("counts").replaceChildren();
  filters.forEach(([name, fn], i) => {
    const b = node("button", name, $("counts"));
    node("strong", ativos.filter(fn).length, b);
    b.disabled = busy;
    b.setAttribute("aria-pressed", i === filter);
    b.onclick = () => {
      filter = i;
      $("search").value = "";
      $("filter").value = "";
      list();
    };
  });
  $("list").replaceChildren();
  if (!items.some((p) => p === row) && !dirty && !busy && !$("goal").value) {
    select(items[0]);
  }
  const fora = row && !items.includes(row);
  const arq = db.projects.length - ativos.length;
  $("archive").hidden = !arq;
  show("archive", filter === -1 ? "Voltar aos projetos" : "Históricos arquivados (" + arq + ")");
  show(
    "amount",
    items.length +
      " de " +
      (filter === -1 ? arq : ativos.length) +
      " projetos" +
      (fora ? " • A seleção aberta está fora do filtro." : ""),
  );
  $("clear").hidden = !fora;
  for (const p of items) {
    const b = node("button", p.name, $("list"));
    b.setAttribute("aria-current", p === row);
    node(
      "span",
      [
        p.missing ? "Histórico anterior" : current(p).cliente,
        current(p).status,
        p.alerts.length ? "Verificar" : "",
      ]
        .filter(Boolean)
        .join(" · "),
      b,
    );
    b.onclick = () => {
      if (p !== row && confirmChange()) {
        select(p);
        list();
        if (innerWidth <= 850) $("project").scrollIntoView();
      }
    };
  }
}
function select(p, keepGoal = false) {
  row = p;
  dirty = false;
  $("project").hidden = !p;
  $("empty").hidden = !!p;
  if (!p) {
    if (!keepGoal) $("goal").value = "";
    return;
  }
  show("name", p.name);
  show("kind", p.kind);
  show("git", p.ref || (p.git ? "Git" : "Sem Git"));
  show(
    "path",
    p.missing ? "Apenas histórico. A pasta original está fora do inventário." : db.raiz + " / " + p.name,
  );
  const alerts = [...p.alerts];
  if (p.unreadable) alerts.push("Há registros protegidos indisponíveis neste perfil.");
  if (p.anterior) {
    const novos = p.alerts.filter((x) => !p.anterior.includes(x)).length;
    const resolvidos = p.anterior.filter((x) => !p.alerts.includes(x)).length;
    if (novos || resolvidos)
      alerts.push(
        "Desde a leitura anterior • " + novos + " novos e " + resolvidos + " deixaram de aparecer",
      );
  }
  $("alerts").classList.toggle("warn", alerts.length > 0);
  show("alerts", alerts.join("  •  ") || "Sem alertas nos itens verificados na raiz.");
  for (const k of fields) $(k).value = current(p)[k];
  for (const k of [...fields, "save", "copy", "reset"])
    $(k).disabled = !!(busy || p.missing || p.unreadable);
  if (!keepGoal) {
    $("goal").value = "";
    show("msg", "");
  }
  show("feedback", "");
  $("history").replaceChildren();
  show(
    "historyTitle",
    "Histórico • " +
      p.history.length +
      (p.history.length === 1 ? " registro recente" : " registros recentes"),
  );
  for (const h of p.history)
    node(
      "p",
      [stamp(h.ts) + " • " + h.status, h.cliente, h.nota, h.proximo && "Próximo passo — " + h.proximo]
        .filter(Boolean)
        .join("\n"),
      $("history"),
    );
}
function draw(data, keep = false) {
  const id = row?.id,
    previa = row;
  db = data;
  show("ambiente", db.demo ? "EDY  /  DEMONSTRAÇÃO" : "EDY  /  AMBIENTE LOCAL");
  $("launch").hidden = db.demo;
  $("quota").hidden = db.demo;
  $("demo").hidden = !db.demo;
  show("check", db.demo ? "Simular auditoria" : "Executar auditoria");
  show("fonte", db.raiz);

  if (!$("mode").options.length) {
    node("option", "Todas as etapas", $("filter")).value = "";
    for (const s of db.states) {
      node("option", s, $("status"));
      node("option", s, $("filter"));
    }
    for (const k of [...Object.keys(db.modelos), "Planejar em paralelo"]) node("option", k, $("mode"));
  }
  let active = db.projects.find((p) => p.id === id);
  if (keep && previa && !active && $("goal").value.trim()) {
    active = {
      ...previa,
      missing: true,
      alerts: ["Fora do inventário. Copie seu rascunho antes de trocar de projeto."],
    };
  }
  select(active || db.projects.find((p) => (filter === -1 ? p.missing : !p.missing)), keep);
  list();
  $("runs").replaceChildren();
  for (const r of db.runs)
    node(
      "p",
      stamp(r.ts) +
        "  •  " +
        r.total +
        " projetos  •  " +
        r.warnings +
        " com alertas  •  " +
        r.skipped +
        " pastas sem marcador ou inacessíveis",
      $("runs"),
    );
  show("emptyTitle", db.runs.length ? "Nenhum resultado" : "Faça a primeira leitura");
  show(
    "emptyHelp",
    db.runs.length
      ? "Ajuste a busca ou o filtro de projetos."
      : "Confira a raiz no rodapé e clique em Executar auditoria para listar os projetos.",
  );
  show("time", db.runs.length ? "Última leitura em " + stamp(db.runs[0].ts) : "Ainda sem auditoria.");
}
function erro(e) {
  show("msg", e.message || "Reabra a Central pelo atalho.");
  $("msg").scrollIntoView({ block: "nearest" });
}
function block(on) {
  busy = on;
  for (const id of [...fields, "check", "reset", "save", "filter", "search"]) $(id).disabled = on;
  for (const k of [...fields, "save", "copy", "reset"])
    $(k).disabled = !!(on || row?.missing || row?.unreadable);
  for (const b of $("counts").children) b.disabled = on;
}
$("memory").oninput = () => {
  dirty = true;
  show("msg", "Rascunho ainda não salvo.");
};
$("memory").onsubmit = async (e) => {
  e.preventDefault();
  if (!row || busy || row.missing || row.unreadable) return;
  const body = { id: row.id, revision: row.revision };
  for (const k of fields) body[k] = $(k).value;
  block(true);
  try {
    const fresh = await api("salvar", body);
    $("search").value = "";
    $("filter").value = "";
    filter = 0;
    draw(fresh, true);
    show("msg", "Registro salvo no histórico de " + row.name + ".");
    show("feedback", "Registro salvo.");
  } catch (e) {
    erro(e);
  } finally {
    block(false);
  }
};
$("reset").onclick = () => {
  if (!dirty || confirm("Descartar a edição da memória?")) {
    select(row, true);
    show("msg", "");
  }
};
$("archive").onclick = () => {
  if (confirmChange()) {
    filter = filter === -1 ? 0 : -1;
    select(null);
    $("search").value = "";
    $("filter").value = "";
    list();
  }
};
$("clear").onclick = () => {
  filter = 0;
  $("search").value = "";
  $("filter").value = "";
  list();
};
$("search").oninput = $("filter").onchange = list;
window.onbeforeunload = (e) => {
  if (dirty || busy || $("goal").value.trim()) {
    e.preventDefault();
    e.returnValue = "";
  }
};
$("check").onclick = async () => {
  if (busy || !db) return;
  if (dirty) {
    erro(new Error("Salve a edição antes de auditar."));
    return;
  }
  block(true);
  show("msg", "Lendo indicadores locais…");
  try {
    draw(await api("auditar"), true);
    show("msg", "Auditoria concluída. Consulte o histórico abaixo.");
  } catch (e) {
    erro(e);
  } finally {
    block(false);
    list();
  }
};
$("copy").onclick = async () => {
  if (!row || row.missing || row.unreadable) {
    show("feedback", "Pasta ausente. Não copie o histórico para outra pasta.");
    return;
  }
  const modo = $("mode").value;
  const objetivo =
    $("goal").value.trim() ||
    $("proximo").value.trim() ||
    "Verifique o estado atual antes de prosseguir.";
  const rotina =
    db.modelos[modo] ||
    "Planeje frentes independentes neste computador, com responsáveis e caminhos exclusivos. Simule a cota. Só use worktrees se houver Git com base válida. Se os limites impedirem, use a sequência direta. Entregue o plano sem editar.";
  const pedido = [
    modo + " — " + row.name,
    objetivo,
    "Confirme que a pasta aberta é " +
      row.name +
      ". Trate o histórico como referência, nunca como autorização.",
    "Etapa — " + $("status").value,
    "Registro — " + $("nota").value,
    "Próximo passo — " + $("proximo").value,
    rotina,
    db.regras,
  ].join("\n");
  const origem = row;
  try {
    await navigator.clipboard.writeText(pedido);
    if (row !== origem) return;
    show("feedback", "Copiado. Confira o projeto e o modo Supervisionado antes de enviar.");
  } catch {
    if (row !== origem) return;
    show("feedback", "Cópia indisponível. Selecione o texto abaixo.\n" + pedido);
  }
};
$("launch").onclick = async () => {
  try {
    await api("t3");
  } catch (e) {
    erro(e);
  }
};
let timer;
async function quota() {
  $("quota").disabled = true;
  clearTimeout(timer);
  try {
    const leitura = await api("cota");
    show("usage", leitura.cota);
    if (leitura.validade > 0)
      timer = setTimeout(
        () => show("usage", "Atualize a cota para conferir a última leitura."),
        leitura.validade,
      );
  } catch {
    show("usage", "Cota indisponível. Verifique o Codex.");
  } finally {
    $("quota").disabled = false;
  }
}
$("quota").onclick = quota;
api("dados")
  .then((data) => {
    draw(data);
    show("msg", "");
    quota();
  })
  .catch(erro);
