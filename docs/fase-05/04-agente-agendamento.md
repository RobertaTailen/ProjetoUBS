# Agente de agendamento

Consulta acesso ao atendimento por cinco leituras existentes. Usa o Intelligent Router para seleção, extração conservadora e schemas existentes para parâmetros. Profissional só acessa a própria agenda; paciente só vê vínculo próprio. Não cria, confirma, cancela, remarca ou aceita ofertas.

Pedidos de escrita orientam aos formulários convencionais. Datas inválidas, ambíguas, filtros não suportados ou indisponibilidade produzem esclarecimento/fallback. Vagas não reservam nem expiram ofertas. Resultados são snapshots mínimos e limitados; não prometem disponibilidade futura.

Consultas próprias por data requerem cuidado: filtrar uma lista truncada não permite concluir ausência. A implementação deve recusar conclusões sobre recortes incompletos e preservar esse limite em testes. A agenda profissional já possui data explícita no contrato anterior.
