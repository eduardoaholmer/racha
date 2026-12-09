"""Mede o tempo do pipeline de importação completo (parse → conciliação → categorização → gravação).

Uso: docker compose exec backend python -m scripts.benchmark_importacao

Roda contra o Postgres de desenvolvimento dentro de uma transação externa que é desfeita no fim:
nada fica gravado. Usa extratos CSV sintéticos (descrições da base de avaliação) e um histórico
de treino de 300 transações, como teria um casal após alguns meses de uso.
"""
import random
import time
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.crud.escopo import escopo_de
from app.db.session import engine
from app.importacao.pipeline import importar
from app.models import Categoria, Transacao, Usuario
from app.models.enums import TipoTransacao
from scripts.avaliar_categorizacao import ESTABELECIMENTOS, SEMENTE, gerar_base

TAMANHOS = (500, 1000, 5000)


def csv_sintetico(rng: random.Random, linhas: int, base) -> bytes:
    inicio = date(2026, 1, 1)
    saida = ["Data,Valor,Identificador,Descrição"]
    for i in range(linhas):
        exemplo = rng.choice(base)
        dia = inicio + timedelta(days=rng.randint(0, 330))
        saida.append(f"{dia:%d/%m/%Y},-{rng.randint(5, 900)}.{rng.randint(0, 99):02d},bench-{linhas}-{i},{exemplo.descricao}")
    return "\n".join(saida).encode()


def main() -> None:
    rng = random.Random(SEMENTE)
    base = gerar_base(rng)
    conexao = engine.connect()
    externa = conexao.begin()
    db = Session(bind=conexao, join_transaction_mode="create_savepoint")
    try:
        usuario = Usuario(nome="Benchmark", email="benchmark@exemplo.invalid", senha_hash="x")
        db.add(usuario)
        db.flush()
        categorias = {}
        for nome in ESTABELECIMENTOS:
            c = Categoria(nome=nome, tipo=TipoTransacao.DESPESA, usuario_id=usuario.id)
            db.add(c)
            db.flush()
            categorias[nome] = c
        for exemplo in rng.sample(base, 300):
            db.add(Transacao(
                tipo=TipoTransacao.DESPESA, descricao=exemplo.descricao, valor=10, data=date(2025, 12, 1),
                competencia=date(2025, 12, 1), pago_em=date(2025, 12, 1), categoria_id=categorias[exemplo.categoria].id,
                usuario_id=usuario.id,
            ))
        db.flush()
        escopo = escopo_de(db, usuario.id)
        print("linhas | tempo total | por linha | lançadas auto | p/ revisão")
        for tamanho in TAMANHOS:
            conteudo = csv_sintetico(rng, tamanho, base)
            t0 = time.perf_counter()
            lote, _ = importar(db, escopo, f"bench_{tamanho}.csv", conteudo)
            total_ms = (time.perf_counter() - t0) * 1000
            print(f"{tamanho:>6} | {total_ms:>8.0f} ms | {total_ms / tamanho:>6.2f} ms | {lote.lancadas:>13} | {lote.para_revisar:>10}")
    finally:
        db.close()
        externa.rollback()
        conexao.close()


if __name__ == "__main__":
    main()
