# Fachada FHIR

**Não se declara conformidade com FHIR R4.** A validação estrutural usa a biblioteca `fhir.resources` com modelos **R4B**, enquanto o `CapabilityStatement` declara `4.0.1` (R4). São versões diferentes. O validador oficial da HL7 não foi executado, nem houve teste contra perfis da RNDS.

| Recurso | Interações | Observação |
|---|---|---|
| Patient | read | só CNS como identificador (CPF não é exposto); leitura auditada |
| Practitioner | read | |
| Schedule | read | uma por profissional |
| Slot | read, search-type (`date`) | `read` acrescentado: o Appointment já referenciava `Slot/{id}` |
| Appointment | read, search-type (`date`, `status`) | inclui a lista de espera como `waitlist` (`espera-{id}`) |
| CapabilityStatement | `/fhir/metadata` | público |

Correções: o `CapabilityStatement` declara apenas o que as rotas atendem; oferta vencida não aparece como `busy-tentative`; item de espera atendido deixa de ser `waitlist`.

Mapeamento de status: o da seção 7.5 do SRS (`booked`, `fulfilled`, `noshow`, `cancelled`).

Acesso: somente GET; perfis `gerente`, `recepcao` e `integracao`.

Testes: `tests/test_fhir.py` e os casos FHIR de `tests/test_api.py`.

## Limitações

- `Appointment.priority` usa a prioridade interna (1 = maior), cuja escala não foi mapeada para nenhum perfil.
- Horários com deslocamento fixo `-03:00`.
- Sem paginação nos `Bundle`.
- URI do CNS é provisória (`AGENDAUBS_CNS_SYSTEM`).
- A busca ampla por data entrega todos os agendamentos do dia ao integrador, sem recorte por finalidade.
