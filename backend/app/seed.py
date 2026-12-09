from datetime import date
from decimal import Decimal

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_senha
from app.db.session import SessionLocal
from app.models import Categoria, TipoTransacao, Transacao, Usuario

NOME_DEMO = "Ana Ribeiro"
EMAIL_DEMO = "demo@example.com"
SENHA_DEMO = "ControleDemo2026!"
MESES_HISTORICO = 6

CATEGORIAS = {
    "Salário": TipoTransacao.RECEITA,
    "Freelance": TipoTransacao.RECEITA,
    "Moradia": TipoTransacao.DESPESA,
    "Alimentação": TipoTransacao.DESPESA,
    "Transporte": TipoTransacao.DESPESA,
    "Lazer": TipoTransacao.DESPESA,
    "Saúde": TipoTransacao.DESPESA,
    "Assinaturas": TipoTransacao.DESPESA,
    "Educação": TipoTransacao.DESPESA,
}

# Categoria, descrição, dia do mês e valores do mês mais antigo ao atual.
# None indica que o lançamento não ocorre naquele mês. Todos os dados são fictícios.
LANCAMENTOS = (
    ("Salário", "Salário", 5, ("6200.00",) * 6),
    ("Freelance", "Projeto freelance", 18, (None, "1200.00", None, "850.00", None, "950.00")),
    ("Moradia", "Aluguel", 10, ("1850.00",) * 6),
    ("Moradia", "Condomínio", 10, ("420.00",) * 6),
    ("Moradia", "Energia elétrica", 15, ("182.40", "175.10", "168.90", "191.30", "204.75", "188.60")),
    ("Alimentação", "Supermercado", 8, ("612.35", "580.90", "645.10", "598.40", "702.80", "655.25")),
    ("Alimentação", "Restaurante", 21, ("148.00", "96.50", "132.90", "210.40", "118.70", "164.30")),
    ("Transporte", "Combustível", 12, ("260.00", "245.80", "271.40", "239.90", "284.10", "252.60")),
    ("Transporte", "Aplicativo de transporte", 23, ("64.90", "48.20", "72.50", "55.00", "91.30", "58.40")),
    ("Lazer", "Cinema e passeios", 19, ("135.00", "88.00", "240.00", "112.50", "176.00", "128.00")),
    ("Saúde", "Academia", 3, ("99.90",) * 6),
    ("Saúde", "Farmácia", 17, ("74.30", None, "52.80", None, "118.40", None)),
    ("Assinaturas", "Streaming de vídeo", 7, ("39.90",) * 6),
    ("Assinaturas", "Streaming de música", 7, ("21.90",) * 6),
    ("Educação", "Curso de programação", 2, ("89.90",) * 6),
)


def _mes_anterior(ano: int, mes: int, meses_atras: int) -> tuple[int, int]:
    indice = ano * 12 + (mes - 1) - meses_atras
    return indice // 12, indice % 12 + 1


def criar_demonstracao(db: Session, hoje: date) -> bool:
    """Cria a conta fictícia com seis meses de histórico terminando no mês de `hoje`.

    No mês atual, os dias são comprimidos proporcionalmente até `hoje`. Assim os totais
    são sempre os mesmos, a ordem dos lançamentos se mantém e nenhuma data fica no futuro.
    """
    usuario_id = db.execute(
        insert(Usuario)
        .values(nome=NOME_DEMO, email=EMAIL_DEMO, senha_hash=hash_senha(SENHA_DEMO))
        .on_conflict_do_nothing(index_elements=[Usuario.email])
        .returning(Usuario.id)
    ).scalar_one_or_none()
    if usuario_id is None:
        return False

    categorias = {
        nome: Categoria(nome=nome, tipo=tipo, usuario_id=usuario_id) for nome, tipo in CATEGORIAS.items()
    }
    db.add_all(categorias.values())

    for posicao in range(MESES_HISTORICO):
        meses_atras = MESES_HISTORICO - 1 - posicao
        ano, mes = _mes_anterior(hoje.year, hoje.month, meses_atras)
        for nome_categoria, descricao, dia, valores in LANCAMENTOS:
            valor = valores[posicao]
            if valor is None:
                continue
            if meses_atras == 0:
                dia = max(1, min(hoje.day, round(dia * hoje.day / 28)))
            data = date(ano, mes, dia)
            categoria = categorias[nome_categoria]
            db.add(
                Transacao(
                    descricao=descricao,
                    tipo=categoria.tipo,
                    valor=Decimal(valor),
                    data=data,
                    usuario_id=usuario_id,
                    categoria=categoria,
                )
            )
    return True


if __name__ == "__main__" and settings.demo_enabled:
    with SessionLocal.begin() as db:
        criada = criar_demonstracao(db, date.today())
    print("Conta de demonstração criada." if criada else "Conta de demonstração já existe.")
