"""Persistência em SQLite (arquivo local). Em produção: PostgreSQL."""
import os
import sqlite3

ESQUEMA = """
CREATE TABLE IF NOT EXISTS pacientes (
    id          INTEGER PRIMARY KEY,
    cns         TEXT UNIQUE,
    cpf         TEXT UNIQUE,
    nome        TEXT NOT NULL,
    telefone    TEXT NOT NULL,
    canal       TEXT NOT NULL DEFAULT 'whatsapp',
    microarea   TEXT,
    criado_em   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profissionais (
    id    INTEGER PRIMARY KEY,
    nome  TEXT NOT NULL,
    tipo  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vagas (
    id               INTEGER PRIMARY KEY,
    profissional_id  INTEGER NOT NULL REFERENCES profissionais(id),
    inicio           TEXT NOT NULL,
    fim              TEXT NOT NULL,
    UNIQUE (profissional_id, inicio)
);

CREATE TABLE IF NOT EXISTS consultas (
    id                   INTEGER PRIMARY KEY,
    vaga_id              INTEGER NOT NULL REFERENCES vagas(id),
    paciente_id          INTEGER NOT NULL REFERENCES pacientes(id),
    status               TEXT NOT NULL,
    canal_origem         TEXT NOT NULL,
    origem_lista_espera  INTEGER NOT NULL DEFAULT 0,
    token                TEXT NOT NULL UNIQUE,
    idempotency_key      TEXT UNIQUE,
    criada_em            TEXT NOT NULL,
    confirmada_em        TEXT,
    cancelada_em         TEXT
);

-- RN-01 garantida também pelo banco: no máximo 1 consulta ativa por vaga
CREATE UNIQUE INDEX IF NOT EXISTS ux_consulta_vaga_ativa
    ON consultas (vaga_id) WHERE status IN ('AGENDADA', 'CONFIRMADA');

CREATE TABLE IF NOT EXISTS lembretes (
    id               INTEGER PRIMARY KEY,
    consulta_id      INTEGER NOT NULL REFERENCES consultas(id),
    tipo             TEXT NOT NULL,
    programado_para  TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'PENDENTE',
    mensagem         TEXT,
    enviado_em       TEXT
);

CREATE TABLE IF NOT EXISTS lista_espera (
    id                 INTEGER PRIMARY KEY,
    paciente_id        INTEGER NOT NULL REFERENCES pacientes(id),
    tipo_profissional  TEXT NOT NULL,
    prioridade         INTEGER NOT NULL,
    entrou_em          TEXT NOT NULL,
    status             TEXT NOT NULL DEFAULT 'AGUARDANDO'
);

CREATE TABLE IF NOT EXISTS ofertas (
    id               INTEGER PRIMARY KEY,
    lista_espera_id  INTEGER NOT NULL REFERENCES lista_espera(id),
    vaga_id          INTEGER NOT NULL REFERENCES vagas(id),
    ofertada_em      TEXT NOT NULL,
    expira_em        TEXT NOT NULL,
    status           TEXT NOT NULL DEFAULT 'PENDENTE'
);

-- Mensagens do WhatsApp/SMS (entrada do paciente e respostas automáticas)
CREATE TABLE IF NOT EXISTS mensagens (
    id           INTEGER PRIMARY KEY,
    paciente_id  INTEGER REFERENCES pacientes(id),
    consulta_id  INTEGER REFERENCES consultas(id),
    direcao      TEXT NOT NULL,          -- ENTRADA | SAIDA
    texto        TEXT NOT NULL,
    intencao     TEXT,
    confianca    REAL,
    acao         TEXT,
    criada_em    TEXT NOT NULL
);

-- AU-03: reenvio do provedor com a mesma Idempotency-Key devolve a mesma resposta, sem repetir o efeito
CREATE TABLE IF NOT EXISTS idempotencia_mensagens (
    chave      TEXT PRIMARY KEY,
    conteudo   TEXT NOT NULL,          -- hash do pedido
    resposta   TEXT NOT NULL,
    criada_em  TEXT NOT NULL
);

-- Fila de trabalho da recepção (o humano no circuito)
CREATE TABLE IF NOT EXISTS tarefas (
    id             INTEGER PRIMARY KEY,
    consulta_id    INTEGER REFERENCES consultas(id),
    paciente_id    INTEGER REFERENCES pacientes(id),
    tipo           TEXT NOT NULL,        -- LIGAR | REMARCAR | RESPONDER
    motivo         TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'ABERTA',
    criada_em      TEXT NOT NULL,
    concluida_em   TEXT,
    concluida_por  TEXT,
    resultado      TEXT
);

CREATE TABLE IF NOT EXISTS usuarios (
    id          INTEGER PRIMARY KEY,
    login       TEXT NOT NULL UNIQUE,
    nome        TEXT NOT NULL,
    perfil      TEXT NOT NULL,
    senha_hash  TEXT NOT NULL,
    sal         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS vinculos_usuario (
    login TEXT PRIMARY KEY REFERENCES usuarios(login),
    paciente_id INTEGER UNIQUE REFERENCES pacientes(id),
    profissional_id INTEGER UNIQUE REFERENCES profissionais(id),
    CHECK ((paciente_id IS NULL) != (profissional_id IS NULL))
);
-- AU-13: o agente comunitário só vê as próprias microáreas
CREATE TABLE IF NOT EXISTS acs_microareas (
    login      TEXT NOT NULL,
    microarea  TEXT NOT NULL,
    PRIMARY KEY (login, microarea)
);

CREATE TABLE IF NOT EXISTS feedback_ia (
    id INTEGER PRIMARY KEY, mensagem_id INTEGER REFERENCES mensagens(id),
    intencao TEXT NOT NULL, ator TEXT NOT NULL, criado_em TEXT NOT NULL
);

-- RNF-AUD-01: trilha somente de inclusão (a API não expõe UPDATE/DELETE)
CREATE TABLE IF NOT EXISTS auditoria (
    id           INTEGER PRIMARY KEY,
    quando       TEXT NOT NULL,
    ator         TEXT NOT NULL,
    acao         TEXT NOT NULL,
    entidade     TEXT NOT NULL,
    entidade_id  INTEGER,
    detalhe      TEXT
);
CREATE TRIGGER IF NOT EXISTS auditoria_sem_update BEFORE UPDATE ON auditoria
BEGIN SELECT RAISE(ABORT, 'auditoria é somente inclusão'); END;
CREATE TRIGGER IF NOT EXISTS auditoria_sem_delete BEFORE DELETE ON auditoria
BEGIN SELECT RAISE(ABORT, 'auditoria é somente inclusão'); END;
"""


def caminho_banco() -> str:
    from .isolamento import caminho_isolado, protecao_ativa
    if protecao_ativa():
        return str(caminho_isolado())
    return os.environ.get("AGENDAUBS_DB", "agendaubs.db")


def conectar(caminho: str | None = None) -> sqlite3.Connection:
    from .isolamento import caminho_isolado, protecao_ativa
    destino = str(caminho_isolado(caminho)) if protecao_ativa() else caminho or caminho_banco()
    somente_existente = os.environ.get("AGENDAUBS_MCP_ENABLED") == "1"
    if somente_existente:
        from pathlib import Path
        destino = Path(destino).as_uri()+"?mode=rw"
    con = sqlite3.connect(destino, uri=somente_existente, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def inicializar(caminho: str | None = None) -> None:
    con = conectar(caminho)
    con.executescript(ESQUEMA)
    from .auth import criar_usuarios_demo, modo_demo
    if modo_demo():
        criar_usuarios_demo(con)
    con.commit()
    con.close()
