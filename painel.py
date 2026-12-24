"""Interface da Central T3, disponível somente neste computador."""

import argparse
import http.server
import json
import os
import secrets
import sqlite3
import sys
import time
import webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import auditoria as a
import central as rotinas


def dados(repo=a):
    data = repo.listar()
    data.update(demo=repo is not a, raiz="Projetos de exemplo" if repo is not a else str(a.ROOT))
    data.update(modelos=rotinas.MODELOS, regras=rotinas.REGRAS)
    return data


def validade(info):
    from datetime import datetime, timedelta

    agora = datetime.now().astimezone()
    try:
        rotinas.ler_cota(info, agora)
        janelas = info["providers"]["codex"]["windows"]
        fim = min(
            min(
                datetime.fromisoformat(v["resetsAt"]),
                datetime.fromisoformat(v["observedAt"]) + timedelta(minutes=30),
            )
            for v in [janelas["5h"], janelas["week"]]
        )
        return max(1, int((fim - agora).total_seconds() * 1000))
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
        return 0


def servir(demo=False, controlado=False):
    repo = a
    if demo:
        from demo import Demonstracao

        repo = Demonstracao()
    chave = secrets.token_urlsafe(32)
    limites = {
        "/": ("index.html", "text/html"),
        "/ui.js": ("ui.js", "text/javascript"),
        "/ui.css": ("ui.css", "text/css"),
    }

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def resposta(self, status, content, tipo="application/json"):
            if not isinstance(content, bytes):
                content = json.dumps(content, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", tipo + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'; object-src 'none'",
            )
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.headers.get("Host") != host or self.path not in limites:
                return self.resposta(404, {})
            arq, tipo = limites[self.path]
            self.resposta(200, (BASE / arq).read_bytes(), tipo)

        def do_POST(self):
            if (
                self.headers.get("Host") != host
                or self.headers.get("Origin") != url
                or self.headers.get_content_type() != "application/json"
                or not secrets.compare_digest(
                    self.headers.get("X-Central", "").encode(), chave.encode()
                )
            ):
                return self.resposta(403, {})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 32000:
                    return self.resposta(413, {})
                d = json.loads(self.rfile.read(n))
                servidor.last = time.monotonic()
                if self.path == "/salvar":
                    repo.salvar(d)
                elif self.path == "/auditar":
                    repo.auditar()
                elif self.path == "/cota":
                    if demo:
                        return self.resposta(
                            200,
                            {
                                "cota": "Codex  ·  5 horas  32%   /   Semana  54%   ·   Uso simulado",
                                "validade": 0,
                            },
                        )
                    info = rotinas.consultar()
                    return self.resposta(
                        200, {"cota": rotinas.exibir(info), "validade": validade(info)}
                    )
                elif self.path == "/t3":
                    if demo:
                        return self.resposta(403, {"erro": "Demonstração isolada."})
                    if not rotinas.APP.is_file():
                        raise OSError()
                    import subprocess

                    env = dict(
                        os.environ,
                        T3CODE_LAN="false",
                        DO_NOT_TRACK="1",
                        T3CODE_TELEMETRY_ENABLED="false",
                    )
                    env.pop("T3CODE_HOME", None)
                    subprocess.Popen([str(rotinas.APP)], cwd=rotinas.APP.parent, env=env)
                    return self.resposta(200, {})
                elif self.path != "/dados":
                    return self.resposta(404, {})
                self.resposta(200, dados(repo))
            except (json.JSONDecodeError, UnicodeError):
                self.resposta(400, {"erro": "Mensagem inválida."})
            except ValueError as erro:
                self.resposta(409, {"erro": str(erro)[:130]})
            except (OSError, sqlite3.Error, TypeError, RecursionError, OverflowError):
                self.resposta(
                    500,
                    {
                        "erro": "Confira a pasta de dados e reabra a Central. O rascunho foi mantido."
                    },
                )

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as servidor:
        host = "127.0.0.1:" + str(servidor.server_port)
        url = "http://" + host
        servidor.timeout = 4
        servidor.last = time.monotonic()
        if controlado:
            import threading

            def encerrar():
                sys.stdin.readline()
                servidor.last = float("-inf")

            threading.Thread(target=encerrar, daemon=True).start()
            servidor.timeout = 0.15
        webbrowser.open(url + "/#" + chave, new=2)
        while time.monotonic() - servidor.last < 14400:
            servidor.handle_request()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Usar apenas exemplos temporários.")
    servir(parser.parse_args().demo)
