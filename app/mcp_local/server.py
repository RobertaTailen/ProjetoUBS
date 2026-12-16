"""Entrada explícita: python -m app.mcp_local.server. Nunca abre porta de rede."""
import json
import logging
import os
import sys
import time

MAX_FRAME = 16384
MAX_FRAMES = 64


def bytes_disponiveis(descritor):
    """Consulta o pipe Windows sem deixar worker não-daemon bloqueado na leitura."""
    import ctypes
    import msvcrt
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32",use_last_error=True)
    peek = kernel.PeekNamedPipe
    peek.argtypes = [wintypes.HANDLE,wintypes.LPVOID,wintypes.DWORD,
                     ctypes.POINTER(wintypes.DWORD),ctypes.POINTER(wintypes.DWORD),
                     ctypes.POINTER(wintypes.DWORD)]
    peek.restype = wintypes.BOOL
    disponivel = wintypes.DWORD()
    if not peek(msvcrt.get_osfhandle(descritor),None,0,None,ctypes.byref(disponivel),None):
        codigo = ctypes.get_last_error()
        if codigo in (109,232,233): return -1  # EOF/pipe desconectado
        raise OSError("pipe-indisponivel")
    return disponivel.value


class EntradaLimitada:
    """Lê no máximo um frame limitado; não acumula linha arbitrariamente longa."""
    def __init__(self, stream):
        self.stream, self.quantidade = stream, 0
        self.buffer = bytearray()

    async def _ler(self, tamanho):
        import anyio
        try:
            descritor = self.stream.fileno()
        except (AttributeError,OSError):
            return self.stream.read(tamanho)  # streams em memória nos testes unitários
        if sys.platform == "win32":
            while True:
                disponivel = bytes_disponiveis(descritor)
                if disponivel < 0: return b""
                if disponivel:
                    tamanho = min(tamanho,disponivel)
                    break
                await anyio.sleep(.01)
        else:
            await anyio.wait_readable(descritor)
        # Consumidor único: lê somente os bytes já disponíveis no pipe.
        return os.read(descritor,tamanho)

    def __aiter__(self):
        return self

    async def __anext__(self):
        import anyio
        while b"\n" not in self.buffer:
            if len(self.buffer) > MAX_FRAME:
                raise ValueError("limite-protocolo")
            bloco = await self._ler(min(4096,MAX_FRAME+1-len(self.buffer)))
            if not bloco:
                if not self.buffer: raise StopAsyncIteration
                break
            self.buffer.extend(bloco)
        posicao = self.buffer.find(b"\n")
        tamanho = posicao+1 if posicao >= 0 else len(self.buffer)
        linha = bytes(self.buffer[:tamanho])
        del self.buffer[:tamanho]
        self.quantidade += 1
        if len(linha) > MAX_FRAME or self.quantidade > MAX_FRAMES:
            raise ValueError("limite-protocolo")
        # Rejeita JSON repetido/profundidade inválida antes de entrar no SDK.
        def pares(itens):
            d = {}
            for k,v in itens:
                if k in d:
                    raise ValueError("json-repetido")
                d[k] = v
            return d
        def constante_invalida(valor):
            raise ValueError("json-nao-finito")
        mensagem = json.loads(linha,object_pairs_hook=pares,parse_constant=constante_invalida)
        if not isinstance(mensagem,dict):
            raise ValueError("frame-invalido")
        if mensagem.get("method") == "tools/call":
            params = mensagem.get("params",{})
            if not isinstance(params,dict) or set(params)-{"name","arguments","_meta"}:
                raise ValueError("parametros-protocolo-invalidos")
            if (not isinstance(params.get("name"),str) or len(params["name"]) > 64
                    or (params.get("arguments") is not None and not isinstance(params["arguments"],dict))):
                raise ValueError("parametros-protocolo-invalidos")
        return linha.decode("utf-8",errors="strict")


def criar_servidor(adaptador):
    from mcp.server import Server
    from mcp_types import CallToolResult, ListToolsResult, TextContent, Tool, ToolAnnotations
    import anyio

    async def listar(ctx, params):
        adaptador.conectar(ctx.protocol_version)
        ferramentas = adaptador.listar()
        return ListToolsResult(tools=[Tool(name=f.nome,description=f.descricao,
            inputSchema=f.entrada.model_json_schema(),outputSchema=f.saida.model_json_schema(),
            annotations=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,
                                        openWorldHint=False),
            meta={"elosaude/versao":f.versao,"elosaude/restricao":"Somente demonstração sintética autorizada."})
            for f in ferramentas],meta={"elosaude/processo":os.getpid()})

    async def chamar(ctx, params):
        try:
            dados,codigo = await anyio.to_thread.run_sync(adaptador.chamar,params.name,
                                                        params.arguments or {},ctx.protocol_version)
        except Exception:
            dados,codigo = None,"backend-indisponivel"
        if codigo != "sucesso":
            return CallToolResult(content=[TextContent(type="text",text=json.dumps({"codigo":codigo,
                "mensagem":"Consulta não realizada. Use os fluxos convencionais ou procure a recepção."}))],
                isError=True)
        return CallToolResult(content=[TextContent(type="text",text=json.dumps(dados,ensure_ascii=False))],
                              structuredContent=dados,isError=False)

    return Server("elosaude-local",version="1",on_list_tools=listar,on_call_tool=chamar,
        instructions="Demonstração sintética somente leitura. Não é triagem ou canal emergencial; em emergência, SAMU 192/CVV 188. Não há monitoramento contínuo.")


async def executar():
    inicio = time.monotonic()
    from .config import carregar
    c = carregar()  # antes de importar serviços e SDK; falha segura
    prazo = inicio+c.duracao_s
    from .adapter import Adaptador
    adaptador = Adaptador(os.environ["AGENDAUBS_MCP_TOKEN"],c)
    try:
        import anyio
        from mcp.server.stdio import stdio_server
        servidor = criar_servidor(adaptador)
        restante = prazo-time.monotonic()
        if restante <= 0:
            raise TimeoutError("prazo-inicializacao")
        with anyio.fail_after(restante):
            async with stdio_server(stdin=EntradaLimitada(sys.stdin.buffer)) as (entrada,saida):
                await servidor.run(entrada,saida,servidor.create_initialization_options())
    finally:
        adaptador.encerrar()


def main():
    logging.basicConfig(stream=sys.stderr,level=logging.CRITICAL)
    try:
        import anyio
        anyio.run(executar)
    except Exception:
        print("MCP encerrado: configuração, credencial, transporte ou limite indisponível.",file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
