from datetime import datetime
import pytest
from fastapi.testclient import TestClient
from app import auth
from app.main import app, relogio
from app.assistente import orientar

@pytest.fixture
def portal(tmp_path, monkeypatch):
    monkeypatch.setenv('AGENDAUBS_DB',str(tmp_path/'portal.db'))
    monkeypatch.setenv('AGENDAUBS_DEMO','1')
    monkeypatch.setenv('AGENDAUBS_AUTO_SEED','0')
    monkeypatch.setenv('AGENDAUBS_WORKER','0')
    app.dependency_overrides[relogio]=lambda:datetime(2027,1,11,8)
    with TestClient(app) as c:
        gerente={'Authorization':'Bearer '+auth.emitir_token('gerente','gerente')[0]}   # AU-08
        assert c.post('/api/v1/demo/seed',headers=gerente).status_code==200
        def entrar(login):
            r=c.post('/api/v1/auth/login',json={'login':login,'senha':login+'123'})
            assert r.status_code==200,r.text
            return {'Authorization':'Bearer '+r.json()['token']}
        yield c,entrar('paciente'),entrar('paciente2'),entrar('gerente'),entrar('profissional')
    app.dependency_overrides.clear()

def test_portal_isolamento(portal):
    c,p,p2,g,pr=portal
    cs=c.get('/api/v1/portal/consultas',headers=p).json()
    outras=c.get('/api/v1/portal/consultas',headers=p2).json()
    assert cs and outras and not set(x['id'] for x in cs)&set(x['id'] for x in outras)
    assert 'token' not in cs[0]
    assert c.post(f"/api/v1/portal/consultas/{outras[0]['id']}/acao",json={'acao':'cancelar'},headers=p).status_code==404
    assert c.get('/api/v1/pacientes',headers=p).status_code==403
    assert c.get('/api/v1/portal/consultas',headers=g).status_code==403

def test_remarcacao_transacional(portal):
    c,p,p2,g,pr=portal
    cs=c.get('/api/v1/portal/consultas',headers=p).json()
    antiga=next(x for x in cs if x['status']=='AGENDADA')
    vagas=c.get('/api/v1/portal/vagas?data=2027-01-12&tipo=medico',headers=p).json()
    assert vagas
    path=f"/api/v1/portal/consultas/{antiga['id']}/remarcacao"
    assert c.post(path,json={'vaga_id':999999},headers=p).status_code==404
    assert c.get(f"/api/v1/consultas/{antiga['id']}",headers=g).json()['status']=='AGENDADA'
    r=c.post(path,json={'vaga_id':vagas[0]['id']},headers=p)
    assert r.status_code==200,r.text
    assert r.json()['vaga_id']==vagas[0]['id']
    assert c.get(f"/api/v1/consultas/{antiga['id']}",headers=g).json()['status']=='CANCELADA'

def test_portal_agenda_e_lista(portal):
    c,p,p2,g,pr=portal
    vs=c.get('/api/v1/portal/vagas?data=2027-01-12&tipo=dentista',headers=p).json()
    assert vs
    r=c.post('/api/v1/portal/consultas',json={'vaga_id':vs[0]['id']},headers=p)
    assert r.status_code==201,r.text
    assert c.post('/api/v1/portal/consultas',json={'vaga_id':vs[0]['id']},headers=p2).status_code==409
    assert c.post('/api/v1/portal/lista-espera',json={'tipo_profissional':'enfermeiro'},headers=p).status_code==201
    assert c.get('/api/v1/portal/lista-espera',headers=p).json()[0]['tipo_profissional']=='enfermeiro'
    a=c.get('/api/v1/profissional/agenda?data=2027-01-13',headers=pr)
    assert a.status_code==200 and all(x['tipo_profissional']=='medico' for x in a.json())
    assert c.get('/api/v1/profissional/agenda?data=2027-01-13',headers=p).status_code==403

def test_assistente(portal,monkeypatch):
    monkeypatch.setenv('AGENDAUBS_LLM','0')
    c,p,*_=portal
    r=c.post('/api/v1/portal/assistente',json={'texto':'como agendar consulta'},headers=p).json()
    assert r['acao']=='agendar' and r['fontes']
    r=c.post('/api/v1/portal/assistente',
             json={'texto':'quantos atendimentos compareci? estou com febre'},headers=p).json()
    assert r['modo']=='seguranca'
    assert orientar('Estou com febre')['modo']=='seguranca'
    assert orientar('xyzqwp')['modo']=='fallback'

def test_assistente_conta_apenas_consultas_comparecidas_do_paciente(portal):
    c,p,p2,*_=portal
    agora=datetime(2027,1,11,8)
    for auth in (p,p2):
        historico=c.get('/api/v1/portal/consultas',headers=auth).json()
        esperado=sum(x['status']=='COMPARECEU' and datetime.fromisoformat(x['inicio'])<=agora
                     for x in historico)
        assert esperado>0
        r=c.post('/api/v1/portal/assistente',json={'texto':'quantos agendamentos eu fui'},
                 headers=auth).json()
        assert r['modo']=='dados_pessoais' and r['quantidade']==esperado
        assert r['acao']=='consultas' and r['fontes']==['Histórico de consultas']
        assert str(esperado) in r['resposta']

def test_assistente_responde_proxima_consulta_do_paciente(portal):
    c,p,p2,*_=portal
    agora=datetime(2027,1,11,8)
    for auth in (p,p2):
        historico=c.get('/api/v1/portal/consultas',headers=auth).json()
        futuras=sorted((x for x in historico if x['status'] in ('AGENDADA','CONFIRMADA')
                        and datetime.fromisoformat(x['inicio'])>agora),key=lambda x:x['inicio'])
        assert futuras
        r=c.post('/api/v1/portal/assistente',
                 json={'texto':'qual é minha próxima consulta?'},headers=auth).json()
        assert r['modo']=='dados_pessoais'
        assert r['consulta']['inicio']==futuras[0]['inicio']
        assert r['consulta']['status']==futuras[0]['status']
        assert r['acao']=='consultas'

def test_assistente_conta_faltas_apenas_do_paciente(portal):
    c,p,p2,*_=portal
    agora=datetime(2027,1,11,8)
    for auth in (p,p2):
        historico=c.get('/api/v1/portal/consultas',headers=auth).json()
        esperado=sum(x['status']=='FALTOU' and datetime.fromisoformat(x['inicio'])<=agora
                     for x in historico)
        r=c.post('/api/v1/portal/assistente',json={'texto':'quantas vezes faltei?'},
                 headers=auth).json()
        assert r['modo']=='dados_pessoais' and r['quantidade']==esperado
        if esperado:
            assert str(esperado) in r['resposta']
        else:
            assert r['resposta']=='Não encontrei faltas registradas no seu histórico.'
