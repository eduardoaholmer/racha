import { Delete } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { listarCategorias } from "../api/categorias";
import { useAuth } from "../context/AuthContext";
import { useFila } from "../context/FilaContext";
import { useToast } from "../context/ToastContext";
import { formatarMoeda, hojeIso } from "../lib/formato";
import { Modal, Segmentado } from "./ui/Controles";
import { IconeCategoria } from "./ui/Icone";

const TECLAS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "00", "0", "apagar"];
const MAX_CENTAVOS = 99999999999;

/** Valor digitado como em app de banco: cada dígito entra pela direita (1 → 0,01; 12 → 0,12; 1234 → 12,34). */
export function centavosParaDecimal(centavos) {
  return (centavos / 100).toFixed(2);
}

export function LancamentoRapido({ aoFechar }) {
  const { lar } = useAuth();
  const { lancar } = useFila();
  const avisar = useToast();
  const [tipo, setTipo] = useState("DESPESA");
  const [centavos, setCentavos] = useState(0);
  const [categorias, setCategorias] = useState([]);
  const [categoriaId, setCategoriaId] = useState(null);
  const [descricao, setDescricao] = useState("");
  const [daCasa, setDaCasa] = useState(false);
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    listarCategorias().then(setCategorias).catch(() => setCategorias([]));
  }, []);

  const doTipo = useMemo(() => categorias.filter((c) => c.tipo === tipo), [categorias, tipo]);
  const escolhida = doTipo.find((c) => c.id === categoriaId) ?? doTipo[0];

  function teclar(t) {
    if (t === "apagar") return setCentavos((c) => Math.floor(c / 10));
    setCentavos((c) => {
      const novo = Number(`${c}${t}`);
      return novo > MAX_CENTAVOS ? c : novo;
    });
  }

  async function salvar() {
    if (!centavos || !escolhida) return;
    setErro(null);
    setEnviando(true);
    try {
      const resultado = await lancar({
        descricao: descricao.trim() || escolhida.nome,
        valor: centavosParaDecimal(centavos),
        data: hojeIso(),
        categoria_id: escolhida.id,
        da_casa: tipo === "DESPESA" && daCasa,
      });
      if (resultado === "enviado") avisar(`${tipo === "DESPESA" ? "Despesa" : "Receita"} de ${formatarMoeda(centavosParaDecimal(centavos))} lançada`);
      aoFechar();
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <Modal titulo="Lançar" aoFechar={aoFechar}>
      <Segmentado
        rotulo="Tipo"
        valor={tipo}
        aoMudar={(v) => {
          setTipo(v);
          setCategoriaId(null);
        }}
        opcoes={[
          { valor: "DESPESA", rotulo: "Despesa" },
          { valor: "RECEITA", rotulo: "Receita" },
        ]}
      />
      <div className={`visor${centavos ? "" : " vazio"}`} aria-live="polite" aria-label={`Valor: ${formatarMoeda(centavosParaDecimal(centavos))}`}>
        <span className="moeda">R$</span>
        <span className="numero">{formatarMoeda(centavosParaDecimal(centavos)).replace("R$ ", "")}</span>
      </div>
      {erro && <p className="mensagem-erro">{erro}</p>}
      {categorias.length > 0 && doTipo.length === 0 && <p className="rotulo">Crie uma categoria de {tipo === "DESPESA" ? "despesa" : "receita"} primeiro.</p>}
      <div className="chips" role="group" aria-label="Categoria">
        {doTipo.map((c) => (
          <button key={c.id} type="button" className="chip" aria-pressed={escolhida?.id === c.id} onClick={() => setCategoriaId(c.id)}>
            <IconeCategoria nome={c.icone} size={15} /> {c.nome}
          </button>
        ))}
      </div>
      <label className="campo">
        <span className="visualmente-oculto">Descrição</span>
        <input value={descricao} onChange={(e) => setDescricao(e.target.value)} placeholder={escolhida ? `Descrição (opcional) — ${escolhida.nome}` : "Descrição"} maxLength={255} />
      </label>
      {tipo === "DESPESA" && lar && (
        <label className="campo campo-check">
          <input type="checkbox" checked={daCasa} onChange={(e) => setDaCasa(e.target.checked)} />É da casa (entra na divisão)
        </label>
      )}
      <div className="teclado">
        {TECLAS.map((t) => (
          <button key={t} type="button" className="tecla" onClick={() => teclar(t)} aria-label={t === "apagar" ? "Apagar dígito" : t}>
            {t === "apagar" ? <Delete size={22} aria-hidden="true" /> : t}
          </button>
        ))}
      </div>
      <button type="button" className="btn btn-primario" style={{ minHeight: 54, fontSize: 16 }} onClick={salvar} disabled={!centavos || !escolhida || enviando}>
        {enviando ? "Salvando…" : "Salvar"}
      </button>
    </Modal>
  );
}
