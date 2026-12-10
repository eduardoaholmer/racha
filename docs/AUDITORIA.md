# Auditoria final (2026-12-10)

Avaliação crítica do estado do projeto ao fim das seis frentes. As notas vão de 0 a 10 e comparam com o que se espera de um serviço pequeno em produção, não de um projeto de estudo. Cada nota cita evidência conferível. Problemas críticos ou importantes encontrados durante a auditoria foram corrigidos e estão listados na seção "Corrigido nesta auditoria".

## Notas

| Dimensão | Nota | Evidência | O que falta para subir |
|---|---|---|---|
| Produto e funcionalidade | **8,5** | Importação com conciliação e desfazer, assistente, automações, avisos, agenda, PWA offline; demo de 4 meses (`scripts/seed_demo.py`) | Usuários reais; extrato em PDF; push testado num aparelho |
| Arquitetura | **8,5** | Monólito modular com fronteiras claras, cálculo em funções puras, filtro único de visibilidade, 8 ADRs com alternativas descartadas | RLS no Postgres como segunda barreira |
| Qualidade de código | **8** | ruff e mypy sem erros (94 módulos); `obrigatorio()` para garantias do modelo; código morto removido | `pipeline.py` grande (~400 linhas); 13 avisos de lint de hot reload no front |
| Testes | **7,5** | 189 testes de backend com Postgres real, 92% de cobertura de linhas; avaliação do assistente em 3 bases; referência do design conferida número a número | Front com só 13 testes unitários; **nenhum teste E2E automatizado** (fluxos de navegador verificados à mão e registrados) |
| Segurança | **7,5** | Isolamento testado, bcrypt, limite de taxa, CSP sem violações, cabeçalhos, segredo forte obrigatório, uploads limitados, dependências sem CVE conhecida (`SECURITY.md`) | Token no `localStorage`; sem revogação de JWT; limite em memória; sem verificação de e-mail |
| Privacidade | **8,5** | Exportação e exclusão de conta, logs com lista de campos permitidos, sem IA ou fontes de terceiros, limpeza local ao sair com proteção da fila | Criptografia do cache offline; trilha de auditoria de acessos |
| Performance | **8,5** | Importação de 5.000 linhas em 3,4 s (era 38 s); Lighthouse 96–100 de performance nas 5 telas medidas, login com LCP 2,3 s (era 6,0 s) | Medir em rede e aparelho reais; benchmark de painéis com muitos meses |
| Acessibilidade | **8** | Lighthouse 100 nas 5 telas; contraste corrigido; `aria-live` no chat; rótulos nos ícones | Teste manual com leitor de tela; navegação só por teclado não foi auditada em todas as telas |
| UX mobile / PWA | **8** | Abas, botão de ação e folhas inferiores; lançamento rápido; share target; offline verificado; aviso de pendências ao sair | Teste de usabilidade com pessoas; instalação no iOS não verificada |
| Operação e observabilidade | **7** | Logs JSON com `X-Request-ID`, 500 sem vazamento, `/saude` e `/pronto`, healthcheck do container, eventos de domínio com duração | Sem métricas agregadas, alertas, tracing nem backup automatizado |
| CI/CD | **7,5** | Workflow com lint, tipos, migrações do zero, `alembic check`, testes, seed, avaliação, auditorias e build da imagem; [verde na primeira execução no GitHub](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/actions/runs/48456961950) (PR #5) | Não há CD (deploy automático) nem ambiente de staging |
| Documentação | **9** | README EN/PT com números verificados, ARCHITECTURE, DATABASE, SECURITY, DEPLOYMENT, TESTING, 8 ADRs, specs e material de carreira | Diagramas de sequência para importação e worker |
| Rigor das métricas | **9** | Toda métrica tem script, condição e data; base cega commitada antes dos ajustes; números "antes" preservados; limitações declaradas | Métricas com dados reais anonimizados |
| Prontidão para produção | **6** | Imagem sem root, migração no boot, segredo validado, plano de deploy | Não publicado; HTTPS e backup não ensaiados; sem recuperação de senha |

**Média simples:** 8,0 (era 7,9 antes de o CI rodar no GitHub).

O projeto está acima do típico para portfólio em arquitetura, rigor e documentação. Os pontos mais fracos são os que dependem de sair da máquina local: deploy, uso real e E2E.

## Corrigido nesta auditoria

| Problema | Gravidade | Como foi achado | Correção |
|---|---|---|---|
| Sair com lançamentos offline pendentes os apagava sem aviso | **Crítico** (perda de dado) | Revisão do texto do SECURITY.md contra o código | Aviso com "Sair mesmo assim"; verificado no Chrome (`8598a4f`) |
| CVEs em starlette, python-multipart, pyjwt e pytest | **Importante** | `pip-audit` | Dependências atualizadas (`5e2cb7d`) |
| 12 colunas e 2 índices divergentes entre models e banco | **Importante** | `alembic check` | Migração `c7a8b9c0d1e2`, testada nos dois sentidos |
| 61 erros de tipo, a maioria `Optional` usado sem checar | **Importante** | `mypy` | `obrigatorio()` e tipagem corrigida (`6e97723`) |
| Sem CSP com token no `localStorage` | **Importante** | Revisão de segurança | CSP estrita, verificada sem violações |
| `/api/docs` aberto em produção | Moderado | Teste da imagem | Só com `DEMO=true` |
| Bundle sem compressão; LCP de 6 s no login | Moderado | Lighthouse | Code splitting e gzip |
| CLS 0,598 na visão geral; 3 textos sem contraste AA | Moderado | Lighthouse | Altura reservada; cores corrigidas |
| 8 das 12 consultas do assistente sem teste executando-as | Moderado | Cobertura (`consultas.py` 51%) | Teste parametrizado com 48 casos (79%) |
| Código morto (`crud/utils.py`) | Baixo | Cobertura 0% | Removido |
| Sugestão de categoria escondida na revisão (celular) | Baixo | Captura de tela | Sugestão vem primeiro |

## Recomendações, em ordem

1. ~~Enviar a branch e ver o CI rodar~~: feito no PR #5, verde na primeira execução.
2. **Publicar a demo** conforme `DEPLOYMENT.md`, com reset diário.
3. **Playwright** para importar → revisar → desfazer, offline → sincronizar e sair com pendências.
4. **Sessão em cookie `HttpOnly` + CSRF** e revogação de token.
5. Testar o push num celular real e a instalação no iOS.
