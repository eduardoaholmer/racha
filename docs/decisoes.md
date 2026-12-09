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

## ADR 004 — Demonstração com histórico determinístico

**Contexto.** A conta fictícia tinha quatro lançamentos no dia da inicialização. O painel ficava vazio fora daquele mês, e não havia histórico para comparar meses.

**Decisão.** O seed cria nove categorias e 84 lançamentos em seis meses, terminando no mês da inicialização. No mês atual, os dias são comprimidos proporcionalmente até a data de hoje. Os valores são fixos e fictícios.

**Consequências.** Os totais do mês inicial são sempre os mesmos e podem ser conferidos nos testes, na CI e no README. Nenhuma data fica no futuro. Como antes, o seed não altera uma conta de demonstração que já existe.

## ADR 005 — Tokens de tema e gráficos acessíveis

**Contexto.** O front formatava moeda como `R$ 2549.50`, não tinha navegação para celular e usava cores de gráfico sem verificação para daltonismo.

**Decisão.** Centralizar cores, raios e sombras em variáveis CSS com valores próprios para o tema claro e o escuro. O tema segue o sistema até a pessoa escolher, e a escolha fica no `localStorage` por não ser dado sensível. As fontes são servidas pelo app, sem chamadas a serviços externos. As cores de receitas e despesas foram validadas contra os tipos comuns de daltonismo em cada tema, e o gráfico tem legenda, tooltip e uma tabela equivalente. Moeda e datas usam `Intl` em pt-BR, e as datas `YYYY-MM-DD` da API são lidas sem conversão de fuso.

**Consequências.** Novas telas reutilizam os tokens e funcionam nos dois temas sem CSS extra. Trocar a identidade visual exige alterar as variáveis e validar de novo as cores dos gráficos.
