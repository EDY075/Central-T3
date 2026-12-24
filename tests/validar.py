import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import painel

a = painel.a


def validar():
    assert a.auditar()["projetos"] == 46
    assert a.auditar()["alterados"] == 0
    proj = a.ROOT / "Teste 01"
    (proj / "package.json").write_text('{"scripts":[]}')
    assert a.auditar()["alterados"] == 1
    assert any("Verificar leitura do package.json" in p["alerts"] for p in a.listar()["projects"])
    (proj / "package.json").write_text('{"scripts":{"test":"nunca executar"}}')
    assert a.auditar()["alterados"] == 1
    n = {
        "id": a.identidade(proj),
        "cliente": "Exemplo",
        "status": "Em andamento",
        "nota": "privado-123",
        "proximo": "verificar",
        "revision": 0,
    }
    a.salvar(n)
    assert b"privado-123" not in a.DB.read_bytes()
    for invalid in [n, dict(n, id="../outro"), dict(n, revision=1, status="invalido")]:
        try:
            a.salvar(invalid)
            raise AssertionError("registro inválido aceito")
        except ValueError:
            pass
    a.salvar(dict(n, revision=1, nota="feito"))
    r = next(i for i in a.listar()["projects"] if i["id"] == n["id"])
    assert len(r["history"]) == 2 and r["history"][1]["nota"] == "privado-123"
    proj.rename(a.ROOT / "_fora")
    assert a.auditar()["ausentes"] == 1
    assert any(i.get("missing") for i in a.listar()["projects"])
    proj.mkdir()
    (proj / "README.md").write_text("novo")
    a.auditar()
    identicos = [i for i in a.listar()["projects"] if i["name"] == "Teste 01"]
    assert len(identicos) == 2 and not identicos[0]["history"] and identicos[1]["missing"]
    assert b"Teste 01" not in a.DB.read_bytes()
    with a.conexao() as con:
        con.execute(
            "UPDATE checks SET summary=? WHERE name=? AND run=(SELECT max(id) FROM runs)",
            (b"corrompido", identicos[0]["id"]),
        )
    assert any(i.get("unreadable") for i in a.listar()["projects"])
    a.auditar()
    assert not any(i.get("unreadable") for i in a.listar()["projects"])
    print("Histórico, proteção, concorrência, entradas e variações OK", flush=True)


with tempfile.TemporaryDirectory(dir=BASE / "tests") as tmp:
    a.ROOT = Path(tmp)
    a.DB = a.ROOT / "Central-T3/data/central.db"
    a.DB.parent.mkdir(parents=True)
    for i in range(46):
        d = a.ROOT / (f"Teste {i:02}" if i else "A" + "longo" * 22)
        d.mkdir()
        (d / "package.json").write_text("{}")
    validar()
    if "--ui" in sys.argv:
        painel.rotinas.consultar = lambda: None
        painel.webbrowser.open = lambda url, **kwargs: print(url, flush=True)
        original = a.auditar

        def retirar():
            (a.ROOT / "Teste 03").rename(a.ROOT / "_arquivado")
            return original()

        a.auditar = retirar
        painel.servir(controlado=True)
