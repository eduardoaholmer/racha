import { FileUp, History, ListChecks, Sparkles } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { listarCartoes } from "../api/cartoes";
import { listarCategorias } from "../api/categorias";
import {
  confirmarItem,
  descartarItem,
  desfazerImportacao,
  importarExtrato,
  listarImportacoes,
  listarRevisao,
  obterImportacao,
} from "../api/importacao";
import { Card, EstadoCard, IconeCirculo } from "../components/ui/Card";
import { BotaoExcluir, CabecalhoPagina } from "../components/ui/Controles";
import { IconeCategoria } from "../components/ui/Icone";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatarData, formatarMoeda } from "../lib/formato";
import { avisarAlteracao, useDados } from "../lib/useDados";

const STATUS = {
  lancado: { rotulo: "Lançado", classe: "pilula-positiva" },
  conciliado: { rotulo: "Conciliado", classe: "pilula-accent" },
  duplicado: { rotulo: "Duplicado", classe: "pilula-neutra" },
  ignorado: { rotulo: "Ignorado", classe: "pilula-neutra" },
  invalido: { rotulo: "Inválido", classe: "pilula-perigo" },
  revisar: { rotulo: "Revisar", classe: "pilula-aviso" },
  descartado: { rotulo: "Descartado", classe: "pilula-neutra" },
};
const ORIGEM = { regra: "regra", memoria: "histórico", modelo: "modelo", nenhuma: "sem sugestão" };

async function lerCompartilhado() {
  try {
    const cache = await caches.open("racha-compartilhado");
    const resposta = await cache.match("/compartilhado/arquivo");
    if (!resposta) return null;
    const nome = decodeURIComponent(resposta.headers.get("X-Nome") || "extrato");
    const arquivo = new File([await resposta.blob()], nome, { type: resposta.headers.get("Content-Type") || "" });
    await cache.delete("/compartilhado/arquivo"); // consumido: não fica dado financeiro guardado
    return arquivo;
  } catch {
    return null;
  }
}

function Envio({ aoImportar }) {
  const [params, setParams] = useSearchParams();
  const [arquivo, setArquivo] = useState(null);
  const [destino, setDestino] = useState("");
  const [cartoes, setCartoes] = useState([]);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState(null);

  useEffect(() => {
    listarCartoes().then(setCartoes).catch(() => setCartoes([]));
  }, []);

  useEffect(() => {
    const compartilhado = params.get("compartilhado");
    if (!compartilhado) return;
    if (compartilhado === "erro") setErro("Não foi possível receber o arquivo compartilhado (máximo 2 MB).");
    else lerCompartilhado().then((a) => a && setArquivo(a));
    const p = new URLSearchParams(params);
    p.delete("compartilhado");
    setParams(p, { replace: true });
  }, [params, setParams]);

  async function enviar(e) {
    e.preventDefault();
    if (!arquivo) return;
    setErro(null);
    setEnviando(true);
    try {
      const lote = await importarExtrato(arquivo, destino || null);
      setArquivo(null);
      aoImportar(lote);
    } catch (err) {
      setErro(err.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Card grande>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Importar extrato</h2>
          <p className="rotulo" style={{ lineHeight: 1.5, maxWidth: 560 }}>
            Arquivo OFX ou CSV do banco. O Racha reconhece contas fixas sendo pagas, a fatura, o Pix entre vocês e o que
            já foi lançado; o resto ele categoriza pelo histórico de vocês e o que não tiver certeza vem para você conferir.
          </p>
        </div>
        <IconeCirculo icone={FileUp} grande />
      </div>
      {erro && <p className="mensagem-erro">{erro}</p>}
      <form className="pilha" style={{ gap: 14 }} onSubmit={enviar}>
        <label className="zona-arquivo">
          <input
            type="file"
            accept=".ofx,.csv,text/csv,application/x-ofx"
            onChange={(e) => setArquivo(e.target.files?.[0] ?? null)}
            className="visualmente-oculto"
          />
          <FileUp size={22} aria-hidden="true" />
          <span>{arquivo ? <strong>{arquivo.name}</strong> : "Escolher arquivo .ofx ou .csv"}</span>
          <span className="linha-sub">Máximo de 2 MB. No celular, dá para compartilhar o arquivo direto do app do banco.</span>
        </label>
        <label className="campo">
          De onde é este extrato?
          <select value={destino} onChange={(e) => setDestino(e.target.value)}>
            <option value="">Conta corrente</option>
            {cartoes.map((c) => (
              <option key={c.id} value={c.id}>
                Fatura do cartão {c.nome}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" className="btn btn-primario" disabled={!arquivo || enviando} style={{ alignSelf: "flex-start" }}>
          {enviando ? "Processando…" : "Importar"}
        </button>
      </form>
    </Card>
  );
}

function Resultado({ loteId }) {
  const lote = useDados(() => obterImportacao(loteId), [loteId]);
  const [filtro, setFiltro] = useState("todos");
  const d = lote.dados;
  const itens = useMemo(() => (d?.itens ?? []).filter((i) => filtro === "todos" || i.status === filtro), [d, filtro]);
  const numeros = d && [
    ["Linhas", d.linhas_lidas],
    ["Lançadas sozinhas", d.lancadas],
    ["Conciliadas", d.conciliadas],
    ["Para revisar", d.para_revisar],
    ["Duplicadas", d.duplicadas],
    ["Ignoradas", d.ignoradas],
    ["Inválidas", d.invalidas],
  ];

  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">{d ? d.arquivo_nome : "Resultado"}</h2>
          {d && (
            <span className="rotulo">
              {d.perfil} · processado em {d.duracao_ms} ms{d.ja_existia ? " · arquivo já importado antes" : ""}
            </span>
          )}
        </div>
        <IconeCirculo icone={Sparkles} />
      </div>
      <EstadoCard {...lote} />
      {d && (
        <>
          <div className="numeros">
            {numeros.map(([rotulo, n]) => (
              <div key={rotulo} className="numero-bloco">
                <span className="num">{n}</span>
                <span className="linha-sub">{rotulo}</span>
              </div>
            ))}
          </div>
          <div className="chips" role="group" aria-label="Filtrar linhas">
            {["todos", "lancado", "conciliado", "revisar", "duplicado", "ignorado", "invalido"].map((s) => (
              <button key={s} type="button" className="chip" aria-pressed={filtro === s} onClick={() => setFiltro(s)}>
                {s === "todos" ? "Todas" : STATUS[s].rotulo}
              </button>
            ))}
          </div>
          <ul className="lista-itens">
            {itens.map((i) => (
              <li key={i.id}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
                  <span style={{ fontWeight: 600, minWidth: 0 }}>{i.descricao_original}</span>
                  {i.valor && <span className={`num ${Number(i.valor) > 0 ? "receita" : ""}`}>{formatarMoeda(i.valor)}</span>}
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                  <span className={`pilula pilula-p ${STATUS[i.status]?.classe ?? "pilula-neutra"}`}>{STATUS[i.status]?.rotulo ?? i.status}</span>
                  {i.data && <span className="linha-sub">{formatarData(i.data)}</span>}
                  {i.categoria_sugerida && i.status === "lancado" && <span className="linha-sub">→ {i.categoria_sugerida.nome}</span>}
                  {i.motivo && <span className="linha-sub">{i.motivo}</span>}
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
    </Card>
  );
}

function ItemRevisao({ item, categorias, aoResolver }) {
  const { lar } = useAuth();
  const avisar = useToast();
  const tipo = Number(item.valor) < 0 ? "DESPESA" : "RECEITA";
  // A sugerida vem primeiro: no celular os chips rolam na horizontal e ela ficaria escondida.
  const sugerida = item.categoria_sugerida?.id;
  const opcoes = categorias.filter((c) => c.tipo === tipo).sort((a, b) => (b.id === sugerida) - (a.id === sugerida));
  const [categoriaId, setCategoriaId] = useState(item.categoria_sugerida?.id ?? opcoes[0]?.id ?? "");
  const [daCasa, setDaCasa] = useState(false);
  const [salvando, setSalvando] = useState(false);
  const confianca = Number(item.confianca ?? 0);

  async function resolver(acao) {
    setSalvando(true);
    try {
      if (acao === "confirmar") {
        await confirmarItem(item.id, { categoria_id: Number(categoriaId), da_casa: daCasa });
        avisar("Lançado. O Racha aprende com isso no próximo extrato");
      } else {
        await descartarItem(item.id);
      }
      avisarAlteracao();
      aoResolver();
    } catch (e) {
      avisar(e.message, { tipo: "erro" });
    } finally {
      setSalvando(false);
    }
  }

  return (
    <li className="revisao">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
        <div className="pilha" style={{ gap: 2, minWidth: 0 }}>
          <strong>{item.descricao_original}</strong>
          <span className="linha-sub">
            {item.data && formatarData(item.data)} · {item.motivo}
          </span>
        </div>
        <strong className="num">{formatarMoeda(item.valor)}</strong>
      </div>
      {item.categoria_sugerida && (
        <div className="confianca" title={`Confiança ${Math.round(confianca * 100)}% (${ORIGEM[item.origem_sugestao] ?? ""})`}>
          <div style={{ width: `${Math.round(confianca * 100)}%` }} />
        </div>
      )}
      <div className="chips" role="group" aria-label="Categoria">
        {opcoes.map((c) => (
          <button key={c.id} type="button" className="chip" aria-pressed={Number(categoriaId) === c.id} onClick={() => setCategoriaId(c.id)}>
            <IconeCategoria nome={c.icone} size={14} /> {c.nome}
            {item.categoria_sugerida?.id === c.id && <span className="linha-sub"> · sugerida</span>}
          </button>
        ))}
      </div>
      <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", justifyContent: "space-between" }}>
        {tipo === "DESPESA" && lar ? (
          <label className="campo campo-check" style={{ minHeight: 0 }}>
            <input type="checkbox" checked={daCasa} onChange={(e) => setDaCasa(e.target.checked)} /> É da casa
          </label>
        ) : (
          <span />
        )}
        <div style={{ display: "flex", gap: 8 }}>
          <button type="button" className="btn btn-p btn-fantasma" disabled={salvando} onClick={() => resolver("descartar")}>
            Descartar
          </button>
          <button type="button" className="btn btn-p btn-primario" disabled={salvando || !categoriaId} onClick={() => resolver("confirmar")}>
            Confirmar
          </button>
        </div>
      </div>
    </li>
  );
}

function FilaRevisao() {
  const fila = useDados(listarRevisao, []);
  const [categorias, setCategorias] = useState([]);
  useEffect(() => {
    listarCategorias().then(setCategorias).catch(() => setCategorias([]));
  }, []);
  return (
    <Card>
      <div className="card-cab">
        <div className="card-cab-texto">
          <h2 className="card-titulo">Para conferir</h2>
          <span className="rotulo">O que o Racha não teve certeza. Cada confirmação ensina o próximo extrato.</span>
        </div>
        <IconeCirculo icone={ListChecks} />
      </div>
      <EstadoCard {...fila} linhas={2} />
      {fila.dados &&
        (fila.dados.length === 0 ? (
          <p className="vazio">Nada para conferir.</p>
        ) : (
          <ul className="lista-itens">
            {fila.dados.map((i) => (
              <ItemRevisao key={i.id} item={i} categorias={categorias} aoResolver={fila.recarregar} />
            ))}
          </ul>
        ))}
    </Card>
  );
}

function Historico({ aoAbrir }) {
  const lista = useDados(listarImportacoes, []);
  const avisar = useToast();
  return (
    <Card>
      <div className="card-cab">
        <h2 className="card-titulo">Importações anteriores</h2>
        <IconeCirculo icone={History} />
      </div>
      <EstadoCard {...lista} linhas={2} />
      {lista.dados &&
        (lista.dados.length === 0 ? (
          <p className="vazio">Nenhuma importação ainda.</p>
        ) : (
          <ul className="lista-itens">
            {lista.dados.map((l) => (
              <li key={l.id} style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between" }}>
                <button type="button" className="btn-link-texto" onClick={() => aoAbrir(l.id)}>
                  <strong>{l.arquivo_nome}</strong>
                  <span className="linha-sub">
                    {new Date(l.created_at).toLocaleDateString("pt-BR")} · {l.lancadas} lançadas · {l.conciliadas} conciliadas · {l.para_revisar} para revisar
                  </span>
                </button>
                <BotaoExcluir
                  rotulo="Desfazer"
                  aoConfirmar={async () => {
                    await desfazerImportacao(l.id);
                    avisar("Importação desfeita: lançamentos e conciliações revertidos");
                    avisarAlteracao();
                  }}
                />
              </li>
            ))}
          </ul>
        ))}
    </Card>
  );
}

export function ImportarPage() {
  const [loteAberto, setLoteAberto] = useState(null);
  const avisar = useToast();

  function aoImportar(lote) {
    setLoteAberto(lote.id);
    avisarAlteracao();
    avisar(
      lote.ja_existia
        ? "Este arquivo já tinha sido importado"
        : `${lote.lancadas + lote.conciliadas} resolvidas sozinhas · ${lote.para_revisar} para conferir`,
    );
  }

  return (
    <>
      <CabecalhoPagina titulo="Importar extrato" subtitulo="Extrato do banco vira lançamento conciliado, com você conferindo só o que for incerto." />
      <div className="grade-2" style={{ alignItems: "start" }}>
        <Envio aoImportar={aoImportar} />
        <FilaRevisao />
      </div>
      {loteAberto && <Resultado loteId={loteAberto} />}
      <Historico aoAbrir={setLoteAberto} />
    </>
  );
}
