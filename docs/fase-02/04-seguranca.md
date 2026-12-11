# 02.3 — Segurança

Antes das correções: 33 testes falharam e 11 passaram ([seguranca-red.txt](evidencias/seguranca-red.txt)).

| Achado | Correção | Testes |
|---|---|---|
| AU-03 mensagens de números diferentes na mesma tarefa | deduplicação considera o motivo (telefone e texto) quando não há consulta; `Idempotency-Key` para reenvios do provedor | `test_mensagens.py` |
| AU-04 logins simultâneos derrubavam requisições | o hash PBKDF2 é calculado sem trava de escrita; só a gravação curta passa em fila no processo. O custo do hash **não** foi reduzido | `test_login_concorrente.py` |
| AU-05 segredo público | sem segredo fixo; demonstração gera um aleatório; fora dela exige 32+ caracteres e recusa os valores publicados; `.env.example` | `test_seguranca_auth.py` |
| AU-06 contas de teste fora da demonstração | demonstração só com `AGENDAUBS_DEMO=1`; senhas de demonstração recusadas fora dela; Compose publica em `127.0.0.1` com `DEMO=0` | idem |
| AU-08 `/demo/seed` anônimo | exige gerente e modo demonstração | idem |
| AU-09 força bruta | 5 falhas em 15 min → 429 com `Retry-After`; usuário inexistente paga o mesmo custo | idem |
| AU-10 oferta vencida prendia a vaga | expiração também nas leituras e no agendamento | `test_ofertas.py` |
| AU-11 emergências sem orientação | detector próprio, tarefa urgente, orientação com canais oficiais | `test_emergencia.py` |

Tokens adulterados, expirados e malformados são recusados (testes em `test_seguranca_auth.py`).

## Emergência e apoio emocional

- Fontes consultadas em 10/12/2026: [SAMU 192](https://www.gov.br/saude/pt-br/composicao/saes/samu-192), [CVV](https://cvv.org.br/) e [Ministério da Saúde, prevenção do suicídio](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao).
- O texto diferencia emergência (192, UPA, pronto-socorro) de apoio emocional (CVV 188).
- **Não** afirma que equipe foi acionada: diz que a mensagem foi marcada como urgente e que a recepção só a verá ao consultar a fila. Se o banco falhar, a orientação é entregue dizendo que não foi possível avisar.

## Autorização por rota

Varredura das 49 operações com cada perfil: sem login respondem apenas `auth/login`, o link de confirmação (GET e POST, protegido por token aleatório) e `fhir/metadata`.

## Proteções adicionais

CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy`, `Cache-Control: no-store`, `X-Request-ID` validado, logs sem token, leitura de cadastro auditada, ACS limitado à própria microárea.

## Não coberto

- Limite de requisições no link público (RNF-SEC-04, parte).
- TLS e cifra em repouso (RNF-SEC-01).
- CSP ainda permite `unsafe-inline`, porque as telas usam script no próprio HTML.
- O bloqueio por tentativas pode ser usado para impedir o acesso de um login específico.
- Varredura de vulnerabilidades de dependências **não executada**: as ferramentas consultam serviços externos com a lista do projeto, o que não foi autorizado.
- Sem teste de intrusão independente.
