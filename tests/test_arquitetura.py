"""Regras de dependência entre as camadas (02.5). Verificação estática: não executa a aplicação."""
import ast
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"


def _nome(arq: Path) -> str:
    partes = list(arq.relative_to(APP.parent).with_suffix("").parts)
    return ".".join(partes[:-1] if partes[-1] == "__init__" else partes)


MODULOS = {_nome(a): a for a in APP.rglob("*.py")}


def _importados(nome: str) -> set[str]:
    """Módulos de app.* (e bibliotecas) importados, inclusive dentro de funções."""
    arq = MODULOS[nome]
    pacote = nome.split(".") if arq.name == "__init__.py" else nome.split(".")[:-1]
    saida = set()
    for no in ast.walk(ast.parse(arq.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            saida.update(a.name for a in no.names)
        elif isinstance(no, ast.ImportFrom):
            base = pacote[:len(pacote) - no.level + 1] if no.level else []
            origem = ".".join(base + ([no.module] if no.module else []))
            for a in no.names:
                completo = f"{origem}.{a.name}"
                saida.add(completo if completo in MODULOS else origem)
    return saida


def _camada(prefixo: str) -> list[str]:
    nomes = [n for n in MODULOS if n == prefixo or n.startswith(prefixo + ".")]
    assert nomes, prefixo
    return nomes


def _proibir(camada: str, *proibidos: str):
    erros = [f"{m} importa {i}" for m in _camada(camada) for i in _importados(m)
             if any(i == p or i.startswith(p + ".") for p in proibidos)]
    assert not erros, erros


def _textos(nome: str) -> str:
    arvore = ast.parse(MODULOS[nome].read_text(encoding="utf-8"))
    return " ".join(n.value for n in ast.walk(arvore) if isinstance(n, ast.Constant) and isinstance(n.value, str))


def test_ia_nao_acessa_banco_nem_executa_casos_de_uso():
    _proibir("app.ia", "sqlite3", "app.db", "app.comum", "app.servicos", "app.rotas", "app.main")
    assert not [m for m in _camada("app.ia") if ".execute(" in MODULOS[m].read_text(encoding="utf-8")]


def test_rotas_so_tratam_http():
    _proibir("app.rotas", "sqlite3", "app.db", "app.main", "app.ia")
    assert not [m for m in _camada("app.rotas") if ".execute(" in MODULOS[m].read_text(encoding="utf-8")]


def test_servicos_nao_dependem_da_interface():
    _proibir("app.servicos", "app.rotas", "app.main", "app.integracoes", "fastapi")


def test_base_nao_depende_das_camadas_de_cima():
    for base in ("app.regras", "app.erros", "app.db", "app.comum", "app.schemas"):
        _proibir(base, "app.servicos", "app.rotas", "app.main", "app.ia", "app.integracoes")


def test_integracao_fhir_e_somente_leitura():
    _proibir("app.integracoes", "app.servicos", "app.rotas", "app.main", "app.ia")
    texto = " ".join(_textos(m) for m in _camada("app.integracoes")).upper()
    assert not [v for v in ("INSERT ", "UPDATE ", "DELETE ") if v in texto]


def test_sem_dependencia_circular():
    grafo = {m: {i for i in _importados(m) if i in MODULOS and i != m} for m in MODULOS}
    visitados, pilha = set(), []

    def visitar(m):
        assert m not in pilha, " -> ".join(pilha[pilha.index(m):] + [m])
        if m in visitados:
            return
        pilha.append(m)
        for i in sorted(grafo[m]):
            visitar(i)
        pilha.pop()
        visitados.add(m)

    for m in sorted(grafo):
        visitar(m)
