# Central T3

**Aplicativo para Windows · Python 3.12 · Tkinter**

A Central T3 reúne o uso do Codex, os projetos recentes e as rotinas de trabalho em uma janela. Escolha uma pasta, descreva o objetivo e confira o pedido completo antes de colá-lo no T3 Code.

[Ver tema claro](vitrine/claro.png) · [Início rápido](#início-rápido) · [Arquitetura](#arquitetura) · [Testes](#testes)

![Central T3 em tema escuro com as duas janelas de cota e a rotina Retomar](vitrine/escuro.png)

_As imagens usam um projeto fictício e valores simulados._

## Início rápido

Use o Windows com Python 3.12 e Tkinter. A interface usa apenas a biblioteca padrão.

```powershell
git clone https://github.com/EDY075/Central-T3.git
Set-Location Central-T3
python central.py
```

1. Abra **Diagnóstico** para conferir os arquivos locais do T3 Code, Codex, Python, Alethe e do agente de revisão ECC. Essa verificação não valida login ou conexão.
2. Selecione uma pasta e uma rotina. Por exemplo, use **Retomar** com o objetivo “Confira os testes do painel de vendas e indique o próximo passo”.
3. Pressione **Ctrl+P** para revisar o pedido. Use **Esc** para voltar ou **Copiar pedido** para copiar o texto. Abra o projeto correspondente no T3, confira o modo Supervisionado e cole com **Ctrl+V**.

> A seleção da pasta acrescenta apenas o nome do projeto ao pedido. Abrir o T3 Code não troca o projeto ativo. O envio é manual.

## Recursos

| Recurso | Como usar |
| --- | --- |
| Cota do Codex | Acompanhe o percentual usado em cinco horas e na semana, com renovação em horário local. Clique em Atualizar cota para consultar novamente. |
| Projetos | Escolha entre as dez pastas mais recentes ou limpe a seleção atual. |
| Rotinas | Retomar, corrigir erro, criar função, revisar, preparar entrega e redigir resumo ao cliente. |
| Personalização | Crie, edite e exclua rotinas próprias. Marque favoritas para colocá-las no topo da lista. |
| Histórico | Ative para guardar até 30 pedidos e copiá-los novamente. Use Limpar histórico para apagá-los. |
| Aparência | Alterne entre claro e escuro. A preferência permanece entre sessões. |

## Arquitetura

[central.py](central.py) monta os pedidos e gerencia a interface Tkinter. Na abertura e na atualização manual, uma tarefa em segundo plano consulta o comando local de uso da Alethe. A interface reavalia a validade a cada segundo. Leituras ausentes, com 30 minutos ou mais ou com janela encerrada deixam de exibir percentuais.

A instalação de referência usa os seguintes caminhos no Windows.

- T3 Code Beta em `%LOCALAPPDATA%\Programs\t3code\T3 Code (Beta).exe`
- Caminho do Codex em `%USERPROFILE%\.t3\userdata\settings.json`
- Alethe em `%USERPROFILE%\.codex\skills\alethe\scripts\orchestrate.py`
- Agente ECC em `%USERPROFILE%\.codex\agents\ecc-reviewer.toml`

Sem a Alethe, ainda é possível preparar pedidos. Confira a cota no Codex antes de delegar.

## Dados locais

O arquivo `%LOCALAPPDATA%\EdyT3\Central\preferencias.json` guarda tema, caminhos recentes, favoritas e rotinas personalizadas. O histórico começa desativado. Ao ativá-lo, os pedidos completos ficam em texto simples nesse arquivo. Desativar o histórico preserva as entradas anteriores. Evite incluir credenciais ou dados pessoais.

## Testes

```powershell
python -B -m unittest -v
```

Execute em uma sessão gráfica do Windows. [test_cota.py](test_cota.py) cobre os limites de uso, validade e dados ausentes. [test_central.py](test_central.py) exercita a interface com preferências temporárias, seleção de pasta simulada e área de transferência isolada.
