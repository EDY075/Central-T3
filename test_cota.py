"""Verifica a cota sem consultar serviços ou abrir a interface."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from central import exibir, ler_cota


class TestCota(unittest.TestCase):
    def setUp(self):
        self.agora = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
        self.janelas = {
            chave: {
                "usedPercent": 0,
                "observedAt": self.agora.isoformat(),
                "resetsAt": (self.agora + timedelta(hours=1)).isoformat(),
            }
            for chave in ("5h", "week")
        }
        self.provedor = {"windows": self.janelas}
        self.info = {
            "providers": {"codex": self.provedor},
            "criticalThreshold": 80,
            "stopAt": 95,
        }

    def test_alerta_pelo_maior_consumo(self):
        for horas, semana, aviso in (
            (0, 79.9, "Cota abaixo do alerta"),
            (80, 0, "Priorize tarefas diretas"),
            (10, 94.9, "Priorize tarefas diretas"),
            (80, 95, "Pause novas delegações"),
            (100, 0, "Pause novas delegações"),
        ):
            with self.subTest(horas=horas, semana=semana):
                self.janelas["5h"]["usedPercent"] = horas
                self.janelas["week"]["usedPercent"] = semana
                self.assertIn(aviso, ler_cota(self.info, self.agora))

    def test_percentual_invalido(self):
        for valor in (-1, 101, "NaN", "inf", "abc"):
            self.janelas["week"]["usedPercent"] = valor
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                ler_cota(self.info, self.agora)

    def test_idade_da_leitura_mais_antiga(self):
        janela = self.janelas["5h"]
        janela["observedAt"] = (self.agora - timedelta(seconds=1799)).isoformat()
        self.assertIn("Cota abaixo do alerta", ler_cota(self.info, self.agora))
        for idade in (1800, 1801, -1):
            janela["observedAt"] = (self.agora - timedelta(seconds=idade)).isoformat()
            with self.subTest(idade=idade), self.assertRaises(ValueError):
                ler_cota(self.info, self.agora)

    def test_renovacao_invalida_a_leitura(self):
        self.janelas["week"]["resetsAt"] = self.agora.isoformat()
        with self.assertRaises(ValueError):
            ler_cota(self.info, self.agora)

    def test_sinalizacao_de_indisponibilidade(self):
        for origem in (self.provedor, *self.janelas.values()):
            for sinal in ("missing", "stale", "reset"):
                with patch.dict(origem, {sinal: True}), self.assertRaises(ValueError):
                    ler_cota(self.info, self.agora)

    @patch("central.datetime", wraps=datetime)
    def test_exibir_descarta_dados_vencidos_ou_ausentes(self, relogio):
        relogio.now.return_value = self.agora
        self.assertEqual(exibir(self.info), ler_cota(self.info, self.agora))
        relogio.now.return_value = self.agora + timedelta(minutes=30)
        self.assertIn("ausente ou vencida", exibir(self.info))
        relogio.now.return_value = self.agora
        del self.janelas["week"]
        for dados in (None, {}, self.info):
            with self.subTest(dados=dados):
                self.assertIn("ausente ou vencida", exibir(dados))


if __name__ == "__main__":
    unittest.main()
