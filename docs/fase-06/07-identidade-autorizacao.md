# Identidade e autorização

A conexão stdio não prova identidade. O bootstrap da demonstração obtém token pelo serviço `acesso.autenticar` com senha aleatória da conta sintética e segredo efêmero. O servidor recebe apenas o token e o segredo necessários ao contexto isolado; não recebe senha, identidade escolhida por LLM ou perfil como prova.

Antes de listar ou executar, valida assinatura/expiração pela autenticação existente, existência do login e igualdade entre perfil assinado e perfil atual em usuarios. Perfis aceitos: paciente, profissional e gerente. Alteração do perfil no banco invalida uma sessão já aberta; catálogo antigo não mantém autorização.

O executor repete autorização por ferramenta; LeiturasControladas repete política e resolve vínculo por login em cada consulta. IDs de terceiros, perfil e login adicionais são rejeitados pelos schemas. Não há troca automática de sessão entre usuários; conexões distintas têm token, contador e conjunto de repetições próprios.

Segredo/token permanecem somente na memória e no ambiente do subprocesso autorizado. O SO e o operador local são parte da fronteira de confiança: alguém com controle do processo/conta local pode inspecionar esse ambiente. Não é identidade institucional, OAuth remoto ou proteção contra administrador local. Contexto real/produção permanece bloqueado por Gate C.

Falha na validação impede abertura de serviço pessoal/gerencial. Tokens expirados, adulterados, perfil assinado divergente do banco, login inexistente e perfil não habilitado têm regressões específicas. Nenhuma credencial é ferramenta ou parte de outputSchema.

