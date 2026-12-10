"""Orquestra a importação de um extrato. É o único módulo da importação que toca o banco.

parse → valida → normaliza → deduplica → concilia → categoriza → decide → grava o lote atômico.
Cada efeito colateral (marcar conta paga, registrar fatura paga, criar acerto, criar transação)
fica anotado no item, e é isso que permite desfazer a importação inteira.
"""
import hashlib
import logging
import time
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.automacoes.motor import Fato
from app.automacoes.motor import aplicar as aplicar_regras
from app.automacoes.servico import contar_execucoes, regras_do_escopo
from app.core.tipos import obrigatorio
from app.crud.carregar import da_casa, pessoais_de
from app.crud.escopo import Escopo, filtro_visivel
from app.crud.fatura import fatura_do_mes
from app.importacao.classificador import Categorizador, Exemplo, Sugestao
from app.importacao.conciliacao import (
    Conciliacao,
    ContaAberta,
    Contexto,
    FaturaAberta,
    ItemExtrato,
    LancamentoExistente,
    RendaEsperada,
    conciliar,
)
from app.importacao.normalizacao import (
    chave_estabelecimento,
    detectar_parcela,
    hash_dedup,
    normalizar_descricao,
    sem_acento,
)
from app.importacao.parsers import LinhaBruta, ResultadoLeitura, ler_extrato
from app.models.acerto import Acerto
from app.models.cartao import Cartao, FaturaPaga
from app.models.categoria import Categoria
from app.models.enums import TipoTransacao
from app.models.importacao import Importacao, ImportacaoItem
from app.models.recorrencia import Recorrencia
from app.models.transacao import Transacao
from app.models.usuario import Usuario
from app.services.datas import competencia_da_compra, competencia_de, somar_meses
from app.services.recorrencias import gerar_meses

log = logging.getLogger("racha.importacao")

MAX_HISTORICO_TREINO = 3000


class ErroImportacao(ValueError):
    """Problema do pedido (ex.: fatura de cartão sem cartão escolhido)."""


# ---------- contexto vindo do banco ----------

def _exemplos_de_treino(db: Session, escopo: Escopo) -> list[Exemplo]:
    linhas = (
        db.query(Transacao.descricao, Transacao.estabelecimento, Transacao.categoria_id)
        .filter(filtro_visivel(Transacao, escopo), Transacao.pulada.is_(False), Transacao.recorrencia_id.is_(None))
        .order_by(Transacao.data.desc())
        .limit(MAX_HISTORICO_TREINO)
        .all()
    )
    exemplos = []
    for descricao, estab, categoria_id in linhas:
        normalizada = normalizar_descricao(descricao)
        exemplos.append(Exemplo(normalizada, estab or chave_estabelecimento(normalizada), categoria_id))
    return exemplos


def _nome_parceiro(db: Session, escopo: Escopo) -> str | None:
    if not escopo.parceiro_id:
        return None
    nome = obrigatorio(db.get(Usuario, escopo.parceiro_id), "parceiro").nome
    return sem_acento(nome.split()[0]).lower()


def _montar_contexto(db: Session, escopo: Escopo, competencias: list[date], inicio: date, fim: date, extrato_cartao: bool) -> Contexto:
    eu_pago = or_(pessoais_de(escopo.usuario_id), and_(da_casa(escopo), Transacao.pago_por == escopo.usuario_id))
    abertas = (
        db.query(Transacao, Recorrencia.estimado)
        .outerjoin(Recorrencia, Recorrencia.id == Transacao.recorrencia_id)
        .filter(
            eu_pago, Transacao.pulada.is_(False), Transacao.pago_em.is_(None), Transacao.vencimento.isnot(None),
            Transacao.cartao_id.is_(None), Transacao.competencia.in_(competencias),
        )
        .all()
    )
    contas = [
        ContaAberta(t.id, t.descricao, t.valor, t.vencimento, bool(estimado))
        for t, estimado in abertas if t.tipo == TipoTransacao.DESPESA
    ]
    rendas = [
        RendaEsperada(t.id, t.descricao, t.valor, t.vencimento)
        for t, _ in abertas if t.tipo == TipoTransacao.RECEITA and t.lar_id is None
    ]
    existentes = [
        LancamentoExistente(
            t.id, t.data, t.valor, normalizar_descricao(t.descricao), t.estabelecimento or "",
            (t.parcela_num, t.parcela_total) if t.parcela_num and t.parcela_total else None,
        )
        for t in db.query(Transacao).filter(
            filtro_visivel(Transacao, escopo), Transacao.pulada.is_(False),
            Transacao.data >= inicio - timedelta(days=3), Transacao.data <= fim + timedelta(days=3),
            or_(Transacao.vencimento.is_(None), Transacao.pago_em.isnot(None)),
        )
    ]
    faturas = []
    if not extrato_cartao:
        hoje = date.today()
        for cartao in db.query(Cartao).filter(Cartao.usuario_id == escopo.usuario_id):
            for comp in sorted({somar_meses(c, -1) for c in competencias} | set(competencias)):
                f = fatura_do_mes(db, cartao, comp, hoje)
                if f.status != "paga" and f.valor > 0:
                    faturas.append(FaturaAberta(cartao.id, cartao.nome, comp, f.valor, f.vencimento))
    return Contexto(contas, faturas, existentes, rendas, _nome_parceiro(db, escopo), extrato_cartao)


# ---------- efeitos ----------

def _criar_transacao(
    db: Session, escopo: Escopo, item: ImportacaoItem, categoria: Categoria, cartao: Cartao | None, da_casa_: bool,
    pago_por: int | None = None, descricao: str | None = None,
) -> Transacao:
    data, valor = obrigatorio(item.data, "data da linha"), obrigatorio(item.valor, "valor da linha")
    t = Transacao(
        tipo=categoria.tipo,
        descricao=(descricao or item.descricao_original)[:255] or categoria.nome,
        estabelecimento=item.estabelecimento[:80],
        valor=abs(valor),
        data=data,
        categoria_id=categoria.id,
        usuario_id=escopo.usuario_id,
        lar_id=escopo.lar_id if da_casa_ and escopo.lar_id else None,
        pago_por=cartao.usuario_id if cartao else (pago_por if pago_por and escopo.pode_pagar(pago_por) else escopo.usuario_id),
        competencia=competencia_da_compra(data, cartao.dia_fechamento) if cartao else competencia_de(data),
        pago_em=data,
        cartao_id=cartao.id if cartao else None,
        parcela_num=item.parcela_num,
        parcela_total=item.parcela_total,
    )
    db.add(t)
    item.transacao = t  # o id chega no flush único do fim do lote (sem flush por linha)
    item.efeito = "transacao_criada"  # a referência é o próprio transacao_id
    return t


def _aplicar_conciliacao(db: Session, escopo: Escopo, item: ImportacaoItem, c: Conciliacao) -> None:
    item.conciliacao_tipo, item.conciliacao_alvo, item.motivo = c.tipo, c.alvo_id, c.explicacao[:255]
    data, valor = obrigatorio(item.data, "data da linha"), obrigatorio(item.valor, "valor da linha")
    if c.tipo in ("conta_fixa", "renda"):
        t = obrigatorio(db.get(Transacao, c.alvo_id), "lançamento conciliado")
        t.pago_em = data
        item.status, item.efeito, item.efeito_ref = "conciliado", "marcou_pago", t.id
    elif c.tipo == "fatura":
        paga = FaturaPaga(cartao_id=c.alvo_id, competencia=c.competencia, valor=abs(valor), pago_em=data)
        db.add(paga)
        db.flush()
        item.status, item.efeito, item.efeito_ref = "conciliado", "fatura_paga", paga.id
    elif c.tipo == "acerto":
        eu, parceiro = escopo.usuario_id, escopo.parceiro_id
        de, para = (eu, parceiro) if valor < 0 else (parceiro, eu)
        acerto = Acerto(lar_id=escopo.lar_id, competencia=competencia_de(data), de_usuario=de, para_usuario=para, valor=abs(valor))
        db.add(acerto)
        db.flush()
        item.status, item.efeito, item.efeito_ref = "conciliado", "acerto", acerto.id
    elif c.tipo == "parcela":
        item.status = "conciliado"
    elif c.tipo == "duplicado":
        item.status = "duplicado"
    else:  # transferencia_interna
        item.status = "ignorado"


# ---------- pipeline ----------

def _item_de(lote: Importacao, linha: LinhaBruta) -> ImportacaoItem:
    return ImportacaoItem(
        importacao=lote, linha=linha.numero, data=linha.data, valor=linha.valor, status="novo",
        descricao_original=(linha.descricao or linha.bruto)[:255],
    )


def _competencias(leitura: ResultadoLeitura, cartao: Cartao | None) -> list[date]:
    datas = [l.data for l in leitura.linhas if l.data and not l.erro]
    if cartao:
        return sorted({competencia_da_compra(d, cartao.dia_fechamento) for d in datas})
    return sorted({competencia_de(d) for d in datas})


def importar(
    db: Session,
    escopo: Escopo,
    nome_arquivo: str,
    conteudo: bytes,
    cartao: Cartao | None = None,
) -> tuple[Importacao, bool]:
    """Importa um extrato. Devolve (lote, ja_existia). Reenviar o mesmo arquivo não reprocessa."""
    arquivo_hash = hashlib.sha256(conteudo).hexdigest()
    existente = db.query(Importacao).filter_by(usuario_id=escopo.usuario_id, arquivo_hash=arquivo_hash).first()
    if existente:
        return existente, True

    inicio_relogio = time.perf_counter()
    leitura = ler_extrato(nome_arquivo, conteudo)  # ArquivoInvalido sobe para a rota (400)
    if leitura.cartao and cartao is None:
        raise ErroImportacao("Este arquivo é a fatura de um cartão: escolha o cartão antes de importar")

    lote = Importacao(
        usuario_id=escopo.usuario_id, lar_id=escopo.lar_id, cartao_id=cartao.id if cartao else None,
        arquivo_nome=nome_arquivo[:255], arquivo_hash=arquivo_hash, formato=leitura.formato, perfil=leitura.perfil,
        status="processando", linhas_lidas=len(leitura.linhas),
    )
    db.add(lote)
    db.flush()

    validas = [l for l in leitura.linhas if not l.erro]
    competencias = _competencias(leitura, cartao)
    if competencias:
        gerar_meses(db, escopo, competencias)
    datas = [l.data for l in validas if l.data] or [date.today()]
    ctx = _montar_contexto(db, escopo, competencias, min(datas), max(datas), extrato_cartao=cartao is not None)

    categorias = db.query(Categoria).filter(filtro_visivel(Categoria, escopo)).all()
    por_id = {c.id: c for c in categorias}
    classes = {tipo: {c.id for c in categorias if c.tipo == tipo} for tipo in TipoTransacao}
    categorizador = Categorizador(_exemplos_de_treino(db, escopo), {c.id: c.nome for c in categorias})
    regras = regras_do_escopo(db, escopo)
    usos_regras: Counter = Counter()

    conta = f"cartao:{cartao.id}" if cartao else "conta"
    candidatos = {}
    ocorrencias: Counter = Counter()
    itens: list[tuple[ImportacaoItem, LinhaBruta]] = []
    # Sem autoflush: cada item é inserido uma única vez, já com o destino final (medido: evita um UPDATE por linha).
    with db.no_autoflush:
        for linha in leitura.linhas:
            item = _item_de(lote, linha)
            db.add(item)  # SQLAlchemy 2.0 não põe na sessão pela relação inversa (sem cascade_backrefs)
            itens.append((item, linha))
            if linha.erro:
                item.status, item.motivo = "invalido", linha.erro[:255]
                continue
            item.descricao_normalizada = normalizar_descricao(linha.descricao)[:255]
            item.estabelecimento = chave_estabelecimento(item.descricao_normalizada)[:80]
            parcela = detectar_parcela(linha.descricao)
            item.parcela_num, item.parcela_total = parcela if parcela else (None, None)
            chave = (linha.data, linha.valor, item.descricao_normalizada)
            ocorrencias[chave] += 1
            candidatos[id(item)] = hash_dedup(
                escopo.usuario_id, conta, obrigatorio(linha.data, "data"), obrigatorio(linha.valor, "valor"),
                item.descricao_normalizada, ocorrencias[chave], linha.fitid,
            )

        # Deduplicação contra importações anteriores, numa consulta só.
        hashes = set(candidatos.values())
        ja_vistos = {h for (h,) in db.query(ImportacaoItem.hash_dedup).filter(ImportacaoItem.hash_dedup.in_(hashes))} if hashes else set()

        usados: set = set()
        _processar(db, escopo, itens, candidatos, ja_vistos, ctx, usados, categorizador, classes, por_id, cartao, regras, usos_regras)
        contar_execucoes(db, usos_regras, datetime.now(UTC))
    db.flush()

    contagem = Counter(item.status for item, _ in itens)
    lote.lancadas = contagem["lancado"]
    lote.conciliadas = contagem["conciliado"]
    lote.duplicadas = contagem["duplicado"]
    lote.invalidas = contagem["invalido"]
    lote.ignoradas = contagem["ignorado"]
    lote.para_revisar = contagem["revisar"]
    lote.status = "concluida_com_erros" if lote.invalidas else "concluida"
    lote.duracao_ms = round((time.perf_counter() - inicio_relogio) * 1000)
    db.commit()
    # Só contagens no log: nada de descrição ou valor (dado financeiro não vai para log).
    log.info("importacao concluida", extra={"lote": lote.id, "perfil": lote.perfil, "linhas": lote.linhas_lidas,
                                            "status": dict(contagem), "duracao_ms": lote.duracao_ms})
    db.refresh(lote)
    return lote, False


def _processar(db, escopo, itens, candidatos, ja_vistos, ctx, usados, categorizador, classes, por_id, cartao, regras, usos_regras) -> None:
    """Decide o destino de cada linha válida: duplicada, conciliada, lançada ou para revisão."""
    for item, linha in itens:
        if item.status == "invalido":
            continue
        h = candidatos[id(item)]
        if h in ja_vistos:
            item.status, item.motivo = "duplicado", "Linha já importada em um extrato anterior"
            continue
        ja_vistos.add(h)
        item.hash_dedup = h
        if linha.valor == 0:
            item.status, item.motivo = "ignorado", "Valor zero"
            continue

        conciliacao = conciliar(
            ItemExtrato(linha.data, linha.valor, linha.descricao, item.descricao_normalizada, item.estabelecimento,
                        (item.parcela_num, item.parcela_total) if item.parcela_num else None),
            ctx, usados,
        )
        if conciliacao:
            _aplicar_conciliacao(db, escopo, item, conciliacao)
            if conciliacao.alvo_id is not None:
                usados.add(("fatura", conciliacao.alvo_id, conciliacao.competencia) if conciliacao.tipo == "fatura" else ("transacao", conciliacao.alvo_id))
            continue

        tipo = TipoTransacao.DESPESA if linha.valor < 0 else TipoTransacao.RECEITA
        # Regras do usuário vêm antes de memória e modelo (Frente 3).
        por_regra = aplicar_regras(regras, Fato(linha.descricao, item.estabelecimento, abs(linha.valor), tipo.value))
        for regra_id, _ in por_regra.regras:
            usos_regras[regra_id] += 1
        nomes_regras = ", ".join(f"“{n}”" for _, n in por_regra.regras)
        if por_regra.ignorar:
            item.status, item.motivo = "ignorado", f"Regra {nomes_regras}: ignorar"[:255]
            continue
        if por_regra.categoria_id in classes[tipo]:
            sugestao = Sugestao(por_regra.categoria_id, 1.0, "regra", f"Regra {nomes_regras}")
        else:
            sugestao = categorizador.sugerir(item.descricao_normalizada, item.estabelecimento, classes[tipo])
        item.categoria_sugerida_id = sugestao.categoria_id
        item.confianca = Decimal(str(sugestao.confianca))
        item.origem_sugestao = sugestao.origem
        item.motivo = sugestao.explicacao[:255]
        if sugestao.automatica:
            categoria = por_id[sugestao.categoria_id]
            da_casa_ = por_regra.da_casa if por_regra.da_casa is not None else categoria.lar_id is not None
            _criar_transacao(db, escopo, item, categoria, cartao, da_casa_, pago_por=por_regra.pago_por, descricao=por_regra.descricao)
            item.status = "lancado"
        else:
            item.status = "revisar"


def confirmar_item(db: Session, escopo: Escopo, item: ImportacaoItem, categoria: Categoria, da_casa_: bool) -> ImportacaoItem:
    """Revisão manual: vira transação. A correção entra no treino do próximo import automaticamente."""
    cartao = db.get(Cartao, item.importacao.cartao_id) if item.importacao.cartao_id else None
    _criar_transacao(db, escopo, item, categoria, cartao, da_casa_)
    item.status = "lancado"
    item.motivo = "Confirmado na revisão"
    _recontar(item.importacao)
    db.commit()
    db.refresh(item)
    return item


def descartar_item(db: Session, item: ImportacaoItem) -> ImportacaoItem:
    item.status, item.motivo = "descartado", "Descartado na revisão"
    _recontar(item.importacao)
    db.commit()
    db.refresh(item)
    return item


def _recontar(lote: Importacao) -> None:
    contagem = Counter(i.status for i in lote.itens)
    lote.lancadas = contagem["lancado"]
    lote.para_revisar = contagem["revisar"]
    lote.ignoradas = contagem["ignorado"] + contagem["descartado"]


def desfazer(db: Session, lote: Importacao) -> None:
    """Reverte cada efeito anotado nos itens e apaga o lote (os hashes liberados permitem reimportar)."""
    for item in lote.itens:
        if item.efeito == "transacao_criada":
            t = item.transacao
            if t is not None:
                item.transacao = None
                db.delete(t)
        elif item.efeito == "marcou_pago":
            t = db.get(Transacao, item.efeito_ref)
            if t is not None and t.pago_em == item.data:  # não desfaz se alguém mudou depois
                t.pago_em = None
        elif item.efeito == "fatura_paga":
            paga = db.get(FaturaPaga, item.efeito_ref)
            if paga is not None:
                db.delete(paga)
        elif item.efeito == "acerto":
            acerto = db.get(Acerto, item.efeito_ref)
            if acerto is not None:
                db.delete(acerto)
    db.flush()
    db.delete(lote)
    db.commit()
