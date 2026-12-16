# Cliente independente de demonstração

Instalar somente a dependência opcional no ambiente existente: `python -m pip install -r requirements-mcp.txt`. Para reprodução das transitivas medidas, usar também `requirements-mcp.lock.txt`; verificar `pip check`.

Executar da raiz:

```powershell
.venv\Scripts\python.exe scripts/mcp_demo_client.py --saida resultados/mcp-demonstracao.json
```

O cliente cria uma pasta `elosaude-mcp-*` dentro da pasta temporária do SO, marcador explícito e `synthetic.sqlite3`; popula dados fictícios pelo seed anterior. Gera segredo e senhas novos em memória, substitui somente as credenciais da fixture e faz login pelo serviço backend existente. Nenhum token/segredo é impresso, passado na linha de comando ou versionado. O ambiente anterior é restaurado ao final; os originais e o SQLite vazio anterior não são usados.

O SDK oficial inicia o subprocesso com executável absoluto, argumento fixo, diretório conhecido e ambiente permitido. Negocia protocolo, descobre catálogo autorizado, executa/valida sete leituras e compara dados estruturados com o executor direto. Outra sessão demonstra recusas. Encerramento verifica PID já recolhido. Nenhum LM Studio é necessário.

O relatório contém contagens, equivalência, códigos, tempos e fotografias RSS de processos, sem parâmetros pessoais, conteúdo de agendamentos, credenciais ou prompts. Preparação/login/inicialização ficam fora da latência das chamadas; o custo de inicialização deve ser considerado na apresentação. Falha encerra com código não zero e mensagem sanitizada.

Outra implementação de cliente poderá usar o mesmo comando do servidor com contexto efêmero validado, mas configuração de clientes externos/IDE não foi testada. Não salve credenciais em arquivos de configuração compartilhados. Esta demonstração prova comunicação entre processos próprios testados com o SDK oficial, não certificação universal.

