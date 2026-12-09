# Roadmap do Nexo

Proposta para evoluir o Sistema de Controle Financeiro. A referência atual é a API FastAPI, com os contratos publicados em `/openapi.json` e as [decisões de engenharia](decisoes.md). As entregas abaixo são futuras.

## 1. Trocar o cliente web por Next.js e TypeScript

Usar o design do repositório separado como referência visual. Antes da migração, relacionar cada tela ao fluxo atual e aos endpoints que ela consome. Começar pela conta de demonstração para comparar resultados com os mesmos lançamentos.

1. Criar o cliente HTTP tipado a partir dos schemas do OpenAPI. Preservar as datas no formato `YYYY-MM-DD` e os valores monetários decimais no transporte.
2. Integrar login e sessão. No primeiro corte, manter o Bearer token em memória no navegador. Uma sessão persistente com cookie HttpOnly exigiria avaliar proteção contra CSRF e definir quais chamadas passam pelo servidor Next.js.
3. Migrar categorias e transações, incluindo erros de validação, conflitos e expiração. Em seguida, integrar o filtro mensal e os três endpoints do dashboard.
4. Publicar uma prévia com uma origem CORS explícita. Testar uma conta vazia e a conta fictícia, comparar saldo e histórico e só então trocar o endereço do front. Manter a versão anterior disponível para reversão durante a troca.

**Critério de aceite.** Uma pessoa consegue cadastrar, editar e excluir um lançamento no novo cliente. O dashboard reflete o mesmo saldo da API, e uma segunda conta só enxerga os próprios dados.

## 2. Sugerir categorias na importação de extratos

Começar com um formato delimitado, por exemplo CSV com data, descrição e valor. O parser da API normaliza datas e valores e sinaliza linhas ambíguas. A pessoa revisa essas linhas antes da classificação. O modelo recebe descrições minimizadas, um identificador temporário por linha e as categorias compatíveis daquela conta.

**Contrato proposto.** Cada sugestão contém uma linha conhecida e uma categoria permitida. O valor `null` solicita classificação manual. O exemplo usa identificadores fictícios.

```json
{
  "sugestoes": [
    { "linha_id": "linha-1", "categoria_id": 12 },
    { "linha_id": "linha-2", "categoria_id": null }
  ]
}
```

1. **Preparar.** Exibir uma prévia com as linhas aceitas e os erros de leitura. Pedir autorização antes de enviar descrições a um provedor externo. Omitir CPF, conta bancária, saldo e arquivo bruto do pedido ao modelo. Tratar o texto do extrato como dado e usar o modelo apenas para sugerir uma categoria.
2. **Sugerir.** Validar a resposta com um schema Pydantic. Conferir linha, proprietário e tipo de categoria no servidor. Encaminhar sugestões inválidas ou ausentes para revisão manual. Manter datas e valores provenientes do parser.
3. **Confirmar.** Apresentar cada lançamento com data, valor e categoria editável. Permitir descartar linhas ou cancelar. Somente a ação explícita de confirmar grava as transações selecionadas. Revalidar as categorias e usar uma transação de banco para o lote, com chave de idempotência vinculada ao usuário para evitar duplicação em caso de reenvio.

**Critério de aceite.** Com um extrato fictício, cancelar deixa o saldo intacto. Uma resposta inválida do modelo permite continuar manualmente. Repetir a mesma confirmação produz um único conjunto de lançamentos. Os testes da integração usam respostas controladas, sem cobrança por execução da CI.

## 3. Hospedar a demonstração com custo baixo

Uma composição candidata para tráfego de portfólio é Vercel para o Next.js, Render para a API e Neon para o PostgreSQL. A meta de custo recorrente zero depende das cotas vigentes e do consumo real. A inferência de IA tem orçamento separado.

| Componente | Proposta e condição operacional |
| --- | --- |
| Front | Avaliar o plano Hobby da Vercel para a demonstração. Usar o endereço HTTPS da API e revisar os limites e os termos ao mudar o perfil de uso. [Plano Hobby](https://vercel.com/docs/plans/hobby) |
| API | Publicar o Dockerfile do back-end em um Web Service Free do Render. A instância adormece após 15 minutos sem tráfego e o primeiro acesso pode demorar. O sistema de arquivos é efêmero. [Plano gratuito do Render](https://render.com/docs/free) |
| Banco | Usar PostgreSQL gerenciado no plano Free do Neon, com TLS. Conferir cotas de armazenamento, computação e transferência, além da janela de restauração, antes de usar dados reais. [Planos do Neon](https://neon.com/pricing) |

**Ordem de publicação.** Criar um banco de demonstração, configurar `DATABASE_URL` com TLS e gerar uma `SECRET_KEY` exclusiva. Aplicar Alembic uma vez por versão em uma tarefa de release com acesso ao banco. Publicar a API, conferir `/health/ready`, publicar o front e liberar sua origem em `CORS_ORIGINS`. Usar dados fictícios e uma conta dedicada a demonstrações. Validar login, lançamento e saldo pelo endereço público.

**Controle de custo.** Começar com a importação manual disponível e habilitar o modelo por configuração. Limitar tamanho do arquivo, linhas por lote e chamadas por usuário. Definir um orçamento de inferência e interromper novas chamadas quando ele se esgotar. Se a espera pelo primeiro acesso prejudicar as entrevistas, avaliar o menor plano de API com instância ativa. Revisar preços e condições na data da publicação.
