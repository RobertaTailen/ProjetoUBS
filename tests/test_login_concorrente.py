"""AU-04: autenticações simultâneas não podem disputar a trava de escrita durante o hash da senha."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import httpx

from tests.test_persistencia import API, banco, cli, modelos  # noqa: F401


def disparar(cli, n, senha=lambda i: "recepcao123", login=lambda i: "recepcao"):
    # Um cliente por usuário: evita compartilhar sockets do pool HTTP entre 120 threads.
    # Windows apresentou WinError 10038 no cliente compartilhado, sem 5xx no servidor.
    # Concorrência, timeout e asserções são preservados; não há repetição de pedidos.
    def tentar(i):
        with httpx.Client(base_url=str(cli.base_url), timeout=30, trust_env=False) as usuario:
            return usuario.post(f"{API}/auth/login", json={"login": login(i), "senha": senha(i)}).status_code
    with ThreadPoolExecutor(n) as pool:
        return list(pool.map(tentar, range(n)))


def contar(banco, acao):
    with closing(sqlite3.connect(banco)) as con:
        return con.execute("SELECT COUNT(*) FROM auditoria WHERE acao=?", (acao,)).fetchone()[0]


def test_au04_cinquenta_logins_simultaneos(cli, banco):
    antes = contar(banco, "LOGIN")
    assert disparar(cli, 50) == [200] * 50
    assert contar(banco, "LOGIN") == antes + 50


def test_au04_cento_e_vinte_senhas_erradas_nao_geram_erro_500(cli, banco):
    codigos = disparar(cli, 120, senha=lambda i: "errada-123", login=lambda i: f"pessoa{i}")
    assert codigos == [401] * 120
