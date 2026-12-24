"""Cenário isolado para gravações, sem acesso à memória real."""

from datetime import datetime, timedelta
from threading import Lock

from auditoria import STATES, validar_registro

EXEMPLOS = [
    (
        "Aurora Agenda",
        "Studio Aurora",
        "Em andamento",
        "Node · Web",
        "Validar o reagendamento em telas pequenas.",
        "O calendário agora preserva o horário escolhido ao trocar de dia. Os testes de conflito passaram.",
        "",
    ),
    (
        "Bosque Café",
        "Café do Bosque",
        "Em revisão",
        "Web",
        "Revisar o cardápio de inverno.",
        "Fotos e descrições atualizadas.",
        "Sem README na raiz",
    ),
    (
        "Estação Norte",
        "Coletivo Norte",
        "Aguardando",
        "Python",
        "Confirmar as datas da exposição.",
        "A equipe recebeu a prévia da agenda.",
        "",
    ),
    (
        "Farol Pedidos",
        "Oficina Farol",
        "Em andamento",
        "Node",
        "Testar o filtro de entregas.",
        "O painel separa pedidos pendentes por data.",
        "Sem script test ou test:* na raiz",
    ),
    (
        "Jardim Escola",
        "Escola Jardim",
        "Entregue",
        "Web",
        "",
        "A página de oficinas foi entregue.",
        "",
    ),
    (
        "Lume Estoque",
        "Casa Lume",
        "Em andamento",
        "Python",
        "Conferir a importação de produtos.",
        "A planilha de exemplo passou na validação.",
        "",
    ),
    (
        "Maré Trilhas",
        "Maré Turismo",
        "Em revisão",
        "Dart",
        "Validar o mapa offline.",
        "Os roteiros estão disponíveis em modo avião.",
        "",
    ),
    (
        "Ponto de Leitura",
        "Biblioteca Estrela",
        "Pausado",
        "Web",
        "",
        "A próxima coleção aguarda curadoria.",
        "",
    ),
]


class Demonstracao:
    def __init__(self):
        self.lock = Lock()
        self.items = []
        self.runs = []
        for i, (nome, cliente, etapa, tipo, passo, resultado, alerta) in enumerate(EXEMPLOS):
            h = {
                "cliente": cliente,
                "status": etapa,
                "proximo": passo,
                "nota": resultado,
                "ts": self.tempo(i + 1),
            }
            hist = [h]
            if not i:
                hist.append(
                    dict(
                        h,
                        ts=self.tempo(4),
                        nota="Desenhamos o fluxo de reagendamento e os estados de conflito.",
                        proximo="Implementar a seleção de horários.",
                    )
                )
            self.items.append(
                {
                    "id": str(i),
                    "name": nome,
                    "kind": tipo,
                    "git": True,
                    "ref": "main",
                    "alerts": [alerta] if alerta else [],
                    "history": hist,
                    "revision": len(hist),
                }
            )
        self.auditar()

    @staticmethod
    def tempo(dias=0):
        return (datetime.now().astimezone() - timedelta(days=dias)).isoformat(timespec="seconds")

    def auditar(self):
        with self.lock:
            self.runs.insert(
                0,
                {
                    "ts": self.tempo(),
                    "total": len(self.items),
                    "warnings": sum(bool(i["alerts"]) for i in self.items),
                    "skipped": 0,
                },
            )
            del self.runs[12:]

    def salvar(self, d):
        reg = validar_registro(d)
        with self.lock:
            item = next((r for r in self.items if r["id"] == d["id"]), None)
            if not item or item["revision"] != d["revision"]:
                raise ValueError("Recarregue a demonstração antes de salvar.")
            item["revision"] += 1
            item["history"] = [dict(reg, ts=self.tempo()), *item["history"][:39]]

    def listar(self):
        with self.lock:
            return {
                "projects": [r.copy() for r in self.items],
                "runs": self.runs.copy(),
                "states": STATES,
            }
