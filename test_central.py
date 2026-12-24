import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import tkinter as tk
from tkinter import ttk

import central as c


def filhos(pai):
    for item in pai.winfo_children():
        yield item
        yield from filhos(item)


def obter(pai, tipo):
    return next(w for w in filhos(pai) if isinstance(w, tipo))


def clicar(pai, nome):
    next(w for w in filhos(pai) if isinstance(w, ttk.Button) and w["text"] == nome).invoke()


class TestCentral(unittest.TestCase):
    def test_projeto(self):
        texto = c.montar("Retomar", " teste ", "privado/Projeto")
        self.assertTrue(texto.startswith("Projeto: Projeto\nRetomar — teste"))
        self.assertNotIn("privado", texto)
        self.assertIn(c.REGRAS, texto)

    def test_interface(self):
        with TemporaryDirectory() as pasta, patch.object(c, "ARQUIVO", Path(pasta)/"teste.json"), \
                patch.object(c, "consultar", return_value=None), \
                patch.object(c.filedialog, "askdirectory", return_value=pasta), \
                patch.object(c.messagebox, "askyesno", return_value=True), \
                patch.object(tk.Tk, "mainloop", self.exercitar):
            c.tela()

    def exercitar(self):
        r = tk._default_root
        try:
            with patch.object(r, "clipboard_clear"), patch.object(r, "clipboard_append") as copia:
                clicar(r, "Copiar pedido")
                copia.assert_not_called()
                with patch.object(c.subprocess, "Popen") as abrir:
                    clicar(r, "Projetos")
                    abrir.assert_called_once()
                    self.assertEqual(
                        abrir.call_args.args[0],
                        [c.sys.executable, "-I", "-X", "utf8", str(c.BASE / "painel.py")],
                    )
                    self.assertTrue((c.BASE / "painel.py").is_file())
                    self.assertEqual(abrir.call_args.kwargs["cwd"], c.BASE)
                clicar(r, "Tema escuro")
                clicar(r, "Escolher pasta")
                clicar(r, "+ Nova")
                j = obter(r, tk.Toplevel)
                obter(j, ttk.Entry).insert(0, "Exemplo")
                obter(j, tk.Text).insert("1.0", "Somente leitura")
                clicar(j, "Salvar rotina")
                clicar(r, "☆ Favoritar")
                obter(r, tk.Text).insert("1.0", "Objetivo")
                clicar(r, "Prévia (Ctrl+P)")
                j = obter(r, tk.Toplevel)
                esperado = obter(j, tk.Text).get("1.0", "end-1c")
                self.assertIn("Somente leitura", esperado)
                clicar(j, "Copiar pedido")
                copia.assert_called_once_with(esperado)
                dados = c.carregar()
                self.assertTrue(dados["escuro"])
                self.assertEqual(dados["favoritas"], ["Exemplo"])
                self.assertEqual(dados["historico"], [])
                self.assertEqual(len(dados["projetos"]), 1)
                clicar(r, "Histórico")
                j = obter(r, tk.Toplevel)
                obter(j, ttk.Checkbutton).invoke()
                j.destroy()
                for _ in range(31):
                    clicar(r, "Copiar pedido")
                self.assertEqual(len(c.carregar()["historico"]), 30)
                clicar(r, "Histórico")
                j = obter(r, tk.Toplevel)
                clicar(j, "Limpar histórico")
                self.assertEqual(c.carregar()["historico"], [])
                j.destroy()
                clicar(r, "Editar")
                clicar(obter(r, tk.Toplevel), "Excluir")
                self.assertFalse(c.carregar()["rotinas"])
                self.assertFalse(c.carregar()["favoritas"])
        finally:
            r.destroy()
