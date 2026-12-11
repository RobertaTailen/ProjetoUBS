"""Dados fictícios para testes (nomes, CNS e telefones inventados)."""
import secrets
from datetime import datetime, timedelta

from . import regras as R
from .auth import hash_senha
from .servicos.agendamento import confirmar_consulta, criar_consulta
from .servicos.ofertas import ofertar_vaga
from .servicos.tarefas import criar_tarefa

PROFISSIONAIS = [("Dra. Ana Souza", "medico"), ("Enf. Carlos Lima", "enfermeiro"), ("Dr. Paulo Reis", "dentista")]

PACIENTES = [
    ("Maria Aparecida Santos", "Bairro de Fátima"), ("João Pedro Oliveira", "Bairro de Fátima"),
    ("Ana Clara Ferreira", "Bairro de Fátima"), ("José Carlos Pereira", "Bairro de Fátima"),
    ("Francisca Lima Rocha", "Bairro de Fátima"), ("Antônio Marcos Silva", "Bairro de Fátima"),
    ("Juliana Costa Almeida", "Bairro de Fátima"), ("Paulo Henrique Souza", "Bairro de Fátima"),
    ("Beatriz Nunes Ribeiro", "Bom Jesus"), ("Raimundo Alves Gomes", "Bom Jesus"),
    ("Luana Martins Dias", "Bom Jesus"), ("Sebastião Barbosa Cruz", "Bom Jesus"),
    ("Camila Rodrigues Melo", "Bom Jesus"), ("Bruno Martins Carvalho", "Bom Jesus"),
    ("Isabela Souza Costa", "Bom Jesus"), ("Rafael Oliveira Barros", "Estrelas"),
    ("Helena Ferreira Alves", "Estrelas"), ("Daniela Lima Campos", "Estrelas"),
    ("Eduardo Santos Rocha", "Estrelas"), ("Patrícia Nunes Ribeiro", "Estrelas"),
    ("Gustavo Almeida Dias", "Estrelas"), ("Sônia Pereira Gomes", "Estrelas"),
    ("Felipe Barbosa Reis", "Sagrada Família"), ("Marta Costa Teixeira", "Sagrada Família"),
    ("André Carvalho Mendes", "Sagrada Família"), ("Lívia Martins Araújo", "Sagrada Família"),
    ("Roberto Lima Farias", "Sagrada Família"), ("Cecília Alves Prado", "Sagrada Família"),
    ("Vinícius Rocha Pinto", "Sagrada Família"), ("Teresa Souza Nogueira", "Sagrada Família"),
]


def _iso(d: datetime) -> str:
    return d.isoformat(timespec="seconds")


def _dias_uteis(a_partir: datetime, n: int, passo: int) -> list[datetime]:
    dias, d = [], a_partir
    while len(dias) < n:
        d += timedelta(days=passo)
        if d.weekday() < 5:
            dias.append(d)
    return dias


def popular(con, agora: datetime) -> dict:
    profs = {}
    for nome, tipo in PROFISSIONAIS:
        profs[tipo] = con.execute("INSERT INTO profissionais (nome, tipo) VALUES (?,?)", (nome, tipo)).lastrowid

    pacientes = []
    for i, (nome, micro) in enumerate(PACIENTES, start=1):
        canal = "sms" if i % 3 == 0 else "whatsapp"
        pacientes.append(con.execute(
            "INSERT INTO pacientes (cns, nome, telefone, canal, microarea, criado_em) VALUES (?,?,?,?,?,?)",
            (f"7000000000000{i:02d}", nome, f"1199990{i:04d}", canal, micro, _iso(agora - timedelta(days=60))),
        ).lastrowid)

    def vaga(prof, inicio, minutos=20):
        return con.execute("INSERT INTO vagas (profissional_id, inicio, fim) VALUES (?,?,?)",
                           (prof, _iso(inicio), _iso(inicio + timedelta(minutes=minutos)))).lastrowid

    # 1) Histórico: 20 dias úteis passados, com presenças, faltas e cancelamentos
    historico = 0
    hoje0 = agora.replace(hour=0, minute=0, second=0)
    for d_idx, dia in enumerate(_dias_uteis(hoje0, 20, -1)):
        for tipo in ("medico", "enfermeiro", "dentista"):
            for i in range(6):
                ini = dia.replace(hour=13 if tipo == "dentista" else 8) + timedelta(minutes=30 * i)
                v = vaga(profs[tipo], ini, 30)
                caso = (d_idx * 7 + i + len(tipo)) % 10
                status = (R.FALTOU if caso in (0, 3, 7) else
                          R.CANCELADA if caso == 9 else R.COMPARECEU)
                confirmada = None if status in (R.FALTOU, R.CANCELADA) or i % 2 else _iso(ini - timedelta(hours=20))
                cancelada = _iso(ini - timedelta(hours=25)) if status == R.CANCELADA else None
                con.execute(
                    """INSERT INTO consultas (vaga_id, paciente_id, status, canal_origem, token, criada_em,
                                              confirmada_em, cancelada_em) VALUES (?,?,?,?,?,?,?,?)""",
                    (v, pacientes[(d_idx + i + (6 if tipo == "enfermeiro" else 0)) % len(pacientes)], status, "remoto" if i == 5 else "recepcao",
                     f"hist-{secrets.token_urlsafe(16)}", _iso(ini - timedelta(days=7)), confirmada, cancelada),
                )
                historico += 1

    # 2) Hoje: uma consulta que já começou (para registrar presença/falta) e uma pendente de confirmação
    hora = agora.replace(minute=0, second=0)
    v1 = vaga(profs["enfermeiro"], hora - timedelta(minutes=30), 30)
    v2 = vaga(profs["medico"], hora + timedelta(hours=3))
    consultas_hoje = {}
    for v, pac in ((v1, pacientes[10]), (v2, pacientes[11])):
        cur = con.execute("""INSERT INTO consultas (vaga_id, paciente_id, status, canal_origem, token, criada_em)
                             VALUES (?,?,?,?,?,?)""", (v, pac, R.AGENDADA, "recepcao", f"hoje-{secrets.token_urlsafe(16)}",
                                                        _iso(agora - timedelta(days=5))))
        consultas_hoje[v] = cur.lastrowid
    criar_tarefa(con, agora, consulta_id=consultas_hoje[v2], paciente_id=pacientes[11], tipo="LIGAR",
                 motivo=f"Sem resposta aos lembretes. Consulta em {hora + timedelta(hours=3):%d/%m às %H:%M}.")

    # 3) Próximos 3 dias úteis: agendas abertas
    vagas_futuras = 0
    turnos = {"medico": ("08:00", "12:00", 20), "enfermeiro": ("08:00", "12:00", 30), "dentista": ("13:00", "17:00", 40)}
    proximos = _dias_uteis(hoje0, 3, 1)
    for dia in proximos:
        for tipo, (ini, fim, dur) in turnos.items():
            for a, b in R.gerar_vagas(dia.date().isoformat(), ini, fim, dur):
                vagas_futuras += con.execute("INSERT OR IGNORE INTO vagas (profissional_id, inicio, fim) VALUES (?,?,?)",
                                             (profs[tipo], _iso(a), _iso(b))).rowcount

    # 4) Consultas futuras para cobrir confirmação, tarefas, cancelamento e lembretes
    marcadas_em = agora - timedelta(days=3)
    v40 = vaga(profs["medico"], hora + timedelta(hours=40, minutes=10))  # lembrete de 48h já venceu
    criar_consulta(con, vaga_id=v40, paciente_id=pacientes[0], canal_origem="remoto", agora=marcadas_em, ator="seed")
    dia2 = proximos[1]
    v_cancelavel = con.execute("SELECT id FROM vagas WHERE profissional_id = ? AND inicio = ?",
                               (profs["medico"], _iso(dia2.replace(hour=9)))).fetchone()["id"]
    criar_consulta(con, vaga_id=v_cancelavel, paciente_id=pacientes[1], canal_origem="recepcao",
                   agora=marcadas_em, ator="seed")

    def vaga_agenda(tipo, dia, h, m=0):
        inicio = dia.replace(hour=h, minute=m, second=0, microsecond=0)
        return con.execute("SELECT id FROM vagas WHERE profissional_id = ? AND inicio = ?",
                           (profs[tipo], _iso(inicio))).fetchone()["id"]

    def mensagem_demo(paciente_id, consulta_id, entrada, intencao, confianca, acao, resposta):
        con.execute(
            """INSERT INTO mensagens (paciente_id, consulta_id, direcao, texto, intencao, confianca, acao, criada_em)
               VALUES (?,?, 'ENTRADA', ?,?,?,?,?)""",
            (paciente_id, consulta_id, entrada, intencao, confianca, acao, _iso(agora)),
        )
        con.execute(
            """INSERT INTO mensagens (paciente_id, consulta_id, direcao, texto, acao, criada_em)
               VALUES (?,?, 'SAIDA', ?,?,?)""",
            (paciente_id, consulta_id, resposta, acao, _iso(agora)),
        )

    v_confirmada = vaga_agenda("medico", proximos[0], 10)
    c_confirmada, _ = criar_consulta(con, vaga_id=v_confirmada, paciente_id=pacientes[12],
                                     canal_origem="remoto", agora=agora, ator="seed")
    confirmar_consulta(con, c_confirmada, agora, "seed")
    mensagem_demo(pacientes[12], c_confirmada, "Vou sim, obrigada!", "confirmar", 0.99, "CONFIRMOU",
                  R.resposta_automatica("CONFIRMOU", PACIENTES[12][0],
                                        proximos[0].replace(hour=10, minute=0)))

    v_remarcar = vaga_agenda("enfermeiro", proximos[0], 9)
    c_remarcar, _ = criar_consulta(con, vaga_id=v_remarcar, paciente_id=pacientes[13],
                                   canal_origem="remoto", agora=agora, ator="seed")
    criar_tarefa(con, agora, consulta_id=c_remarcar, paciente_id=pacientes[13], tipo="REMARCAR",
                 motivo='Mensagem simulada: "Dá para remarcar para outro dia?"')
    mensagem_demo(pacientes[13], c_remarcar, "Dá para remarcar para outro dia?", "remarcar", 0.98,
                  "TAREFA_REMARCAR",
                  R.resposta_automatica("TAREFA_REMARCAR", PACIENTES[13][0],
                                        proximos[0].replace(hour=9, minute=0)))

    v_responder = vaga_agenda("dentista", proximos[0], 14, 20)
    c_responder, _ = criar_consulta(con, vaga_id=v_responder, paciente_id=pacientes[14],
                                    canal_origem="remoto", agora=agora, ator="seed")
    criar_tarefa(con, agora, consulta_id=c_responder, paciente_id=pacientes[14], tipo="RESPONDER",
                 motivo='Mensagem simulada: "Não entendi, podem me explicar melhor?"')
    mensagem_demo(pacientes[14], c_responder, "Não entendi, podem me explicar melhor?", "outro", 0.52,
                  "TAREFA_RESPONDER",
                  R.resposta_automatica("TAREFA_RESPONDER", PACIENTES[14][0],
                                        proximos[0].replace(hour=14, minute=20)))

    # O primeiro horário aparece na fila já como oferta pendente; os demais aguardam.
    espera = [
        (pacientes[2], "medico", 2, 6), (pacientes[3], "medico", 1, 2),
        (pacientes[4], "medico", 3, 9), (pacientes[19], "enfermeiro", 1, 1),
        (pacientes[20], "enfermeiro", 2, 4), (pacientes[21], "enfermeiro", 3, 7),
        (pacientes[22], "dentista", 1, 2), (pacientes[23], "dentista", 2, 5),
        (pacientes[24], "dentista", 3, 8),
    ]
    for pac, tipo, prio, dias in espera:
        con.execute("INSERT INTO lista_espera (paciente_id, tipo_profissional, prioridade, entrou_em) VALUES (?,?,?,?)",
                    (pac, tipo, prio, _iso(agora - timedelta(days=dias))))
    vaga_oferta = vaga_agenda("enfermeiro", dia2, 11)
    oferta_id = ofertar_vaga(con, vaga_oferta, agora, "seed")

    con.execute("INSERT OR IGNORE INTO acs_microareas (login, microarea) VALUES ('acs', ?)", (PACIENTES[0][1],))

    for login, nome, perfil, coluna, ident in (
        ("paciente", PACIENTES[0][0], "paciente", "paciente_id", pacientes[0]),
        ("paciente2", PACIENTES[1][0], "paciente", "paciente_id", pacientes[1]),
        ("profissional", PROFISSIONAIS[0][0], "profissional", "profissional_id", profs["medico"]),
    ):
        h, sal = hash_senha(login + "123")
        con.execute("INSERT INTO usuarios (login,nome,perfil,senha_hash,sal) VALUES (?,?,?,?,?)", (login,nome,perfil,h,sal))
        con.execute(f"INSERT INTO vinculos_usuario (login,{coluna}) VALUES (?,?)", (login,ident))

    return {"profissionais": len(profs), "pacientes": len(pacientes), "consultas_historicas": historico,
            "vagas_futuras": vagas_futuras, "lista_espera": len(espera),
            "tarefas_abertas": 3, "ofertas_pendentes": int(oferta_id is not None),
            "dica": "Em Lembretes e IA, gere uma prévia e responda como a paciente; depois cancele a "
                    f"consulta de {dia2:%d/%m} às 09:00 e veja a vaga ir para a lista de espera."}
