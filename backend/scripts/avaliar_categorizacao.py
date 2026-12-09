"""Mede a categorização numa base fictícia, rotulada e reproduzível (semente fixa).

Uso: docker compose exec backend python -m scripts.avaliar_categorizacao

Gera descrições no estilo de extrato brasileiro (prefixos, cidades, números de loja, `*`,
datas) para estabelecimentos fictícios de 14 categorias e avalia dois cenários:

1. **Estabelecimentos conhecidos:** divisão aleatória 70/30 das linhas. Mede o caso comum,
   em que o casal já categorizou aquele lugar antes.
2. **Estabelecimentos novos:** validação cruzada agrupada por estabelecimento (5 dobras).
   Nenhum estabelecimento do teste aparece no treino, então só o modelo (Naive Bayes) pode
   acertar, pelos termos em comum ("posto", "farmacia", "supermercado"...). Mede generalização.

Métricas: acurácia da 1ª sugestão; cobertura automática (fração com confiança ≥ 0,80);
precisão das decisões automáticas (o que importa: errar sozinho é pior que pedir revisão).
"""
import random
import sys
from dataclasses import dataclass

from app.importacao.classificador import LIMIAR_AUTOMATICO, Categorizador, Exemplo
from app.importacao.normalizacao import chave_estabelecimento, normalizar_descricao

SEMENTE = 42

ESTABELECIMENTOS = {
    "Mercado": ["SUPERMERCADO BOM PRECO", "SUPERMERCADO ECONOMIA", "ATACADAO DO POVO", "HORTIFRUTI VERDE VIDA", "MERCADO SAO JORGE", "EMPORIO NATURAL", "SUPERMERCADO FAMILIA"],
    "Delivery": ["IFOOD *PIZZARIA NAPOLI", "IFOOD *SUSHI ZEN", "IFOOD *BURGER HOUSE", "RAPPI *RESTAURANTE", "ZE DELIVERY", "IFOOD *ACAI DA PRAIA"],
    "Transporte": ["UBER *TRIP", "99 *POP", "UBER *TRIP HELP", "METRO RECARGA", "CABIFY", "ESTACIONAMENTO CENTRO"],
    "Combustível": ["POSTO IPIRANGA AV BRASIL", "POSTO SHELL CENTRO", "POSTO PETROBRAS BR", "AUTO POSTO JARDIM", "POSTO ALE RODOVIA"],
    "Farmácia": ["DROGARIA SAO PAULO", "DROGASIL", "FARMACIA PAGUE MENOS", "DROGARIA PACHECO", "FARMACIA POPULAR"],
    "Restaurantes": ["RESTAURANTE SABOR CASEIRO", "CHURRASCARIA GAUCHA", "PADARIA PAO QUENTE", "CAFETERIA GRAO", "LANCHONETE DO ZE", "RESTAURANTE MAR AZUL"],
    "Streaming": ["NETFLIX.COM", "SPOTIFY", "DISNEY PLUS", "AMAZON PRIME", "HBO MAX", "YOUTUBE PREMIUM"],
    "Saúde": ["CLINICA SORRISO", "LABORATORIO EXAMES", "CONSULTORIO DR SILVA", "HOSPITAL CENTRAL", "FISIOTERAPIA MOVER"],
    "Educação": ["UDEMY", "ALURA CURSOS", "LIVRARIA CULTURA", "ESCOLA DE IDIOMAS", "PAPELARIA ESCOLAR"],
    "Lazer": ["CINEMARK", "INGRESSO RAPIDO", "BOLICHE CENTER", "PARQUE AQUATICO", "TEATRO MUNICIPAL"],
    "Compras online": ["MERCADOLIVRE", "AMAZON BR", "SHOPEE", "MAGALU", "ALIEXPRESS"],
    "Pets": ["PETZ", "COBASI", "PET SHOP AMIGO", "CLINICA VETERINARIA BICHO"],
    "Vestuário": ["RENNER", "C&A MODAS", "RIACHUELO", "ZARA BRASIL", "LOJA DE CALCADOS PASSO"],
    "Academia": ["SMART FIT", "ACADEMIA CORPO", "BLUEFIT", "CROSSFIT BOX"],
}

PREFIXOS = ["", "", "COMPRA NO DEBITO - ", "COMPRA CARTAO ", "PAG*", "PIX ENVIADO - ", "PAGTO "]
SUFIXOS = ["", "", " SAO PAULO", " BRA", " RJ", " LJ 0{n}", " {d}/12", " 000{n}{n}{n}"]


@dataclass(frozen=True)
class Linha:
    descricao: str
    estabelecimento_real: str
    categoria: str


def gerar_base(rng: random.Random, por_estabelecimento: int = 12) -> list[Linha]:
    linhas = []
    for categoria, nomes in ESTABELECIMENTOS.items():
        for nome in nomes:
            for _ in range(por_estabelecimento):
                n, d = rng.randint(1, 9), rng.randint(1, 28)
                texto = rng.choice(PREFIXOS) + nome + rng.choice(SUFIXOS).format(n=n, d=d)
                linhas.append(Linha(texto, nome, categoria))
    rng.shuffle(linhas)
    return linhas


def _exemplo(linha: Linha, ids: dict[str, int]) -> Exemplo:
    n = normalizar_descricao(linha.descricao)
    return Exemplo(n, chave_estabelecimento(n), ids[linha.categoria])


def avaliar(treino: list[Linha], teste: list[Linha], ids: dict[str, int]) -> dict:
    nomes = {v: k for k, v in ids.items()}
    cat = Categorizador([_exemplo(l, ids) for l in treino], nomes)
    classes = set(ids.values())
    acertos = top3 = automaticas = acertos_auto = 0
    for linha in teste:
        n = normalizar_descricao(linha.descricao)
        s = cat.sugerir(n, chave_estabelecimento(n), classes)
        certo = s.categoria_id == ids[linha.categoria]
        acertos += certo
        top3 += ids[linha.categoria] in (s.categoria_id, *s.alternativas)
        if s.confianca >= LIMIAR_AUTOMATICO:
            automaticas += 1
            acertos_auto += certo
    total = len(teste)
    return {
        "linhas_teste": total,
        "acuracia": acertos / total,
        "acuracia_top3": top3 / total,
        "cobertura_automatica": automaticas / total,
        "precisao_automatica": acertos_auto / automaticas if automaticas else 0.0,
    }


def main() -> None:
    rng = random.Random(SEMENTE)
    base = gerar_base(rng)
    ids = {c: i for i, c in enumerate(ESTABELECIMENTOS, start=1)}

    corte = int(len(base) * 0.7)
    conhecidos = avaliar(base[:corte], base[corte:], ids)

    nomes = sorted({l.estabelecimento_real for l in base})
    rng.shuffle(nomes)
    dobras = [set(nomes[i::5]) for i in range(5)]
    resultados = [avaliar([l for l in base if l.estabelecimento_real not in d], [l for l in base if l.estabelecimento_real in d], ids) for d in dobras]
    novos = {k: sum(r[k] for r in resultados) / len(resultados) for k in ("acuracia", "acuracia_top3", "cobertura_automatica", "precisao_automatica")}
    novos["linhas_teste"] = sum(r["linhas_teste"] for r in resultados)

    print(f"Base fictícia: {len(base)} linhas, {len(nomes)} estabelecimentos, {len(ids)} categorias (semente {SEMENTE})")
    for titulo, r in (("Estabelecimentos conhecidos (70/30)", conhecidos), ("Estabelecimentos novos (5 dobras por estabelecimento)", novos)):
        print(f"\n{titulo} — {r['linhas_teste']} linhas de teste")
        print(f"  acurácia da 1ª sugestão:   {r['acuracia']:.1%}")
        print(f"  certa entre as 3 opções:   {r['acuracia_top3']:.1%}  (o que a tela de revisão mostra)")
        print(f"  cobertura automática:      {r['cobertura_automatica']:.1%}  (confiança ≥ {LIMIAR_AUTOMATICO:.2f})")
        auto = f"{r['precisao_automatica']:.1%}" if r["cobertura_automatica"] else "— (nunca decide sozinho)"
        print(f"  precisão quando automático: {auto}")


if __name__ == "__main__":
    sys.exit(main())
