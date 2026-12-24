# Validação da Central T3

Execute na raiz do repositório em uma sessão gráfica do Windows com Python 3.12 e Tkinter.

```powershell
python -B -m unittest -v
python -I -X utf8 tests/validar.py
```

A suíte da janela de rotinas usa preferências e seleção de pastas simuladas. A validação do painel cria projetos temporários, grava e recupera notas, testa conflitos de versão e troca de pasta com o mesmo nome. Também verifica respostas a registros ilegíveis e arquivos de dependências inválidos.

## Navegador e capturas

Os testes web usam Node.js com Playwright e Chromium. Para instalar as dependências de teste e executar a verificação local, use os comandos abaixo.

```powershell
npm.cmd install --no-save --package-lock=false playwright
npx.cmd playwright install chromium
node tests/layout.cjs
node tests/capturas.cjs
```

- [layout.cjs](../tests/layout.cjs) testa o acesso local, pesquisa, lista vazia, memória após recarregar, cópia bloqueada, troca de projeto e consulta de registros arquivados. O teste falha se o documento exceder a largura da janela em mais de um pixel.
- A matriz combina [16 tamanhos](../tests/viewports.json) com outros oito casos de borda e referência. As 48 combinações cobrem larguras de 320 a 3840 pixels CSS com tamanho de fonte raiz em 100% e 200%. O resultado fica em `tests/matriz.json`.
- [capturas.cjs](../tests/capturas.cjs) testa a demonstração com o banco, a auditoria e a consulta de cota reais bloqueados. **O comando substitui** `painel.png`, `alertas.png` e `memoria.png` em `vitrine`. Revise as imagens antes de fazer commit.

O teste de largura não cobre zoom real do navegador ou do sistema, toque, teclado virtual e uso em aparelhos físicos. O acesso remoto pelo celular fica fora desta validação.
