# Estratégia de testes

Testamos primeiro o que custa caro errar: dinheiro, isolamento entre usuários, idempotência e as decisões automáticas da importação. Não perseguimos porcentagem de cobertura.

## Camadas

| Camada | Ferramenta | Onde | O que cobre |
|---|---|---|---|
| Funções puras | pytest | `backend/tests/test_calculos.py`, `test_datas_dinheiro.py`, `test_importacao_leitura.py`, `test_importacao_inteligencia.py` | arredondamento, divisão, previsão, moradia, parsers, normalização, classificador, conciliação, assinaturas |
| API + banco | pytest + TestClient + Postgres real | demais `backend/tests/test_*.py` | fluxos HTTP, visibilidade, convites, contas fixas, faturas, importação, idempotência |
| Referência | pytest | `test_referencia_canvas.py` | monta pela API o mês do design e confere os números exatos da tela |
| Frontend | vitest (+ fake-indexeddb) | `frontend/src/lib/*.test.js` | formatação, fila offline, contraste de cores, teclado de valores |
| Navegador | Chrome (manual guiado) | — | ver a seção "Verificações no navegador" |

**Banco de teste:** `controle_financeiro_test`, criado sob demanda pelo `conftest.py`. Cada teste roda dentro de uma transação externa com `join_transaction_mode="create_savepoint"` e é desfeito no fim, então os testes não dependem de ordem nem de limpeza.

```bash
docker compose exec backend pytest
docker compose exec frontend npm test
```

## Métricas medidas (não estimadas)

### Categorização — `python -m scripts.avaliar_categorizacao`
Base **fictícia** de 888 linhas, 74 estabelecimentos e 14 categorias, gerada com semente fixa (42) com ruído de extrato real: prefixos, cidades, números de loja, `*`, datas.

| Cenário | Acurácia (1ª sugestão) | Resolvido sem revisão | Precisão quando automático |
|---|---|---|---|
| Estabelecimentos já vistos (70/30) | 100% | 98,1% | 100% |
| Estabelecimentos novos (5 dobras por estabelecimento) | 28,4% | 13,4% | 79,5% |

Leitura honesta:
- A base sintética é limpa, então o 100% mostra que memória e modelo funcionam, não que acertariam 100% em extratos reais.
- O cenário de estabelecimentos novos é o difícil. Ali a decisão de projeto foi **não decidir sozinho** (ADR 0003), e a precisão automática subiu de 57% para 79,5% com calibração.
- Os erros restantes são ambiguidades (`amazon`, `clinica`) que pedem regra do usuário.

### Importação — `python -m scripts.benchmark_importacao`
Pipeline completo (parse → conciliação → categorização → gravação) no Postgres local (Docker Desktop, Windows), histórico de treino de 300 lançamentos:

| Linhas | Antes da otimização | Depois |
|---|---|---|
| 500 | 1.805 ms | 343 ms |
| 1.000 | 5.330 ms | 886 ms |
| 5.000 | 38.060 ms | **3.413 ms (0,68 ms/linha)** |

O "antes" crescia por linha (3,6 → 7,6 ms). As causas, encontradas com cProfile, e as correções estão no ADR 0004.

### Assistente — `python -m scripts.avaliar_assistente`
Perguntas escritas à mão, diferentes das frases de treino (gíria, abreviação, erro de digitação), avaliadas pelo **mesmo caminho de decisão do endpoint** (`decidir`):

| Base | Uso | Intenção | Categoria/estab. | Período |
|---|---|---|---|---|
| Desenvolvimento (88) | análise de erros | 92,0% | 100% | 100% |
| Reservada (31) | escrita antes da 1ª rodada | 93,5% | 100% | 100% |
| Cega (25) | escrita antes da 2ª rodada | **84,0% medida cega** → 88,0% após correção na busca de artigos | 100% | 92,9% |

Histórico e limitações no ADR 0007. `tests/test_assistente.py` tem um piso de acurácia (≥ 88% desenvolvimento, ≥ 80% cega) para pegar regressões.

### Lighthouse — `scripts/lighthouse.mjs`
Build de produção local (`docker-compose.prod.yml`), preset **mobile** do Lighthouse 12 (rede e CPU simuladas), Chrome do Windows. O login é medido a frio; as telas logadas rodam em sequência na mesma sessão, ou seja, **com o cache do service worker já preenchido**. Resultado bruto em `docs/metricas/lighthouse-2026-12-10.json`.

| Tela | Performance | Acessibilidade | Boas práticas | LCP | CLS |
|---|---|---|---|---|---|
| Login (antes) | 64 | 100 | 100 | 6,0 s | 0 |
| Login (depois) | **97** | 100 | 100 | **2,3 s** | 0 |
| Visão geral (antes) | 77 | 96 | 100 | 0,8 s | 0,598 |
| Visão geral (depois) | **100** | **100** | 100 | 0,8 s | **0,058** |
| Transações (depois) | 96 | 100 | 100 | 0,7 s | 0,002 |
| Pergunte (depois) | 100 | 100 | 100 | 0,7 s | 0,004 |
| Importar (depois) | 99 | 100 | 100 | 0,8 s | 0 |

O que mudou entre as duas medições:

- divisão do bundle por rota (o inicial caiu de cerca de 760 KB para 320 KB, ou 99 KB com gzip);
- gzip no servidor;
- altura reservada nos cards enquanto carregam;
- três correções de contraste.

O SEO das telas logadas fica em 63 porque o `robots.txt` bloqueia a indexação delas de propósito.

### Testes automatizados
- Backend: **189 testes** (em 2026-12-10), cerca de 2 min com Postgres real; **92% de cobertura de linhas** (pytest-cov, medida avulsa, não está no CI). `ruff` e `mypy` sem erros nos 94 módulos. Inclui um teste que executa as 12 consultas do assistente com 4 combinações de entidades.
- Frontend: **13 testes** (vitest). `oxlint` sem erros; 13 avisos `only-export-components`, que afetam só o hot reload.
- CI (`.github/workflows/ci.yml`) roda tudo isso, mais migrações do zero, `alembic check`, seed da demo, avaliação do assistente, `pip-audit`, `npm audit` e build da imagem. [Primeira execução no GitHub](https://github.com/eduardoaholmer/sistema-de-controle-financeiro/actions/runs/48456961950) (PR #5): os três jobs passaram (backend 3 min 29 s, frontend 19 s, imagem 43 s).

## Verificações no navegador (Chrome, dados fictícios)

- **PWA offline:** backend parado → Visão geral abre do cache do SW; lançamento feito offline aparece como "1 pendente"; ao voltar a rede, dois eventos `online` seguidos geram **um** registro no banco (`client_id` idempotente).
- **Share target:** POST multipart em `/compartilhar` → SW guarda o arquivo → `/importar?compartilhado=1` abre com o arquivo selecionado → importação concilia salário e Pix do casal.
- **Celular:** 390 px sem rolagem horizontal, barra de abas, folhas inferiores.
- **Privacidade:** sair apaga caches de dados da API, perfil e fila.
- **Importação:** desfazer e reimportar; o condomínio já pago é reconhecido como duplicado.
- **Imagem de produção:** sobe saudável, migra no boot, roda sem root, serve o SPA com fallback; CSP sem violações nas telas principais.
- **Sair com pendências:** API parada → lançamento na fila → "Sair" mostra o aviso e não apaga a fila; API de volta → enviado uma vez.
