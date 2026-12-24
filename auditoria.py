"""Inventário somente leitura e histórico local da Central T3."""

import ctypes as ct
import hashlib
import json
import sqlite3
import sys
from contextlib import contextmanager
from ctypes import wintypes as wt
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent


def raiz_local():
    arquivo = BASE / "raiz.local.txt"
    if arquivo.is_file():
        root = Path(arquivo.read_text(encoding="utf-8-sig").strip())
        if not root.is_absolute() or root.drive.startswith("\\\\") or root.parent == root:
            raise ValueError("Escolha uma pasta de projetos local.")
        return root
    return BASE.parent


ROOT = raiz_local()
DB = BASE / "data/central.db"
if (BASE / "raiz.local.txt").is_file():
    DB = ROOT / "Central-T3/data/central.db"
MARKS = {
    ".git",
    "package.json",
    "README.md",
    "pyproject.toml",
    "requirements.txt",
    "index.html",
    "AGENTS.md",
    "docker-compose.yml",
    "go.mod",
    "Cargo.toml",
    "pubspec.yaml",
    "src",
    "composer.json",
    "pom.xml",
    "build.gradle",
    "manage.py",
}
STATES = ["A classificar", "Em andamento", "Aguardando", "Em revisão", "Entregue", "Pausado"]


class Blob(ct.Structure):
    _fields_ = [("size", wt.DWORD), ("ptr", ct.c_void_p)]


def proteger(raw, abrir=False):
    buf = ct.create_string_buffer(raw)
    src = Blob(len(raw), ct.addressof(buf))
    dest = Blob()
    fn = ct.windll.crypt32.CryptUnprotectData if abrir else ct.windll.crypt32.CryptProtectData
    if not fn(ct.byref(src), None, None, None, None, 1, ct.byref(dest)):
        raise OSError("Falha na proteção local")
    try:
        return ct.string_at(dest.ptr, dest.size)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(dest.ptr))


def hoje():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def regular(p):
    return not p.is_symlink() and not p.is_junction()


def texto(p, cap=1024 * 1024):
    if not regular(p) or not p.is_file():
        raise ValueError("Arquivo indireto ou inexistente")
    with p.open("rb") as f:
        raw = f.read(cap + 1)
    if len(raw) > cap:
        raise ValueError("Arquivo grande")
    return raw.decode("utf-8-sig")


@contextmanager
def conexao():
    if (
        not regular(ROOT)
        or not regular(DB.parent)
        or not regular(DB)
        or not regular(DB.parent.parent)
    ):
        raise ValueError("Destino inválido")
    DB.parent.mkdir(exist_ok=True, parents=True)
    con = sqlite3.connect(DB, timeout=8)
    con.row_factory = sqlite3.Row
    try:
        with con:
            con.executescript("""
            CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, ts TEXT, total INTEGER, warnings INTEGER, skipped INTEGER);
            CREATE TABLE IF NOT EXISTS checks(run INTEGER, name TEXT, summary TEXT, PRIMARY KEY(run,name));
            CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, name TEXT, ts TEXT, payload BLOB);
            CREATE INDEX IF NOT EXISTS by_project ON memory(name,id);
            """)
            yield con
    finally:
        con.close()


def identidade(p):
    st = p.stat(follow_symlinks=False)
    if not st.st_ino or not regular(p):
        raise OSError("Identidade da pasta indisponível")
    key = f"{p.name.casefold()}|{st.st_dev}|{st.st_ino}|{st.st_birthtime_ns}"
    return hashlib.sha256(key.encode()).hexdigest()


def resumo(r):
    try:
        item = json.loads(proteger(r["summary"], True))
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("name"), str)
            or not isinstance(item.get("alerts"), list)
        ):
            return None
        return item
    except (ValueError, OSError, TypeError):
        return None


def analisar(p):
    names = {f.name for f in p.iterdir() if regular(f)}
    if not names & MARKS:
        return None
    alerts = []
    kind = []
    if not any(s.lower().startswith("readme") for s in names):
        alerts.append("Sem README na raiz")
    if ".git" not in names:
        alerts.append("Sem Git na raiz")
    if ".env" in names and ".gitignore" not in names:
        alerts.append("Revisar .env e ausência de .gitignore na raiz")
    if "package.json" in names:
        kind.append("Node")
        if not names & {
            "package-lock.json",
            "pnpm-lock.yaml",
            "yarn.lock",
            "bun.lock",
            "bun.lockb",
            "npm-shrinkwrap.json",
        }:
            alerts.append("Sem arquivo de versões fixadas na raiz")
        try:
            doc = json.loads(texto(p / "package.json"))
            scripts = doc.get("scripts", {})
            if not isinstance(scripts, dict):
                raise TypeError()
            if not any(k == "test" or k.startswith("test:") for k in scripts):
                alerts.append("Sem script test ou test:* na raiz")
        except (ValueError, TypeError, OSError, AttributeError, RecursionError):
            alerts.append("Verificar leitura do package.json")
    for key, tag in [
        ("requirements.txt", "Python"),
        ("pyproject.toml", "Python"),
        ("go.mod", "Go"),
        ("Cargo.toml", "Rust"),
        ("index.html", "Web"),
        ("pubspec.yaml", "Dart"),
        ("pom.xml", "Java"),
        ("composer.json", "PHP"),
    ]:
        if key in names and tag not in kind:
            kind.append(tag)
    git = p / ".git"
    ref = ""
    if ".git" in names and git.is_dir():
        try:
            h = texto(git / "HEAD", 512).strip()
            if h.startswith("ref: refs/heads/"):
                ref = h[16:]
            elif len(h) in (40, 64) and all(c in "0123456789abcdefABCDEF" for c in h):
                ref = h[:9]
            else:
                alerts.append("Verificar HEAD do Git")
        except (ValueError, OSError):
            alerts.append("HEAD do Git indisponível")
    return {
        "kind": " · ".join(kind) or "Pasta de projeto",
        "git": ".git" in names,
        "ref": ref,
        "alerts": alerts,
    }


def auditar():
    if not ROOT.is_dir() or not regular(ROOT):
        raise OSError("Raiz indisponível")
    dados = {}
    skipped = 0
    for p in sorted(ROOT.iterdir(), key=lambda x: x.name.casefold()):
        if (
            p == BASE
            or p == DB.parent.parent
            or p.name.startswith((".", "_"))
            or p.name in {"Central-T3", "development-tools", "tasks", "examples"}
        ):
            continue
        try:
            if not regular(p) or not p.is_dir():
                continue
            item = analisar(p)
            if item:
                dados[identidade(p)] = dict(name=p.name, **item)
            else:
                skipped += 1
        except OSError:
            skipped += 1
    if not dados:
        raise ValueError("Inventário vazio. Mantida a última leitura.")
    with conexao() as con:
        con.execute("BEGIN IMMEDIATE")
        anterior = con.execute("SELECT max(id) FROM runs").fetchone()[0]
        old = {
            r["name"]: resumo(r)
            for r in con.execute("SELECT * FROM checks WHERE run=?", (anterior,))
        }
        count = sum(bool(i["alerts"]) for i in dados.values())
        ts = hoje()
        run = con.execute(
            "INSERT INTO runs(ts,total,warnings,skipped) VALUES(?,?,?,?)",
            (ts, len(dados), count, skipped),
        ).lastrowid
        con.executemany(
            "INSERT INTO checks VALUES(?,?,?)",
            [
                (run, n, proteger(json.dumps(d, ensure_ascii=False).encode()))
                for n, d in dados.items()
            ],
        )
    return {
        "data": ts,
        "projetos": len(dados),
        "com_alertas": count,
        "sem_marcador_ou_inacessiveis": skipped,
        "novos": len(dados.keys() - old.keys()),
        "ausentes": len(old.keys() - dados.keys()),
        "alterados": sum(dados[n] != old[n] for n in dados.keys() & old.keys()),
    }


def validar_registro(d):
    if (
        not isinstance(d, dict)
        or type(d.get("revision")) is not int
        or not all(
            isinstance(d.get(k), str) for k in ("id", "cliente", "status", "proximo", "nota")
        )
    ):
        raise ValueError("Registro inválido")
    registro = {k: d[k].strip() for k in ("cliente", "status", "proximo", "nota")}
    if registro["status"] not in STATES or any(
        len(v) > n for v, n in zip(registro.values(), [120, 40, 400, 4000])
    ):
        raise ValueError("Registro inválido")
    return registro


def salvar(d):
    registro = validar_registro(d)
    name = d["id"]
    with conexao() as con:
        con.execute("BEGIN IMMEDIATE")
        info = con.execute(
            "SELECT summary FROM checks WHERE name=? AND run=(SELECT MAX(id) FROM runs)", (name,)
        ).fetchone()
        if not info:
            raise ValueError("Projeto desconhecido")
        resumo_atual = resumo(info)
        if not resumo_atual:
            raise ValueError("Leitura indisponível. Execute uma nova auditoria.")
        pasta = resumo_atual["name"]
        if Path(pasta).name != pasta or identidade(ROOT / pasta) != name:
            raise ValueError("A pasta mudou. Execute a auditoria antes de salvar.")
        registro["pasta"] = pasta
        atual = con.execute(
            "SELECT coalesce(max(id),0) FROM memory WHERE name=?", (name,)
        ).fetchone()[0]
        if atual != d.get("revision"):
            raise ValueError("Outra janela atualizou o projeto. Copie seu rascunho e recarregue.")
        raw = proteger(json.dumps(registro, ensure_ascii=False).encode())
        con.execute("INSERT INTO memory(name,ts,payload) VALUES(?,?,?)", (name, hoje(), raw))


def listar():
    with conexao() as con:
        con.execute("BEGIN")
        runs = [dict(r) for r in con.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 12")]
        rows = {}
        for r in con.execute(
            "SELECT name,summary,run FROM checks WHERE run IN (SELECT id FROM runs ORDER BY id DESC LIMIT 2) ORDER BY run DESC"
        ):
            n = r["name"]
            item = resumo(r)
            if r["run"] == runs[0]["id"]:
                if item is None:
                    item = {
                        "name": "Registro indisponível",
                        "kind": "Leitura protegida",
                        "git": False,
                        "ref": "",
                        "alerts": ["Execute uma nova auditoria."],
                        "unreadable": True,
                    }
                rows[n] = dict(id=n, history=[], revision=0, **item)
            elif n in rows and item:
                rows[n]["anterior"] = item["alerts"]
        for r in con.execute("SELECT * FROM memory ORDER BY id DESC"):
            row = rows.setdefault(
                r["name"],
                {
                    "id": r["name"],
                    "name": "Memória indisponível",
                    "kind": "Fora do inventário",
                    "git": False,
                    "ref": "",
                    "alerts": ["Ausente na última leitura"],
                    "history": [],
                    "revision": 0,
                    "missing": True,
                },
            )
            if len(row["history"]) >= 40:
                continue
            try:
                payload = json.loads(proteger(r["payload"], True))
                row["name"] = payload.pop("pasta")
                row["history"].append(dict(ts=r["ts"], **payload))
                row["revision"] = row["revision"] or r["id"]
            except (OSError, ValueError, TypeError, AttributeError, KeyError):
                row["unreadable"] = True
    return {
        "projects": sorted(
            rows.values(), key=lambda r: (r.get("missing", False), r["name"].casefold())
        ),
        "runs": runs,
        "states": STATES,
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["--audit"]:
        print(json.dumps(auditar(), ensure_ascii=False))
    else:
        raise SystemExit("Use --audit")
