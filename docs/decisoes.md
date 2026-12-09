# Decisões técnicas

## ADR 001 — Inicialização local com migrations

**Contexto.** O PostgreSQL aceitava conexões antes de ter as tabelas. A API podia responder no health check enquanto o login falhava.

**Decisão.** O Compose espera o banco, executa um serviço que aplica migrations e cria os dados de demonstração quando habilitado, e só então inicia a API. O front aguarda a verificação de prontidão da API.

**Consequências.** Uma inicialização com falha aparece no serviço que aplica as migrations. O seed usa uma transação e a restrição de e-mail para preservar uma conta preexistente. O PostgreSQL é acessível pela rede interna do Compose. O front e a API ficam publicados no loopback.

## ADR 002 — Serviços controlam as transações

**Contexto.** As rotas validavam regras de negócio e os módulos de acesso a dados faziam commits. Consultar duplicidade antes de inserir deixava uma janela para gravações concorrentes.

**Decisão.** Rotas recebem e devolvem HTTP. Serviços aplicam regras e controlam commits. Repositórios concentram consultas e gravações. Restrições do banco decidem conflitos concorrentes. A API traduz erros esperados e mantém o campo `detail` dos clientes existentes.

**Consequências.** O contrato de sucesso e o Swagger continuam disponíveis para o próximo front. Um futuro fluxo de importação pode chamar serviços explícitos e terá de definir se confirma um lote inteiro na mesma transação.

## ADR 003 — JWT de curta duração e sessão em memória

**Contexto.** O token era persistido pelo React e a API validava a expiração apenas quando a claim existia.

**Decisão.** Manter o Bearer JWT de 30 minutos com chave configurada por ambiente e claims obrigatórias. Guardar o token em memória no React e manter o bcrypt com salt.

**Consequências.** Recarregar a página ou fechar a aba exige login. Logout descarta o token no cliente e a validade no servidor termina na expiração. As senhas antigas de até 72 bytes continuam compatíveis. Senhas acima desse limite, antes truncadas pelo bcrypt, exigem redefinição para recuperar acesso.
