"""Atalhos locais para a rotina de projetos."""
import json
import os
import subprocess
import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from textwrap import shorten
from tkinter import filedialog, messagebox, ttk

BASE = Path(__file__).resolve().parent
APP = Path(os.environ["LOCALAPPDATA"]) / "Programs/t3code/T3 Code (Beta).exe"
CODEX = Path.home() / ".codex"
ALETHE = CODEX / "skills/alethe/scripts/orchestrate.py"
CONFIG = Path.home() / ".t3/userdata/settings.json"
PYTHON = Path(sys.executable).with_name("python.exe")
MODELOS = {
    "Retomar": "Confira o estado atual do projeto, alterações locais e testes recentes. Resuma o que está pronto, o que falta e o próximo passo verificável. Se não houver histórico suficiente, explicite a lacuna. Apenas diagnóstico.",
    "Corrigir erro": "Reproduza o erro em ambiente de teste. Identifique a causa, faça a correção mínima e execute um teste de regressão. Informe como reproduzir e validar, com os resultados obtidos.",
    "Nova função": "Defina o critério de aceite, confirme como o projeto resolve casos semelhantes e implemente a menor mudança completa. Verifique a função e os fluxos afetados. Se houver interface, valide também no celular ou em viewport móvel.",
    "Revisar": "Atue como revisor independente em uma conversa separada. Examine as mudanças sem editar. Priorize falhas reproduzíveis, regressões, permissões e dados expostos. Indique impacto, arquivo, linha e como testar. Declare limites e pendências.",
    "Preparar entrega": "Verifique o que mudou e rode as verificações locais disponíveis. Separe evidência, riscos, pendências e procedimento de reversão. Prepare uma lista de conferência e indique se a entrega está pronta. Não publique.",
    "Resumo ao cliente": "Redija apenas um rascunho em linguagem simples, com o que melhorou, o que foi verificado e eventuais pendências. Diferencie o que está em teste do que chegou à produção. Omita dados pessoais, segredos e detalhes internos. Não envie.",
}
REGRAS = ("Siga o AGENTS.md global e o do projeto. Use Codex com Alethe e ECC, com um só coordenador. "
          "Confira a cota e simule antes de delegar. Conte até três subagentes simultâneos no total, "
          "incluindo T3, Alethe e nativos. Não duplique tarefas. Preserve edições existentes. "
          "Não use outro provedor, API paga, publicação, envio ou produção sem autorização. Responda em português.")


def montar(nome, objetivo, projeto="", instrucao=None):
    contexto = f"Projeto: {Path(projeto).name}\n" if projeto else ""
    return f"{contexto}{nome} — {objetivo.strip()}\n\n{instrucao or MODELOS[nome]}\n\n{REGRAS}"


def ler_cota(info, agora):
    prov = info["providers"]["codex"]
    janelas = [prov["windows"].get(k, {}) for k in ("5h", "week")]
    if any(v.get("stale") or v.get("missing") or v.get("reset") for v in [prov, *janelas]):
        raise ValueError("Leitura indisponível")
    horarios = [datetime.fromisoformat(v["observedAt"]) for v in janelas]
    if any(not 0 <= (agora - t).total_seconds() < 1800 for t in horarios):
        raise ValueError("Leitura vencida")
    valores = [float(v["usedPercent"]) for v in janelas]
    if any(not 0 <= n <= 100 for n in valores):
        raise ValueError("Valor inválido")
    if any(agora >= datetime.fromisoformat(v["resetsAt"]) for v in janelas):
        raise ValueError("Janela encerrada")
    nivel = max(valores)
    dica = ("Pause novas delegações" if nivel >= info["stopAt"] else
            "Priorize tarefas diretas" if nivel >= info["criticalThreshold"] else "Cota abaixo do alerta")
    return (f"5 horas   {valores[0]:g}%    •    Semana   {valores[1]:g}%    •    "
            f"{min(horarios).astimezone():%d/%m às %H:%M}   |   {dica}")


def consultar():
    try:
        result = subprocess.run([str(PYTHON), "-I", "-X", "utf8", str(ALETHE), "usage"],
                                cwd=BASE, timeout=12, encoding="utf-8", capture_output=True,
                                check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def exibir(info):
    try:
        return ler_cota(info, datetime.now().astimezone())
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
        return "Leitura ausente ou vencida. Confira os limites no Codex antes de delegar."


def iniciar():
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        exe = Path(cfg["providerInstances"]["codex"]["config"]["binaryPath"])
        if not exe.is_file():
            raise FileNotFoundError("Confira o caminho do Codex nas configurações do T3.")
        env = dict(os.environ, T3CODE_TELEMETRY_ENABLED="false", T3CODE_TELEMETRY_TIER="off",
                   T3CODE_LAN="false", DO_NOT_TRACK="1")
        env.pop("T3CODE_HOME", None)
        subprocess.Popen([str(APP)], cwd=APP.parent, env=env)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        messagebox.showerror("Central T3", f"Confira a instalação do T3 e do Codex.\n{exc}")


ARQUIVO = Path(os.environ["LOCALAPPDATA"]) / "EdyT3/Central/preferencias.json"
PADRAO = {"escuro": False, "salvar": False, "projetos": [], "favoritas": [], "rotinas": {}, "historico": []}


def carregar():
    if not ARQUIVO.exists():
        return deepcopy(PADRAO)
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    if not isinstance(dados, dict) or any(type(dados.get(k)) != type(v) for k, v in PADRAO.items()):
        raise ValueError
    if any(not isinstance(x, str) for k in ("projetos", "favoritas") for x in dados[k]):
        raise ValueError
    if any(k in MODELOS or not k.strip() or not isinstance(v, str) or not v.strip()
           for k, v in dados["rotinas"].items()):
        raise ValueError
    if any(not isinstance(h, dict) or any(not isinstance(h.get(k), str)
           for k in ("data", "nome", "pedido")) for h in dados["historico"]):
        raise ValueError
    return dados


def gravar(dados):
    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=ARQUIVO.parent, delete=False) as tmp:
        caminho = Path(tmp.name)
    try:
        caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        caminho.replace(ARQUIVO)
    finally:
        caminho.unlink(missing_ok=True)


def diagnostico():
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        exe = Path(cfg["providerInstances"]["codex"]["config"]["binaryPath"])
        codex = exe.is_absolute() and exe.is_file()
    except (OSError, ValueError, KeyError, TypeError):
        codex = False
    return {"T3 Code": APP.is_file(), "Codex configurado no T3": codex,
            "Python": PYTHON.is_file(), "Alethe": ALETHE.is_file(),
            "ECC · agente de revisão": (CODEX / "agents/ecc-reviewer.toml").is_file()}


def tela():
    raiz = tk.Tk()
    raiz.title("Central T3  |  Edy")
    raiz.option_add("*Text.Font", "{Segoe UI} 11")
    try:
        dados = carregar()
    except (OSError, ValueError):
        messagebox.showerror("Central T3", "Preferências ilegíveis. O arquivo foi preservado.\n" + str(ARQUIVO))
        raiz.destroy()
        return
    raiz.minsize(760, 610)
    estilo = ttk.Style(raiz)
    estilo.theme_use("clam")
    cores = {}
    projeto = tk.StringVar()
    nome = tk.StringVar(value="Retomar")
    aviso = tk.StringVar(value="Confira o projeto e o modo Supervisionado antes de enviar.")
    consumo = tk.StringVar(value="Consultando a Alethe…")

    def salvar(**mudancas):
        novo = {**dados, **mudancas}
        try:
            gravar(novo)
        except OSError:
            messagebox.showerror("Central T3", "Não foi possível salvar as preferências locais.",
                                 parent=raiz.grab_current() or raiz)
            return False
        dados.update(novo)
        return True

    def tema():
        fundo, papel, tinta, suave, destaque, hover = (
            ("#111b28", "#1d2c3e", "#eef5fa", "#b1c6d9", "#08786e", "#304660")
            if dados["escuro"] else
            ("#edf2f6", "#ffffff", "#162d40", "#435e72", "#08695f", "#d9e8ef"))
        cores.update(fundo=fundo, papel=papel, tinta=tinta, suave=suave, hover=hover)
        raiz.configure(bg=fundo)
        estilo.configure(".", background=fundo, foreground=tinta, font=("Segoe UI", 11))
        estilo.configure("TButton", background=papel, foreground=tinta, padding=(10, 6), borderwidth=0)
        estilo.map("TButton", background=[("active", hover)])
        estilo.configure("Acao.TButton", background=destaque, foreground="white")
        estilo.map("Acao.TButton", background=[("active", "#075951")])
        estilo.configure("Titulo.TLabel", font=("Segoe UI Semibold", 18))
        estilo.configure("Secao.TLabel", font=("Segoe UI Semibold", 11))
        estilo.configure("Nota.TLabel", foreground=suave)
        estilo.configure("TCombobox", padding=5, arrowcolor=tinta, background=papel)
        estilo.map("TCombobox", fieldbackground=[("readonly", papel)],
                   foreground=[("readonly", tinta)], selectbackground=[("readonly", papel)],
                   selectforeground=[("readonly", tinta)])
        estilo.map("TCheckbutton", background=[("active", hover)])
        raiz.option_add("*TCombobox*Listbox.background", papel)
        raiz.option_add("*TCombobox*Listbox.foreground", tinta)

    tema()

    def linha(pai):
        f = ttk.Frame(pai)
        f.pack(fill="x", pady=4)
        return f

    def botao(pai, titulo, acao, lado="right", principal=False):
        b = ttk.Button(pai, text=titulo, command=acao, takefocus=True,
                       style="Acao.TButton" if principal else "TButton")
        b.pack(side=lado, padx=3)
        return b

    def campo(pai, altura):
        f = ttk.Frame(pai)
        f.pack(fill="both", expand=True, pady=5)
        t = tk.Text(f, height=altura, width=60, wrap="word", relief="flat", undo=True,
                    padx=12, pady=9, bg=cores["papel"], fg=cores["tinta"], insertbackground=cores["tinta"])
        barra = ttk.Scrollbar(f, command=t.yview)
        barra.pack(side="right", fill="y")
        t.configure(yscrollcommand=barra.set)
        t.pack(fill="both", expand=True)
        return t

    def dialogo(titulo):
        j = tk.Toplevel(raiz)
        j.title(titulo)
        j.transient(raiz)
        j.configure(bg=cores["fundo"])
        j.bind("<Escape>", lambda e: j.destroy())
        j.grab_set()
        f = ttk.Frame(j, padding=16)
        f.pack(fill="both", expand=True)
        return j, f

    def verificar():
        linhas = [f"{k}  ·  {'Encontrado' if v else 'Verificar instalação'}" for k, v in diagnostico().items()]
        messagebox.showinfo("Diagnóstico local", "\n".join(linhas) +
                            "\n\nVerifica arquivos locais. Não testa login nem conexão.", parent=raiz)

    def alternar():
        if salvar(escuro=not dados["escuro"]):
            tema()
            entrada.configure(bg=cores["papel"], fg=cores["tinta"], insertbackground=cores["tinta"])
            troca.configure(text="Tema claro" if dados["escuro"] else "Tema escuro")
            desenhar()

    painel = ttk.Frame(raiz, padding=(22, 12))
    painel.pack(fill="both", expand=True)
    topo = linha(painel)
    ttk.Label(topo, text="Central T3", style="Titulo.TLabel").pack(side="left")
    botao(topo, "Abrir T3 Code", iniciar, principal=True)
    botao(topo, "Diagnóstico", verificar)
    troca = botao(topo, "Tema claro" if dados["escuro"] else "Tema escuro", alternar)

    executor = ThreadPoolExecutor(max_workers=1)
    consulta = None
    barras = []

    def atualizar():
        nonlocal consulta
        if consulta and not consulta.done():
            return
        consumo.set("Consultando a Alethe…")
        consulta = executor.submit(consultar)
        desenhar()

    def desenhar():
        valido = False
        if consulta and consulta.done():
            info = consulta.result()
            resumo = exibir(info)
            valido = "•" in resumo
            consumo.set("Leitura de " + resumo.rsplit("•", 1)[1].strip() if valido else resumo)
        for k, titulo, texto, barra in barras:
            barra.delete("all")
            largura = barra.winfo_width()
            barra.configure(bg=cores["hover"])
            if not valido:
                texto.set(titulo + "   —")
                continue
            janela = info["providers"]["codex"]["windows"][k]
            valor = float(janela["usedPercent"])
            fim = datetime.fromisoformat(janela["resetsAt"]).astimezone()
            texto.set(f"{titulo}   {valor:g}%   ·   renova {fim:%d/%m às %H:%M}")
            cor = "#de5454" if valor >= info["stopAt"] else "#db9428" if valor >= info["criticalThreshold"] else "#159989"
            barra.create_rectangle(0, 0, largura * valor / 100, 8, fill=cor, width=0)

    def conferir():
        desenhar()
        raiz.after(1000, conferir)

    cotas = linha(painel)
    botao(cotas, "Atualizar cota", atualizar)
    ttk.Label(cotas, text="Uso do Codex", style="Secao.TLabel").pack(side="left")
    grafico = linha(painel)
    for chave, titulo in (("5h", "5 horas"), ("week", "Semana")):
        bloco = ttk.Frame(grafico)
        bloco.pack(side="left", expand=True, fill="x", padx=4)
        texto = tk.StringVar(value=titulo + "   —")
        ttk.Label(bloco, textvariable=texto).pack(anchor="w")
        barra = tk.Canvas(bloco, height=7, width=200, highlightthickness=0, bg=cores["hover"])
        barra.pack(fill="x", pady=4)
        barras.append((chave, titulo, texto, barra))
    ttk.Label(painel, textvariable=consumo, style="Nota.TLabel", wraplength=705).pack(anchor="w")

    def selecionar(caminho):
        if caminho:
            recentes = [caminho] + [p for p in dados["projetos"] if p != caminho]
            if salvar(projetos=recentes[:10]):
                projetos.configure(values=dados["projetos"])
            projeto.set(caminho)
        aviso.set("Só o nome da pasta entra no pedido. Selecione o projeto também no T3.")

    def escolher():
        pasta = filedialog.askdirectory(parent=raiz, mustexist=True)
        if pasta:
            selecionar(str(Path(pasta)))

    pastas = linha(painel)
    ttk.Label(pastas, text="Projeto", style="Secao.TLabel").pack(side="left", padx=(0, 12))
    botao(pastas, "Limpar seleção", lambda: projeto.set(""))
    botao(pastas, "Escolher pasta", escolher)
    projetos = ttk.Combobox(pastas, state="readonly", textvariable=projeto, values=dados["projetos"])
    projetos.pack(fill="x", expand=True)
    projetos.bind("<<ComboboxSelected>>", lambda e: selecionar(projeto.get()))

    def instrucao():
        return MODELOS.get(nome.get()) or dados["rotinas"][nome.get()]

    def listar():
        opcoes = list(MODELOS) + list(dados["rotinas"])
        rotinas.configure(values=sorted(opcoes, key=lambda n: n not in dados["favoritas"]))
        dica.configure(text=shorten(instrucao(), width=230, placeholder="…"))
        favorito.configure(text="★ Favorita" if nome.get() in dados["favoritas"] else "☆ Favoritar")
        editar.configure(state="disabled" if nome.get() in MODELOS else "normal")

    def favoritar():
        lista = dados["favoritas"].copy()
        if nome.get() in lista:
            lista.remove(nome.get())
        else:
            lista.append(nome.get())
        if salvar(favoritas=lista):
            listar()

    def personalizar(atual=None):
        j, f = dialogo("Editar rotina" if atual else "Nova rotina")
        ttk.Label(f, text="Nome da rotina").pack(anchor="w")
        titulo = ttk.Entry(f)
        titulo.pack(fill="x", pady=6)
        ttk.Label(f, text="Instruções incluídas após o objetivo").pack(anchor="w")
        conteudo = campo(f, 8)
        acoes = linha(f)

        def aplicar(remover=False):
            chave = titulo.get().strip()
            valor = conteudo.get("1.0", "end").strip()
            itens = dados["rotinas"].copy()
            estrelas = dados["favoritas"].copy()
            if atual:
                itens.pop(atual)
            if remover:
                if not messagebox.askyesno("Excluir rotina", "Excluir esta rotina personalizada?", parent=j):
                    return
                chave = "Retomar"
            elif (not chave or len(chave) > 45 or not valor or
                  any(chave.casefold() == n.casefold() for n in [*MODELOS, *itens])):
                messagebox.showwarning("Rotina", "Use um nome único de até 45 caracteres e informe as instruções.", parent=j)
                return
            else:
                itens[chave] = valor
            if atual in estrelas:
                estrelas.remove(atual)
                if not remover:
                    estrelas.append(chave)
            if salvar(rotinas=itens, favoritas=estrelas):
                nome.set(chave)
                listar()
                j.destroy()

        if atual:
            titulo.insert(0, atual)
            conteudo.insert("1.0", instrucao())
            botao(acoes, "Excluir", lambda: aplicar(True), "left")
        botao(acoes, "Salvar rotina", aplicar, principal=True)
        titulo.focus_set()

    grupo = linha(painel)
    ttk.Label(grupo, text="Rotina", style="Secao.TLabel").pack(side="left", padx=(0, 15))
    botao(grupo, "+ Nova", personalizar)
    editar = botao(grupo, "Editar", lambda: personalizar(nome.get()))
    favorito = botao(grupo, "☆ Favoritar", favoritar)
    rotinas = ttk.Combobox(grupo, state="readonly", textvariable=nome)
    rotinas.pack(fill="x", expand=True)
    rotinas.bind("<<ComboboxSelected>>", lambda e: listar())
    dica = ttk.Label(painel, wraplength=700, style="Nota.TLabel")
    dica.pack(fill="x", pady=4)
    listar()
    ttk.Label(painel, text="Objetivo   ·   Evite senhas e dados pessoais", style="Secao.TLabel").pack(anchor="w")
    entrada = campo(painel, 4)
    ttk.Label(painel, textvariable=aviso, style="Nota.TLabel", wraplength=700).pack(anchor="w")

    def copiar(pedido, janela=None, registrar=True):
        try:
            raiz.clipboard_clear()
            raiz.clipboard_append(pedido)
        except tk.TclError:
            messagebox.showerror("Central T3", "Não foi possível copiar.", parent=janela or raiz)
            return
        if janela:
            janela.destroy()
        aviso.set("Copiado. Confira o projeto e o modo Supervisionado antes de enviar.")
        if registrar and dados["salvar"]:
            item = {"data": datetime.now().strftime("%d/%m/%Y %H:%M"), "nome": nome.get(), "pedido": pedido}
            if not salvar(historico=[item, *dados["historico"]][:30]):
                aviso.set("Pedido copiado, mas o histórico não foi atualizado.")

    def preparar(revisar=False):
        objetivo = entrada.get("1.0", "end").strip()
        if not objetivo:
            aviso.set("Informe o objetivo para montar o pedido.")
            entrada.focus_set()
            return
        if projeto.get() and not Path(projeto.get()).is_dir():
            aviso.set("Pasta indisponível. Escolha outra ou limpe a seleção.")
            return
        pedido = montar(nome.get(), objetivo, projeto.get(), instrucao())
        if not revisar:
            copiar(pedido)
            return
        j, f = dialogo("Prévia do pedido")
        texto = campo(f, 16)
        texto.insert("1.0", pedido)
        texto.configure(state="disabled")
        acoes = linha(f)
        botao(acoes, "Voltar e editar", j.destroy, "left")
        botao(acoes, "Copiar pedido", lambda: copiar(pedido, j), principal=True)
        texto.focus_set()

    def historico():
        j, f = dialogo("Histórico local")
        ativo = tk.BooleanVar(value=dados["salvar"])

        def alternar_registro():
            if not salvar(salvar=ativo.get()):
                ativo.set(dados["salvar"])

        ttk.Checkbutton(f, text="Salvar os últimos 30 pedidos copiados neste computador",
                        variable=ativo, command=alternar_registro).pack(anchor="w")
        ttk.Label(f, text="Texto sem criptografia. Desativar mantém os registros anteriores.",
                  style="Nota.TLabel").pack(anchor="w", pady=5)
        seletor = ttk.Combobox(f, state="readonly")
        seletor.pack(fill="x")
        texto = campo(f, 12)
        acoes = linha(f)

        def mostrar():
            idx = seletor.current()
            texto.configure(state="normal")
            texto.delete("1.0", "end")
            texto.insert("1.0", dados["historico"][idx]["pedido"] if idx >= 0 else "Nenhum pedido salvo.")
            texto.configure(state="disabled")
            repetir.configure(state="normal" if idx >= 0 else "disabled")

        def limpar():
            if messagebox.askyesno("Limpar histórico", "Apagar todos os pedidos salvos?", parent=j) and salvar(historico=[]):
                seletor.configure(values=[])
                seletor.set("")
                mostrar()

        botao(acoes, "Limpar histórico", limpar, "left")
        repetir = botao(acoes, "Copiar novamente",
                        lambda: copiar(dados["historico"][seletor.current()]["pedido"], j, False), principal=True)
        seletor.configure(values=[f"{i+1}. {h['data']} · {h['nome']}" for i, h in enumerate(dados["historico"])])
        if dados["historico"]:
            seletor.current(0)
        seletor.bind("<<ComboboxSelected>>", lambda e: mostrar())
        mostrar()

    fim = linha(painel)

    def abrir_painel():
        try:
            subprocess.Popen([sys.executable, "-I", "-X", "utf8", str(BASE / "painel.py")],
                             cwd=BASE, creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError as exc:
            messagebox.showerror("Central T3", str(exc))

    botao(fim, "Histórico", historico, "left")
    botao(fim, "Projetos", abrir_painel, "left")
    botao(fim, "Copiar pedido", preparar, principal=True)
    botao(fim, "Prévia (Ctrl+P)", lambda: preparar(True))
    raiz.bind("<Control-p>", lambda evento: preparar(True))
    raiz.after(100, atualizar)
    raiz.after(300, conferir)
    entrada.focus_set()
    raiz.mainloop()
    executor.shutdown(wait=False, cancel_futures=True)


if __name__ == "__main__":
    tela()
