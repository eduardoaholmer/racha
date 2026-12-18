"""Casal de demonstração com 4 meses de dados FICTÍCIOS, criado pela própria API (mesmas validações do app).

    python -m scripts.seed_demo            # cria (falha se o casal já existir)
    python -m scripts.seed_demo --resetar  # apaga o casal demo e recria (use num agendador para a demo pública)
    python -m scripts.seed_demo --se-vazio # cria só se não houver usuários (usado pelo docker compose up)

As datas são relativas a hoje: a demo nunca "envelhece". A senha vem de DEMO_SENHA (padrão: a da tela de login da demo).
Nada aqui é dado real: nomes, estabelecimentos e valores são inventados.
"""
import io
import os
import sys
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.middleware import limitador
from app.db.session import SessionLocal
from app.main import app

DOMINIO = "demo.dev"
EMAILS = (f"eduardo@{DOMINIO}", f"gabriela@{DOMINIO}")
SENHA = os.environ.get("DEMO_SENHA", "demo12345")


def _mes(base: date, n: int) -> date:
    total = base.year * 12 + base.month - 1 + n
    return date(total // 12, total % 12 + 1, 1)


def _dia(competencia: date, dia: int, hoje: date) -> str | None:
    """Data no mês, ou None se ainda está no futuro (a demo não lança gasto que não aconteceu)."""
    d = competencia.replace(day=min(dia, 28))
    return d.isoformat() if d <= hoje else None


class Api:
    def __init__(self, cliente: TestClient):
        self.c = cliente

    def __call__(self, metodo: str, caminho: str, token: str | None = None, **kw):
        cab = {"Authorization": f"Bearer {token}"} if token else {}
        r = self.c.request(metodo, caminho, headers=cab, **kw)
        if r.status_code >= 400:
            raise SystemExit(f"{metodo} {caminho} -> {r.status_code} {r.text}")
        return r.json() if r.content else None


def resetar() -> None:
    with SessionLocal() as db:
        lares = db.execute(text(
            "SELECT DISTINCT m.lar_id FROM lar_membros m JOIN usuarios u ON u.id = m.usuario_id WHERE u.email LIKE :d"
        ), {"d": f"%@{DOMINIO}"}).scalars().all()
        db.execute(text("DELETE FROM usuarios WHERE email LIKE :d"), {"d": f"%@{DOMINIO}"})  # FKs em CASCADE
        if lares:
            db.execute(text("DELETE FROM lares WHERE id = ANY(:ids)"), {"ids": list(lares)})
        db.commit()


def ha_usuarios() -> bool:
    with SessionLocal() as db:
        return db.execute(text("SELECT 1 FROM usuarios LIMIT 1")).first() is not None


def criar(hoje: date | None = None) -> dict:
    hoje = hoje or date.today()
    atual = hoje.replace(day=1)
    meses = [_mes(atual, -3), _mes(atual, -2), _mes(atual, -1), atual]
    limitador.limpar()
    with TestClient(app) as cliente:
        api = Api(cliente)

        def usuario(nome: str, email: str) -> dict:
            api("POST", "/auth/register", json={"nome": nome, "email": email, "senha": SENHA})
            tok = api("POST", "/auth/login", data={"username": email, "password": SENHA})["access_token"]
            return {"id": api("GET", "/auth/me", tok)["id"], "tok": tok}

        a = usuario("Eduardo", EMAILS[0])
        b = usuario("Gabriela", EMAILS[1])
        codigo = api("POST", "/lar/convites", a["tok"])["codigo"]
        api("POST", f"/lar/convites/{codigo}/aceitar", b["tok"])
        api("PUT", "/lar", a["tok"], json={"nome": "Apê da Rua das Flores", "regra_divisao": "PROPORCIONAL_RENDA", "meta_reserva": "30000.00"})
        api("PUT", "/auth/me", a["tok"], json={"nome": "Eduardo", "orcamento_dia_a_dia": "900.00"})
        api("PUT", "/auth/me", b["tok"], json={"nome": "Gabriela", "orcamento_dia_a_dia": "700.00"})

        def cat(dono, nome, tipo="DESPESA", **extra) -> int:
            return api("POST", "/categorias/", dono["tok"], json={"nome": nome, "tipo": tipo, **extra})["id"]

        casa = {"da_casa": True}
        c = {
            "aluguel": cat(a, "Aluguel", icone="key", papel="MORADIA", **casa),
            "condominio": cat(a, "Condomínio", icone="home", papel="MORADIA", **casa),
            "luz": cat(a, "Luz", icone="zap", papel="MORADIA", **casa),
            "internet": cat(a, "Internet", icone="wifi", papel="MORADIA", **casa),
            "reserva": cat(a, "Reserva da casa", icone="piggy-bank", papel="RESERVA", **casa),
            "mercado": cat(a, "Mercado", icone="shopping-cart", **casa),
            "streaming": cat(a, "Streaming", icone="smartphone", **casa),
            "restaurante": cat(a, "Restaurantes", icone="utensils", **casa),
            "salario_a": cat(a, "Salário", "RECEITA", icone="trending-up"),
            "transporte_a": cat(a, "Transporte", icone="car"),
            "compras_a": cat(a, "Compras", icone="tag"),
            "academia": cat(a, "Academia", icone="heart"),
            "salario_b": cat(b, "Salário", "RECEITA", icone="trending-up"),
            "saude_b": cat(b, "Saúde", icone="heart"),
            "transporte_b": cat(b, "Transporte", icone="car"),
            "lazer_b": cat(b, "Lazer", icone="gift"),
        }

        inicio = meses[0].isoformat()

        def fixa(dono, descricao, valor, categoria, dia, **extra):
            api("POST", "/recorrencias", dono["tok"], json={
                "descricao": descricao, "valor_previsto": valor, "categoria_id": c[categoria],
                "dia_vencimento": dia, "inicio": inicio, **extra})

        fixa(a, "Aluguel", "3200.00", "aluguel", 5, da_casa=True, pago_por=b["id"])
        fixa(a, "Condomínio", "780.00", "condominio", 10, da_casa=True, pago_por=a["id"])
        fixa(a, "Luz", "210.00", "luz", 15, da_casa=True, pago_por=a["id"], estimado=True)
        fixa(a, "Internet", "119.90", "internet", 20, da_casa=True, pago_por=b["id"])
        fixa(a, "Reserva da casa", "1000.00", "reserva", 6, da_casa=True, pago_por=a["id"])
        fixa(a, "Salário", "9500.00", "salario_a", 5)
        fixa(b, "Salário", "7200.00", "salario_b", 5)
        fixa(a, "Academia", "119.00", "academia", 8)

        cartao_a = api("POST", "/cartoes", a["tok"], json={"nome": "Roxinho", "cor": "#7c3aed", "limite": "12000.00",
                                                          "dia_fechamento": 28, "dia_vencimento": 5})["id"]
        cartao_b = api("POST", "/cartoes", b["tok"], json={"nome": "Laranjinha", "cor": "#ea580c", "limite": "8000.00",
                                                          "dia_fechamento": 3, "dia_vencimento": 10})["id"]

        def lanc(dono, descricao, valor, categoria, data, **extra):
            if data:
                api("POST", "/transacoes/", dono["tok"], json={"descricao": descricao, "valor": valor, "data": data,
                                                               "categoria_id": c[categoria], **extra})

        lanc(a, "Notebook Loja Exemplo", "4200.00", "compras_a", _dia(meses[1], 12, hoje), cartao_id=cartao_a, parcelas=6)
        lanc(b, "Passagens Aéreas Exemplo", "1890.00", "lazer_b", _dia(meses[2], 3, hoje), cartao_id=cartao_b, parcelas=3)
        for i, m in enumerate(meses):
            variacao = ("0.00", "37.80", "-52.10", "18.45")[i]
            for dia, valor in ((4, "612.30"), (18, "488.90")):
                v = f"{float(valor) + float(variacao):.2f}"
                lanc(a if dia == 4 else b, "Supermercado Bom Preço", v, "mercado", _dia(m, dia, hoje), da_casa=True,
                     **({"pago_por": b["id"]} if dia == 18 else {}))
            lanc(a, "Netflix", "55.90", "streaming", _dia(m, 7, hoje), da_casa=True, cartao_id=cartao_a)
            lanc(b, "Spotify", "21.90", "streaming", _dia(m, 9, hoje), da_casa=True, cartao_id=cartao_b, pago_por=b["id"])
            lanc(a, "Pizzaria do Bairro", ("96.00", "134.50", "88.00", "142.00")[i], "restaurante", _dia(m, 13, hoje), da_casa=True)
            lanc(b, "Restaurante Sabor Caseiro", ("178.00", "64.90", "210.40", "92.00")[i], "restaurante", _dia(m, 22, hoje),
                 da_casa=True, pago_por=b["id"])
            for dia in (2, 11, 19, 26):
                lanc(a, "Uber", f"{24 + dia * 0.9:.2f}", "transporte_a", _dia(m, dia, hoje))
            lanc(b, "Drogaria Exemplo", ("48.30", "112.70", "35.90", "64.00")[i], "saude_b", _dia(m, 16, hoje))
            lanc(b, "Posto Shell", "180.00", "transporte_b", _dia(m, 21, hoje), cartao_id=cartao_b)
            lanc(b, "Cinema Exemplo", "64.00", "lazer_b", _dia(m, 24, hoje))

        # Meses passados quitados (contas e acerto); o mês atual fica com pendências de verdade.
        for m in meses[:-1]:
            competencia = f"{m:%Y-%m}"
            for item in api("GET", f"/contas-a-pagar?mes={competencia}", a["tok"])["itens"]:
                if item["tipo"] == "transacao" and not item.get("pago_em"):
                    api("POST", f"/transacoes/{item['id']}/pagar", a["tok"])
            api("POST", f"/acertos?mes={competencia}", a["tok"])

        # Automações: uma regra, dois orçamentos.
        api("POST", "/regras", a["tok"], json={
            "nome": "Uber é transporte", "prioridade": 10,
            "condicoes": [{"campo": "descricao", "operador": "contem", "valor": "uber"}],
            "acoes": [{"tipo": "definir_categoria", "valor": c["transporte_a"]}]})
        api("POST", "/orcamentos", a["tok"], json={"categoria_id": c["mercado"], "valor_mensal": "1200.00", "alerta_pct": 80})
        api("POST", "/orcamentos", a["tok"], json={"categoria_id": c["restaurante"], "valor_mensal": "250.00", "alerta_pct": 80})

        # Um extrato do mês para mostrar conciliação e fila de revisão: salário (concilia com a conta fixa),
        # Uber (regra), mercado já lançado (duplicado), e um estabelecimento nunca visto (vai para revisão).
        dias = [d for d in (3, 5, 9, 12) if atual.replace(day=d) <= hoje] or [hoje.day]
        linhas = ["Data,Valor,Identificador,Descrição"]
        extrato = [
            ("9500.00", "Transferência recebida - SALARIO EMPRESA EXEMPLO LTDA"),
            ("-31.40", "Compra no débito - UBER *TRIP"),
            ("-74.90", "Compra no débito - LIVRARIA CAPITULO UM"),
            ("-39.00", "Compra no débito - PADARIA PAO QUENTE"),
        ]
        for i, (valor, descricao) in enumerate(extrato):
            d = atual.replace(day=dias[i % len(dias)])
            linhas.append(f"{d:%d/%m/%Y},{valor},demo-{d:%Y%m}-{i},{descricao}")
        arquivo = ("nubank_conta_demo.csv", io.BytesIO("\n".join(linhas).encode()), "text/csv")
        lote = api("POST", "/importacoes", a["tok"], files={"arquivo": arquivo})

    limitador.limpar()
    return {"meses": [f"{m:%Y-%m}" for m in meses], "lote": lote["id"], "status_lote": lote["status"]}


def main(args: list[str]) -> None:
    if "--se-vazio" in args and ha_usuarios():
        print("O banco já tem usuários. Demo ignorada.")
        return
    if "--resetar" in args:
        resetar()
    resultado = criar()
    print(f"Demo criada: {EMAILS[0]} e {EMAILS[1]} · meses {', '.join(resultado['meses'])} · extrato #{resultado['lote']}")


if __name__ == "__main__":
    main(sys.argv[1:])
