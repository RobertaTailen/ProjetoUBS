"""Pacientes e profissionais."""
import sqlite3

from ..comum import ErroNegocio, auditar, auditar_leitura, iso, obter


def criar_paciente(con, dados, agora, ator) -> dict:
    try:
        cur = con.execute(
            "INSERT INTO pacientes (cns, cpf, nome, telefone, canal, microarea, criado_em) VALUES (?,?,?,?,?,?,?)",
            (dados.cns, dados.cpf, dados.nome, dados.telefone, dados.canal, dados.microarea, iso(agora)),
        )
    except sqlite3.IntegrityError:
        raise ErroNegocio(409, "paciente-duplicado", "Paciente já cadastrado", "CNS ou CPF já existe.")
    auditar(con, agora, ator, "CADASTRAR", "paciente", cur.lastrowid)
    return dict(obter(con, "pacientes", cur.lastrowid, "paciente"))


def buscar_pacientes(con, busca, limit, agora, ator):
    auditar_leitura(con, agora, ator)
    termo = f"%{busca}%"
    rows = con.execute(
        "SELECT * FROM pacientes WHERE nome LIKE ? OR cns LIKE ? OR cpf LIKE ? ORDER BY nome LIMIT ?",
        (termo, termo, termo, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def ler_paciente(con, paciente_id, agora, ator):
    paciente = dict(obter(con, "pacientes", paciente_id, "paciente"))
    auditar_leitura(con, agora, ator, paciente_id)
    return paciente


def criar_profissional(con, dados, agora, ator):
    cur = con.execute("INSERT INTO profissionais (nome, tipo) VALUES (?,?)", (dados.nome, dados.tipo))
    auditar(con, agora, ator, "CADASTRAR", "profissional", cur.lastrowid)
    return dict(obter(con, "profissionais", cur.lastrowid, "profissional"))


def listar_profissionais(con):
    return [dict(r) for r in con.execute("SELECT * FROM profissionais ORDER BY nome")]
