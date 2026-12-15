"""Lembretes, mensagens do paciente, assistente e fila da recepção.

A IA (app.ia) apenas sugere; as alterações são feitas aqui pelos serviços de agendamento.
"""
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timedelta

from .. import ia, regras as R
from ..comum import ErroNegocio, auditar, dt, iso, log, mascarar_telefone, obter
from ..ia import assistente, emergencia, guarda, guardrails, service as ai_core
from ..privacidade import texto_para_registro
from ..schemas import MensagemRecebidaIn
from .agendamento import (cancelar_consulta, confirmar_consulta, contar_no_historico, ler_consulta,
                          proxima_consulta, remarcar_consulta)
from .ofertas import expirar_ofertas, oferta_json
from .tarefas import aguardando_resposta, criar_tarefa, fechar_tarefas_da_consulta
from . import acesso, ferramentas_ia


def processar_lembretes(con, agora, ator) -> dict:
    """Registra lembretes vencidos no ambiente de teste; não envia mensagens."""
    expiradas = expirar_ofertas(con, agora, ator)
    base = os.environ.get("AGENDAUBS_URL", "http://localhost:8000")
    vencidos = con.execute(
        """SELECT l.id AS lembrete_id, l.tipo AS tipo_lembrete, c.id, c.status, c.token,
                  v.inicio, p.nome AS paciente, p.telefone, p.canal
             FROM lembretes l
             JOIN consultas c ON c.id = l.consulta_id
             JOIN vagas v ON v.id = c.vaga_id
             JOIN pacientes p ON p.id = c.paciente_id
            WHERE l.status = 'PENDENTE' AND l.programado_para <= ?
            ORDER BY l.programado_para""",
        (iso(agora),),
    ).fetchall()
    enviados = []
    for r in vencidos:
        if r["status"] not in R.ATIVOS or dt(r["inicio"]) <= agora:
            con.execute("UPDATE lembretes SET status = 'CANCELADO' WHERE id = ?", (r["lembrete_id"],))
            continue
        msg = R.montar_mensagem(r["paciente"], dt(r["inicio"]), f"{base}/#confirmar/{r['token']}")
        con.execute("UPDATE lembretes SET status = 'ENVIADO', mensagem = ?, enviado_em = ? WHERE id = ?",
                    (msg, iso(agora), r["lembrete_id"]))
        enviados.append({"lembrete_id": r["lembrete_id"], "consulta_id": r["id"], "tipo": r["tipo_lembrete"],
                         "canal": r["canal"], "telefone": mascarar_telefone(r["telefone"]),
                         "telefone_completo": r["telefone"], "mensagem": msg})
    # Sem resposta até 12h antes, cria tarefa de contato para a recepção.
    tarefas_criadas = 0
    limite = iso(agora + timedelta(hours=R.JANELA_PENDENTE_CONFIRMACAO_H))
    for c in con.execute(
        """SELECT c.id, c.paciente_id, v.inicio FROM consultas c JOIN vagas v ON v.id = c.vaga_id
            WHERE c.status = 'AGENDADA' AND v.inicio > ? AND v.inicio <= ?
              AND NOT EXISTS (SELECT 1 FROM tarefas t WHERE t.consulta_id = c.id AND t.tipo = 'LIGAR')""",
        (iso(agora), limite)).fetchall():
        criar_tarefa(con, agora, consulta_id=c["id"], paciente_id=c["paciente_id"], tipo="LIGAR",
                     motivo=f"Sem resposta aos lembretes. Consulta em {dt(c['inicio']):%d/%m às %H:%M}.")
        tarefas_criadas += 1
    if enviados or expiradas or tarefas_criadas:
        auditar(con, agora, ator, "PROCESSAR_LEMBRETES", "job", None,
                f"enviados={len(enviados)} ofertas_expiradas={expiradas} tarefas={tarefas_criadas}")
    return {"executado_em": iso(agora), "enviados": enviados, "ofertas_expiradas": expiradas,
            "tarefas_criadas": tarefas_criadas}


def listar_lembretes(con, consulta_id):
    return [dict(r) for r in con.execute(
        "SELECT * FROM lembretes WHERE consulta_id = ? ORDER BY programado_para", (consulta_id,))]


def receber_mensagem(con, dados, agora, ator, idempotency_key=None) -> dict:
    """O provedor pode reenviar a mesma mensagem: a chave evita processar duas vezes."""
    if not idempotency_key:
        return processar_mensagem(con, dados, agora, ator)
    conteudo = hashlib.sha256(dados.model_dump_json().encode()).hexdigest()
    anterior = con.execute("SELECT conteudo, resposta FROM idempotencia_mensagens WHERE chave = ?",
                           (idempotency_key,)).fetchone()
    if anterior:
        if anterior["conteudo"] != conteudo:
            raise ErroNegocio(409, "chave-reutilizada", "Chave reutilizada", "Use uma nova chave para outra mensagem.")
        return json.loads(anterior["resposta"])
    resultado = processar_mensagem(con, dados, agora, ator)
    con.execute("INSERT INTO idempotencia_mensagens VALUES (?,?,?,?)",
                (idempotency_key, conteudo, json.dumps(resultado, ensure_ascii=False), iso(agora)))
    return resultado


def processar_mensagem(con, dados: MensagemRecebidaIn, agora: datetime, ator: str) -> dict:
    alvos = con.execute(
        """SELECT c.id, c.paciente_id, c.status, v.inicio, p.nome FROM consultas c
             JOIN vagas v ON v.id = c.vaga_id JOIN pacientes p ON p.id = c.paciente_id
            WHERE p.telefone = ? AND c.status IN ('AGENDADA','CONFIRMADA') AND v.inicio > ?
              AND (? IS NULL OR c.id = ?)
            ORDER BY v.inicio""", (dados.telefone, iso(agora), dados.consulta_id, dados.consulta_id)).fetchall()
    alvo = alvos[0] if len(alvos) == 1 else None
    if dados.consulta_id is None and con.execute("SELECT COUNT(*) FROM pacientes WHERE telefone=?", (dados.telefone,)).fetchone()[0] > 1:
        alvo = None
    risco = emergencia.detectar(dados.texto)
    leitura = ({"intencao": "outro", "intencao_provavel": "outro", "confianca": 0.0,
                "automatico": False, "probabilidades": {}, "modelo": "emergencia-deterministica"}
               if risco else ia.interpretar(dados.texto))
    tarefa_id, oferta = None, None
    motivo_guarda, esclarecer = "consulta-nao-identificada", False
    if risco:   # AU-11: prevalece sobre qualquer ação administrativa; nada na consulta muda
        pacientes_tel = con.execute("SELECT id,nome FROM pacientes WHERE telefone=?", (dados.telefone,)).fetchall()
        consulta_id = alvo["id"] if alvo else None
        paciente_id = alvo["paciente_id"] if alvo else (pacientes_tel[0]["id"] if len(pacientes_tel) == 1 else None)
        acao, motivo_guarda = "URGENTE", f"emergencia-{risco}"
        tarefa_id = criar_tarefa(con, agora, consulta_id=consulta_id, paciente_id=paciente_id, tipo="URGENTE",
                                 motivo=f"Possível {emergencia.NOME_RISCO[risco]} (mensagem de {dados.telefone}). "
                                        "Ligar agora.")
    elif alvo is None:
        pacientes_tel = con.execute("SELECT id,nome FROM pacientes WHERE telefone=?", (dados.telefone,)).fetchall()
        pac = pacientes_tel[0] if len(pacientes_tel) == 1 else None
        acao, consulta_id, paciente_id = ("AMBIGUA" if alvos else "SEM_CONSULTA"), None, pac["id"] if pac else None
        tarefa_id = criar_tarefa(con, agora, consulta_id=None, paciente_id=paciente_id, tipo="RESPONDER",
                                 motivo=f"Mensagem de {dados.telefone} sem consulta futura: \"{texto_para_registro(dados.texto[:200])}\"")
        nome, inicio = (pac["nome"] if pac else ""), None
    else:
        consulta_id, paciente_id, nome, inicio = alvo["id"], alvo["paciente_id"], alvo["nome"], dt(alvo["inicio"])
        # AU-02: o modelo sugere; só a guarda determinística autoriza alterar a consulta.
        decisao = guarda.decidir(dados.texto, leitura, ia.interpretar, aguardando_resposta(con, consulta_id))
        motivo_guarda, esclarecer = decisao.motivo, decisao.esclarecer
        if decisao.acao == guarda.CONFIRMAR and confirmar_consulta(con, consulta_id, agora, "ia:" + ia.VERSAO):
            acao = "CONFIRMOU"
            fechar_tarefas_da_consulta(con, consulta_id, agora, "ia:" + ia.VERSAO, "confirmou")
        elif decisao.acao == guarda.PEDIR_CANCELAMENTO:
            acao = "PEDIR_CANCELAMENTO"
        elif decisao.acao == guarda.REMARCAR:
            acao = "TAREFA_REMARCAR"
            tarefa_id = criar_tarefa(con, agora, consulta_id=consulta_id, paciente_id=paciente_id, tipo="REMARCAR",
                                     motivo=f"Pediu para remarcar: \"{texto_para_registro(dados.texto[:200])}\"")
        else:  # dúvida, contradição, pergunta ou baixa confiança: a consulta não muda (ADR-07)
            acao = "TAREFA_RESPONDER"
            provavel = leitura["intencao_provavel"]
            tarefa_id = criar_tarefa(con, agora, consulta_id=consulta_id, paciente_id=paciente_id, tipo="RESPONDER",
                                     motivo=f"IA não teve certeza (talvez \"{provavel}\", {leitura['confianca']:.0%}): "
                                            f"\"{texto_para_registro(dados.texto[:200])}\"")
    if acao == "URGENTE":
        resposta = emergencia.orientacao(risco)
    elif acao == "PEDIR_CANCELAMENTO":
        token = ler_consulta(con, consulta_id)["token"]
        base = os.getenv("AGENDAUBS_URL", "http://localhost:8000")
        resposta = f"Para confirmar o cancelamento, abra {base}/#confirmar/{token}. Sua consulta continua marcada até você confirmar."
    elif acao == "AMBIGUA":
        resposta = "Não foi possível identificar a consulta com segurança. A recepção vai ajudar."
    else:
        resposta = R.resposta_automatica("ESCLARECER" if esclarecer else acao, nome, inicio)
    # O modelo queria confirmar ou cancelar e a ação não aconteceu como sugerida.
    bloqueio = (leitura["intencao"], acao) not in (("confirmar", "CONFIRMOU"), ("cancelar", "PEDIR_CANCELAMENTO")) \
        and leitura["intencao"] in ("confirmar", "cancelar")
    con.execute("INSERT INTO mensagens (paciente_id, consulta_id, direcao, texto, intencao, confianca, acao, criada_em) "
                "VALUES (?,?,?,?,?,?,?,?)", (paciente_id, consulta_id, "ENTRADA", texto_para_registro(dados.texto), leitura["intencao_provavel"],
                                            leitura["confianca"], acao, iso(agora)))
    con.execute("INSERT INTO mensagens (paciente_id, consulta_id, direcao, texto, acao, criada_em) VALUES (?,?,?,?,?,?)",
                (paciente_id, consulta_id, "SAIDA", resposta, acao, iso(agora)))
    auditar(con, agora, ator, "MENSAGEM_RECEBIDA", "consulta", consulta_id,
            f"modelo={leitura['modelo']} intencao={leitura['intencao_provavel']} conf={leitura['confianca']} acao={acao} "
            f"guarda={guarda.VERSAO} motivo={motivo_guarda} bloqueio={'sim' if bloqueio else 'nao'} "
            f"encaminhado={'sim' if tarefa_id else 'nao'}")
    return {"consulta_id": consulta_id, "interpretacao": leitura, "acao": acao, "resposta_automatica": resposta,
            "tarefa_id": tarefa_id, "vaga_oferecida_a_lista_espera": oferta is not None}


def listar_tarefas(con, status):
    rows = con.execute(
        """SELECT t.*, p.nome AS paciente, p.telefone, v.inicio, c.status AS status_consulta,
                  (SELECT m.texto FROM mensagens m WHERE m.paciente_id = t.paciente_id AND m.direcao = 'ENTRADA'
                    ORDER BY m.id DESC LIMIT 1) AS ultima_mensagem
             FROM tarefas t LEFT JOIN pacientes p ON p.id = t.paciente_id
             LEFT JOIN consultas c ON c.id = t.consulta_id LEFT JOIN vagas v ON v.id = c.vaga_id
            WHERE t.status = ?
            ORDER BY CASE t.tipo WHEN 'URGENTE' THEN -1 WHEN 'LIGAR' THEN 0 WHEN 'REMARCAR' THEN 1 ELSE 2 END,
                     COALESCE(v.inicio, t.criada_em), t.id""", (status,)).fetchall()
    return [dict(r) for r in rows]


def concluir_tarefa(con, tarefa_id, dados, agora, ator):
    t = obter(con, "tarefas", tarefa_id, "tarefa")
    if t["status"] != "ABERTA":
        raise ErroNegocio(409, "tarefa-concluida", "Tarefa já concluída", "Esta tarefa já foi resolvida.")
    oferta = None
    if t["consulta_id"] and dados.resultado == "confirmou":
        if not confirmar_consulta(con, t["consulta_id"], agora, ator):
            raise ErroNegocio(409, "transicao-invalida", "Transição inválida", "A consulta não pode mais ser confirmada.")
    elif t["consulta_id"] and dados.resultado == "cancelou":
        c = ler_consulta(con, t["consulta_id"])
        if c["status"] in R.ATIVOS:
            oferta = cancelar_consulta(con, t["consulta_id"], agora, ator)
    elif dados.resultado == "remarcou":
        if not t["consulta_id"] or not dados.vaga_id:
            raise ErroNegocio(422, "vaga-obrigatoria", "Escolha a nova vaga", "Informe o horário para concluir a remarcação.")
        nova, oferta = remarcar_consulta(con, t["consulta_id"], dados.vaga_id, agora, ator)
    con.execute("UPDATE tarefas SET status = 'CONCLUIDA', concluida_em = ?, concluida_por = ?, resultado = ? WHERE id = ?",
                (iso(agora), ator, dados.resultado, tarefa_id))
    auditar(con, agora, ator, "CONCLUIR_TAREFA", "tarefa", tarefa_id, dados.resultado)
    return {"tarefa": dict(obter(con, "tarefas", tarefa_id, "tarefa")),
            "oferta_lista_espera": oferta_json(con, oferta) if oferta else None}


def orientar_urgencia(con, paciente_do_login, ator, agora, risco) -> dict:
    """AU-11: a orientação de socorro é entregue mesmo que o banco esteja indisponível.

    Exceção à regra geral de transação: confirma aqui, para não responder que a recepção foi avisada sem ter sido.
    """
    avisada = True
    try:
        pid = paciente_do_login()
        criar_tarefa(con, agora, consulta_id=None, paciente_id=pid, tipo="URGENTE",
                     motivo=f"Possível {emergencia.NOME_RISCO[risco]} (assistente do portal). Ligar agora.")
        auditar(con, agora, ator, "ASSISTENTE_URGENCIA", "paciente", pid, f"categoria={risco}")
        con.commit()
    except sqlite3.Error:
        log.exception("Não foi possível registrar a tarefa urgente")
        con.rollback()
        avisada = False
    ai_core.registrar_bloqueio("emergencia")
    return {"resposta": emergencia.orientacao(risco, avisada), "acao": None,
            "fontes": ["SAMU 192", "CVV 188"], "modo": "emergencia"}


def perguntar_ao_assistente(con, texto: str, paciente_do_login, ator, agora, *, usuario=None) -> dict:
    """Ordem fixa: risco à vida, depois recusa clínica, depois dados do próprio paciente, depois FAQ."""
    risco = emergencia.detectar(texto)
    if risco:
        return orientar_urgencia(con, paciente_do_login, ator, agora, risco)
    bloqueio = guardrails.verificar_entrada(texto)
    if bloqueio:
        evento = ai_core.registrar_bloqueio(bloqueio)
        _auditar_ai(con, agora, ator, evento)
        resposta = ("Não faço avaliação clínica. Procure um profissional de saúde. Em emergência, ligue 192."
                    if bloqueio == "clinica" else
                    "Só posso ajudar com orientações administrativas e com seu próprio histórico. "
                    "Use as opções do portal ou procure a recepção.")
        return {"resposta": resposta, "acao": None, "fontes": [], "modo": "seguranca"}
    orientacao = assistente.orientar(texto)
    if orientacao["modo"] == "seguranca":
        return orientacao
    pid = paciente_do_login()
    resposta = assistente.responder_historico(
        texto, lambda: proxima_consulta(con, pid, agora), lambda status: contar_no_historico(con, pid, status, agora))
    if resposta is not None and not (usuario is not None and ferramentas_ia.agentes_habilitados()
                                    and ferramentas_ia.pedido_composto(texto)):
        return resposta
    if usuario is not None:
        resultado_ferramentas = ferramentas_ia.tentar(con, texto, usuario, agora)
        if resultado_ferramentas is not None:
            return resultado_ferramentas
    leitura = ia.interpretar(texto)
    resultado = ai_core.interpretar(texto, orientacao, leitura)
    if resultado.evento:
        _auditar_ai(con, agora, ator, resultado.evento)
    return resultado.resposta


def perguntar_por_perfil(con, texto, usuario, agora):
    """Mesmo assistente, com capacidades limitadas ao perfil autenticado."""
    if usuario.perfil == "paciente":
        return perguntar_ao_assistente(con, texto, lambda: acesso.vinculo(con, usuario.login, "paciente_id"),
                                      usuario.ator, agora, usuario=usuario)
    risco = emergencia.detectar(texto)
    if risco:
        return orientar_urgencia(con, lambda: None, usuario.ator, agora, risco)
    if guardrails.verificar_entrada(texto):
        return {"resposta": "Posso ajudar somente com consultas administrativas autorizadas. "
                "Para questões clínicas, procure um profissional de saúde. Em emergência, ligue 192.",
                "acao": None, "fontes": [], "modo": "seguranca"}
    resultado = ferramentas_ia.tentar(con, texto, usuario, agora)
    return resultado if resultado is not None else {
        "resposta": "Use a agenda ou o painel convencional para consultar os dados. O atendimento por formulários continua disponível.",
        "acao": None, "fontes": [], "modo": "fallback"}


def _auditar_ai(con, agora, ator, evento):
    """Sem pergunta, saída livre, prompt ou identificador de paciente."""
    auditar(con, agora, ator, "AI_CORE", "ia", None, json.dumps({
        "provedor": evento.provedor, "modelo": evento.modelo, "prompt": evento.prompt,
        "duracao_ms": evento.duracao_ms, "intencao": evento.intencao, "resultado": evento.resultado,
        "fallback": evento.fallback, "bloqueio": evento.bloqueio, "humano": evento.humano,
        "simulado": evento.simulado, "tokens_entrada": evento.tokens_entrada,
        "tokens_saida": evento.tokens_saida}, ensure_ascii=False))
