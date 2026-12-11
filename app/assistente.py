"""Assistente administrativo: recuperação local e respostas baseadas em dados.
Nunca executa mutações. Não envia o histórico pessoal ao modelo generativo.
"""
import json, os, re, sqlite3
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from urllib.request import Request,urlopen
from sklearn.feature_extraction.text import TfidfVectorizer
from . import regras as R
from .ia import normalizar, interpretar

@lru_cache(maxsize=1)
def base():
    dados=json.loads((Path(__file__).parent.parent/'knowledge'/'faq.json').read_text(encoding='utf-8'))
    vet=TfidfVectorizer(preprocessor=normalizar,ngram_range=(1,2))
    mat=vet.fit_transform([d['perguntas'] for d in dados])
    return dados,vet,mat

def responder_historico(texto: str, con: sqlite3.Connection, paciente_id: int,
                        agora: datetime) -> dict[str, object] | None:
    t=normalizar(texto)
    pede_contagem=bool(re.search(r'\b(?:quantos?|quantas?|quantidade|numero)\b',t))
    fala_de_consulta=bool(re.search(r'\b(?:consultas?|agendamentos?|atendimentos?)\b',t))
    fala_de_vezes=bool(re.search(r'\bvezes?\b',t))
    fala_de_presenca=bool(re.search(r'\b(?:fui|compareci|comparecimento|estive|presente)\b',t))
    fala_de_falta=bool(re.search(r'\b(?:falt\w*|nao compareci|nao fui)\b',t))
    fala_de_proxima=bool(re.search(r'\bproxim\w*\b',t))

    if fala_de_consulta and fala_de_proxima:
        consulta=con.execute(
            """SELECT v.inicio,c.status,p.nome AS profissional,p.tipo AS tipo_profissional
               FROM consultas c JOIN vagas v ON v.id=c.vaga_id
               JOIN profissionais p ON p.id=v.profissional_id
               WHERE c.paciente_id=? AND c.status IN (?,?) AND v.inicio>?
               ORDER BY v.inicio LIMIT 1""",
            (paciente_id,*R.ATIVOS,agora.isoformat()),
        ).fetchone()
        if consulta:
            inicio=datetime.fromisoformat(consulta['inicio'])
            tipo={'medico':'clínica geral','enfermeiro':'enfermagem',
                  'dentista':'odontologia'}[consulta['tipo_profissional']]
            resposta=(f"Sua próxima consulta está marcada para {inicio:%d/%m/%Y} "
                      f"às {inicio:%H:%M} ({tipo}), com {consulta['profissional']}.")
            dados={'inicio':consulta['inicio'],'status':consulta['status'],
                   'profissional':consulta['profissional'],
                   'tipo_profissional':consulta['tipo_profissional']}
        else:
            resposta="Não encontrei consulta futura agendada ou confirmada no seu histórico."
            dados=None
        return {'resposta':resposta,'consulta':dados,'acao':'consultas',
                'fontes':['Histórico de consultas'],'modo':'dados_pessoais'}

    if pede_contagem and fala_de_falta and (fala_de_consulta or fala_de_vezes):
        quantidade=con.execute(
            """SELECT COUNT(*) FROM consultas c JOIN vagas v ON v.id=c.vaga_id
               WHERE c.paciente_id=? AND c.status=? AND v.inicio<=?""",
            (paciente_id,R.FALTOU,agora.isoformat()),
        ).fetchone()[0]
        resposta=("Não encontrei faltas registradas no seu histórico." if not quantidade else
                  f"No seu histórico, há {quantidade} falta{'s' if quantidade != 1 else ''} registrada"
                  f"{'s' if quantidade != 1 else ''}.")
        return {'resposta':resposta,'quantidade':quantidade,'acao':'consultas',
                'fontes':['Histórico de consultas'],'modo':'dados_pessoais'}

    if pede_contagem and (fala_de_consulta or fala_de_vezes) and fala_de_presenca:
        quantidade=con.execute(
            """SELECT COUNT(*) FROM consultas c JOIN vagas v ON v.id=c.vaga_id
               WHERE c.paciente_id=? AND c.status=? AND v.inicio<=?""",
            (paciente_id,R.COMPARECEU,agora.isoformat()),
        ).fetchone()[0]
        if quantidade:
            consulta='consulta registrada' if quantidade==1 else 'consultas registradas'
            resposta=f"No seu histórico, há {quantidade} {consulta} como comparecimento."
        else:
            resposta="Não encontrei consultas registradas como comparecimento no seu histórico."
        return {'resposta':resposta,'quantidade':quantidade,'acao':'consultas',
                'fontes':['Histórico de consultas'],'modo':'dados_pessoais'}
    return None

def orientar(texto):
    t=normalizar(texto)
    if re.search(r'\b(dor|febre|sintoma|remedio|medicamento|diagnostico|prescricao|sangramento|falta de ar|urgencia|emergencia|posso tomar|dipirona|paracetamol|ibuprofeno)\b',t):
        return {'resposta':'Não faço avaliação clínica. Procure um profissional de saúde. Em emergência, ligue 192.','acao':None,'fontes':[],'modo':'seguranca'}
    dados,vet,mat=base()
    scores=(mat @ vet.transform([texto]).T).toarray().ravel()
    i=int(scores.argmax())
    if scores[i]>=0.23:
        d=dados[i]; resposta=d['resposta']; modo='recuperacao'
        # Envia apenas texto institucional, sem mensagem ou identificação do paciente.
        if os.getenv('AGENDAUBS_LLM','0')=='1' and os.getenv('AGENDAUBS_LLM_MODEL'):
            try:
                req=Request('http://127.0.0.1:1234/v1/chat/completions',data=json.dumps({'model':os.environ['AGENDAUBS_LLM_MODEL'],'messages':[{'role':'system','content':'Reescreva o texto institucional em linguagem simples, sem adicionar fatos, instruções clínicas ou promessas.'},{'role':'user','content':resposta}],'temperature':0,'max_tokens':180}).encode(),headers={'Content-Type':'application/json'})
                with urlopen(req,timeout=5) as f: sugestao=json.load(f)['choices'][0]['message']['content']
                # Texto oficial continua visível; geração é apenas uma sugestão de leitura.
                return {'resposta':resposta,'sugestao_ia':sugestao[:1000],'acao':d.get('acao'),'fontes':[d['fonte']],'modo':'rag_local'}
            except Exception: pass
        return {'resposta':resposta,'acao':d.get('acao'),'fontes':[d['fonte']],'modo':modo}
    if re.search(r'\b(agendar|marcar|marcacao|horario|vaga)\b',t):
        return {'resposta':'Escolha o atendimento e o dia. O sistema mostra somente vagas disponíveis.','acao':'agendar','fontes':['Manual do EloSaúde'],'modo':'orientacao'}
    leitura=interpretar(texto)
    if leitura['intencao'] in ('confirmar','cancelar','remarcar'):
        return {'resposta':'Escolha a consulta na sua lista e confirme a ação desejada.','acao':'consultas','fontes':['Manual do EloSaúde'],'modo':'classificador'}
    return {'resposta':'Não encontrei uma orientação segura na base. Procure a recepção para esclarecer sua dúvida.','acao':None,'fontes':[],'modo':'fallback'}
