from datetime import date, datetime
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import competencia_obrigatoria, get_current_usuario, get_db, get_escopo
from app.automacoes import servico
from app.automacoes.motor import Acao, Condicao, validar_acao, validar_condicao
from app.crud.categoria import get_categoria
from app.crud.escopo import Escopo, filtro_visivel
from app.models.automacao import ExecucaoAutomacao, Orcamento, RegraAutomacao, SugestaoDispensada
from app.models.enums import TipoTransacao
from app.models.usuario import Usuario
from app.services.datas import parse_mes

router = APIRouter(tags=["Automações"])


def _erro(detalhe: str, codigo: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    return HTTPException(status_code=codigo, detail=detalhe)


# ---------- regras ----------

class CondicaoIn(BaseModel):
    campo: str
    operador: str
    valor: str | list[str]


class AcaoIn(BaseModel):
    tipo: str
    valor: Any = None


class RegraIn(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    prioridade: int = Field(0, ge=-100, le=100)
    condicoes: list[CondicaoIn] = Field(min_length=1, max_length=10)
    acoes: list[AcaoIn] = Field(min_length=1, max_length=5)
    da_casa: bool = False
    ativa: bool = True

    @model_validator(mode="after")
    def estrutura(self):
        # Mesmos registros que o motor usa: um operador/ação novo vale aqui sem mudar a validação.
        for c in self.condicoes:
            validar_condicao(Condicao(c.campo, c.operador, c.valor))
        for a in self.acoes:
            validar_acao(Acao(a.tipo, a.valor))
        return self


class RegraOut(BaseModel):
    id: int
    nome: str
    prioridade: int
    condicoes: list[dict]
    acoes: list[dict]
    ativa: bool
    criada_por: str
    execucoes: int
    ultima_execucao: datetime | None
    lar_id: int | None

    model_config = {"from_attributes": True}


def _validar_referencias(db: Session, dados: RegraIn, escopo: Escopo) -> None:
    """Estrutura já foi validada pelo schema; aqui, o que depende do banco e do escopo."""
    if dados.da_casa and escopo.lar_id is None:
        raise _erro("Você ainda não faz parte de uma casa compartilhada")
    for a in dados.acoes:
        if a.tipo == "definir_categoria" and get_categoria(db, a.valor, escopo) is None:
            raise _erro("Categoria inválida na regra")
        if a.tipo == "definir_pago_por" and not escopo.pode_pagar(a.valor):
            raise _erro("Quem paga precisa ser você ou alguém da sua casa")
        if a.tipo == "marcar_casa" and a.valor and escopo.lar_id is None:
            raise _erro("Marcar como da casa exige uma casa compartilhada")


def _aplicar_campos(regra: RegraAutomacao, dados: RegraIn, escopo: Escopo) -> None:
    regra.nome, regra.prioridade, regra.ativa = dados.nome, dados.prioridade, dados.ativa
    regra.condicoes = [c.model_dump() for c in dados.condicoes]
    regra.acoes = [a.model_dump() for a in dados.acoes]
    regra.lar_id = escopo.lar_id if dados.da_casa else None


def _regra_ou_404(db: Session, regra_id: int, escopo: Escopo) -> RegraAutomacao:
    regra = db.query(RegraAutomacao).filter(RegraAutomacao.id == regra_id, filtro_visivel(RegraAutomacao, escopo)).first()
    if regra is None:
        raise _erro("Regra não encontrada", status.HTTP_404_NOT_FOUND)
    return regra


@router.get("/regras", response_model=list[RegraOut])
def listar_regras(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return db.query(RegraAutomacao).filter(filtro_visivel(RegraAutomacao, escopo)).order_by(RegraAutomacao.prioridade.desc(), RegraAutomacao.id).all()


@router.post("/regras", response_model=RegraOut, status_code=status.HTTP_201_CREATED)
def criar_regra(dados: RegraIn, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    _validar_referencias(db, dados, escopo)
    regra = RegraAutomacao(usuario_id=escopo.usuario_id)
    _aplicar_campos(regra, dados, escopo)
    db.add(regra)
    db.commit()
    db.refresh(regra)
    return regra


@router.put("/regras/{regra_id}", response_model=RegraOut)
def editar_regra(regra_id: int, dados: RegraIn, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    regra = _regra_ou_404(db, regra_id, escopo)
    _validar_referencias(db, dados, escopo)
    _aplicar_campos(regra, dados, escopo)
    db.commit()
    db.refresh(regra)
    return regra


@router.delete("/regras/{regra_id}", status_code=status.HTTP_204_NO_CONTENT)
def apagar_regra(regra_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    db.delete(_regra_ou_404(db, regra_id, escopo))
    db.commit()


@router.post("/regras/{regra_id}/aplicar")
def aplicar_existentes(regra_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return {"alteradas": servico.aplicar_regra_existentes(db, escopo, _regra_ou_404(db, regra_id, escopo))}


class SugestaoOut(BaseModel):
    estabelecimento: str
    exemplo: str
    categoria_id: int
    categoria: str
    ocorrencias: int


class SugestaoIn(BaseModel):
    estabelecimento: str = Field(min_length=1, max_length=80)
    categoria_id: int | None = None


@router.get("/regras/sugestoes", response_model=list[SugestaoOut])
def sugestoes(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return [s.__dict__ for s in servico.sugerir_regras(db, escopo)]


@router.post("/regras/sugestoes/aceitar", response_model=RegraOut, status_code=status.HTTP_201_CREATED)
def aceitar_sugestao(dados: SugestaoIn, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    categoria = get_categoria(db, dados.categoria_id, escopo) if dados.categoria_id else None
    if categoria is None:
        raise _erro("Categoria inválida")
    regra = RegraAutomacao(
        usuario_id=escopo.usuario_id, lar_id=categoria.lar_id, nome=f"{dados.estabelecimento.title()} → {categoria.nome}",
        condicoes=[{"campo": "estabelecimento", "operador": "igual", "valor": dados.estabelecimento}],
        acoes=[{"tipo": "definir_categoria", "valor": categoria.id}], criada_por="sugestao",
    )
    db.add(regra)
    db.commit()
    db.refresh(regra)
    return regra


@router.post("/regras/sugestoes/dispensar", status_code=status.HTTP_204_NO_CONTENT)
def dispensar_sugestao(dados: SugestaoIn, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    try:
        db.add(SugestaoDispensada(usuario_id=escopo.usuario_id, estabelecimento=dados.estabelecimento))
        db.commit()
    except IntegrityError:
        db.rollback()  # já dispensada: idempotente


# ---------- orçamentos ----------

class OrcamentoIn(BaseModel):
    categoria_id: int
    valor_mensal: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    alerta_pct: int = Field(80, ge=10, le=100)
    ativo: bool = True


class OrcamentoOut(BaseModel):
    id: int
    categoria_id: int
    categoria: str
    valor_mensal: Decimal
    alerta_pct: int
    ativo: bool
    gasto: Decimal
    pct: Decimal
    estado: str
    da_casa: bool


@router.get("/orcamentos", response_model=list[OrcamentoOut])
def listar_orcamentos(competencia: date = Depends(competencia_obrigatoria), db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return [
        OrcamentoOut(
            id=p.orcamento.id, categoria_id=p.orcamento.categoria_id, categoria=p.categoria, valor_mensal=p.orcamento.valor_mensal,
            alerta_pct=p.orcamento.alerta_pct, ativo=p.orcamento.ativo, gasto=p.gasto, pct=p.pct, estado=p.estado,
            da_casa=p.orcamento.lar_id is not None,
        )
        for p in servico.progresso_orcamentos(db, escopo, competencia)
    ]


@router.post("/orcamentos", status_code=status.HTTP_201_CREATED)
def criar_orcamento(dados: OrcamentoIn, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    categoria = get_categoria(db, dados.categoria_id, escopo)
    if categoria is None or categoria.tipo != TipoTransacao.DESPESA:
        raise _erro("Escolha uma categoria de despesa")
    orc = Orcamento(usuario_id=escopo.usuario_id, lar_id=categoria.lar_id, **dados.model_dump())
    db.add(orc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _erro("Esta categoria já tem orçamento", status.HTTP_409_CONFLICT) from None
    return {"id": orc.id}


def _orcamento_ou_404(db: Session, orc_id: int, escopo: Escopo) -> Orcamento:
    orc = db.query(Orcamento).filter(Orcamento.id == orc_id, filtro_visivel(Orcamento, escopo)).first()
    if orc is None:
        raise _erro("Orçamento não encontrado", status.HTTP_404_NOT_FOUND)
    return orc


@router.put("/orcamentos/{orc_id}", status_code=status.HTTP_204_NO_CONTENT)
def editar_orcamento(orc_id: int, dados: OrcamentoIn, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    orc = _orcamento_ou_404(db, orc_id, escopo)
    orc.valor_mensal, orc.alerta_pct, orc.ativo = dados.valor_mensal, dados.alerta_pct, dados.ativo
    db.commit()


@router.delete("/orcamentos/{orc_id}", status_code=status.HTTP_204_NO_CONTENT)
def apagar_orcamento(orc_id: int, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    db.delete(_orcamento_ou_404(db, orc_id, escopo))
    db.commit()


# ---------- fechamento ----------

class ChecklistOut(BaseModel):
    competencia: date
    contas_em_aberto: int
    valor_em_aberto: Decimal
    para_revisar: int
    acerto_pendente: Decimal | None
    acerto_eu_devo: bool
    sobra: Decimal
    fechado_em: datetime | None
    valor_reserva: Decimal | None


class FecharIn(BaseModel):
    valor_reserva: Decimal = Field(Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    categoria_id: int | None = None


def _mes(mes: str) -> date:
    try:
        return parse_mes(mes)
    except ValueError as e:
        raise _erro(str(e), status.HTTP_422_UNPROCESSABLE_CONTENT) from e


def _checklist_out(c: servico.Checklist) -> ChecklistOut:
    return ChecklistOut(
        competencia=c.competencia, contas_em_aberto=c.contas_em_aberto, valor_em_aberto=c.valor_em_aberto,
        para_revisar=c.para_revisar, acerto_pendente=c.acerto_pendente, acerto_eu_devo=c.acerto_eu_devo, sobra=c.sobra,
        fechado_em=c.fechamento.created_at if c.fechamento else None,
        valor_reserva=c.fechamento.valor_reserva if c.fechamento else None,
    )


@router.get("/fechamentos/{mes}", response_model=ChecklistOut)
def ver_fechamento(mes: str, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo), usuario: Usuario = Depends(get_current_usuario)):
    return _checklist_out(servico.checklist(db, escopo, usuario, _mes(mes)))


@router.post("/fechamentos/{mes}", response_model=ChecklistOut)
def fechar(
    mes: str, dados: FecharIn, response: Response,
    db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo), usuario: Usuario = Depends(get_current_usuario),
):
    comp = _mes(mes)
    try:
        _, criado = servico.fechar_mes(db, escopo, usuario, comp, dados.valor_reserva, dados.categoria_id)
    except servico.ErroAutomacao as e:
        db.rollback()
        raise _erro(str(e)) from e
    response.status_code = status.HTTP_201_CREATED if criado else status.HTTP_200_OK
    return _checklist_out(servico.checklist(db, escopo, usuario, comp))


# ---------- assinaturas e histórico ----------

@router.post("/assinaturas/{estabelecimento}/conta-fixa", status_code=status.HTTP_201_CREATED)
def assinatura_para_conta_fixa(estabelecimento: str, db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    try:
        rec = servico.assinatura_para_conta_fixa(db, escopo, estabelecimento[:80])
    except servico.ErroAutomacao as e:
        raise _erro(str(e)) from e
    return {"recorrencia_id": rec.id, "inicio": rec.inicio}


class ExecucaoOut(BaseModel):
    tipo: str
    descricao: str
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/automacoes/historico", response_model=list[ExecucaoOut])
def historico(db: Session = Depends(get_db), escopo: Escopo = Depends(get_escopo)):
    return (
        db.query(ExecucaoAutomacao).filter_by(usuario_id=escopo.usuario_id)
        .order_by(ExecucaoAutomacao.created_at.desc(), ExecucaoAutomacao.id.desc()).limit(30).all()
    )
