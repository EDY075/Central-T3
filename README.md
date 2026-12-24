# Central T3

Painel local para Windows que ajuda a retomar projetos no T3 Code. Veja o que ficou pendente, registre o próximo passo e prepare um pedido com o contexto certo.

[Experimentar](#experimentar) · [Usar com projetos reais](#usar-com-projetos-reais) · [Rotinas](#rotinas) · [Validação](docs/validacao.md)

![Lista de projetos, indicadores e memória de Aurora Agenda no modo de demonstração](vitrine/painel.png)

*As capturas do painel usam oito projetos fictícios e cotas simuladas.* [Ver alertas](vitrine/alertas.png) · [Ver histórico de um projeto](vitrine/memoria.png)

## Experimentar

Use Windows com Python 3.12 e Tkinter. O aplicativo usa a biblioteca padrão do Python.

```powershell
git clone https://github.com/EDY075/Central-T3.git
Set-Location Central-T3
python -I -X utf8 painel.py --demo
```

O navegador abre uma sessão local com a marca **DEMONSTRAÇÃO**. Filtre por **Com alertas**, volte para **No inventário**, abra um projeto e experimente salvar uma nota. A demonstração mantém as edições na memória do processo, simula a auditoria e a cota e bloqueia a abertura do T3 Code. Para gravar a tela, use esse modo e enquadre somente a página, sem a barra de endereço.

## Usar com projetos reais

Coloque a pasta `Central-T3` ao lado das pastas dos seus projetos e execute `python -I -X utf8 painel.py`.

1. Clique em **Executar auditoria**. A Central examina o primeiro nível de pastas em busca de marcadores como Git, README e arquivos de dependências.
2. Busque pelo projeto ou cliente. Registre a etapa, o próximo passo e uma nota. Salve para criar uma versão no histórico.
3. Escolha uma rotina em **Preparar pedido**. Se o objetivo estiver vazio, a Central usa o próximo passo. Confira a nota antes de copiar, pois ela entra no pedido.
4. Abra o projeto correspondente no T3 Code, confira o modo Supervisionado, cole e revise antes de enviar. A Central não troca o projeto ativo nem envia o pedido.

Para repetir a auditoria pelo terminal ou pelo agendador local, use `python -I -X utf8 auditoria.py --audit` na pasta da Central. O clone não instala agendamentos. O painel mostra as 12 leituras mais recentes. Uma pasta ausente com memória salva continua disponível para consulta no histórico arquivado.

Os alertas indicam o que conferir na raiz de cada pasta. Um projeto com o repositório ou os testes em subpastas pode gerar um alerta mesmo estando organizado. A auditoria não executa scripts dos projetos nem lê o conteúdo de arquivos `.env`.

## Rotinas

Execute `python central.py` para abrir a janela de rotinas. Use **Projetos** para abrir o painel local.

| Recurso | Uso |
| --- | --- |
| Atalhos | Escolha entre as dez pastas recentes e prepare um pedido para retomar, corrigir, criar, revisar, entregar ou resumir. |
| Prévia | Use **Ctrl+P** para revisar e **Esc** para voltar. A seleção de pasta acrescenta o nome do projeto ao pedido. |
| Personalização | Crie rotinas, marque favoritas e alterne os temas [claro](vitrine/claro.png) e [escuro](vitrine/escuro.png). O painel web usa as rotinas padrão. |
| Diagnóstico | Confira os arquivos locais de T3 Code, Codex, Python, Alethe e ECC. O diagnóstico não valida logins. |
| Cota | A consulta local da Alethe mostra o uso do Codex em cinco horas e na semana. Leituras vencidas ou com 30 minutos ou mais deixam de mostrar percentuais. Sem a Alethe, ainda é possível preparar pedidos. |

## Dados locais

- O painel escuta apenas em `127.0.0.1`. O endereço contém uma chave de sessão. Mantenha-o privado. Encerre o processo com **Ctrl+C** no terminal ou aguarde quatro horas sem atividade.
- O banco `data/central.db` guarda os resumos dos projetos e os registros de memória protegidos pela DPAPI do Windows para o usuário atual. Datas, contagens e identificadores permanecem legíveis. O painel exibe até 40 versões por projeto.
- A janela de rotinas guarda tema, pastas recentes, favoritas e rotinas em `%LOCALAPPDATA%\EdyT3\Central\preferencias.json`. O histórico opcional começa desativado. Quando ligado, guarda até 30 pedidos completos em texto simples. Desativá-lo mantém as entradas anteriores. Use **Limpar histórico** para removê-las.
- Evite incluir credenciais e dados pessoais em notas, pedidos ou capturas. O banco, as configurações locais e as preferências ficam fora do Git.
