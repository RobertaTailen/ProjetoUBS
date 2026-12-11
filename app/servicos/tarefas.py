"""Tarefas da recepção: abertura e encerramento."""
from ..comum import auditar, iso


def criar_tarefa(con, agora, *, consulta_id, paciente_id, tipo, motivo) -> int:
    """Abre tarefa para a recepção, sem duplicar uma igual que ainda esteja aberta."""
    # AU-03: sem consulta, só é "igual" se o motivo (que traz telefone e texto) for o mesmo;
    # antes, remetentes desconhecidos diferentes caíam na mesma tarefa.
    existente = con.execute("SELECT id FROM tarefas WHERE status = 'ABERTA' AND tipo = ? AND consulta_id IS ? "
                            "AND paciente_id IS ? AND (consulta_id IS NOT NULL OR motivo = ?)",
                            (tipo, consulta_id, paciente_id, motivo)).fetchone()
    if existente:
        return existente["id"]
    cur = con.execute("INSERT INTO tarefas (consulta_id, paciente_id, tipo, motivo, criada_em) VALUES (?,?,?,?,?)",
                      (consulta_id, paciente_id, tipo, motivo, iso(agora)))
    auditar(con, agora, "sistema", "ABRIR_TAREFA", "tarefa", cur.lastrowid, tipo)
    return cur.lastrowid


def aguardando_resposta(con, consulta_id) -> bool:
    """Há um pedido ou uma pergunta em aberto? Então um "sim" solto não identifica o que se aceita."""
    if con.execute("SELECT 1 FROM tarefas WHERE consulta_id = ? AND status = 'ABERTA' "
                   "AND tipo IN ('REMARCAR','RESPONDER')", (consulta_id,)).fetchone():
        return True
    ultima = con.execute("SELECT acao FROM mensagens WHERE consulta_id = ? AND direcao = 'ENTRADA' "
                         "ORDER BY id DESC LIMIT 1", (consulta_id,)).fetchone()
    return bool(ultima) and ultima["acao"] == "PEDIR_CANCELAMENTO"


def fechar_tarefas_da_consulta(con, consulta_id, agora, ator, resultado):
    con.execute("UPDATE tarefas SET status = 'CONCLUIDA', concluida_em = ?, concluida_por = ?, resultado = ? "
                "WHERE consulta_id = ? AND status = 'ABERTA' AND tipo <> 'URGENTE'",   # urgência só uma pessoa encerra
                (iso(agora), ator, resultado, consulta_id))
