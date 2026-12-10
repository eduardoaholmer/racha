import { Send, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import { Card } from "../components/ui/Card";
import { CabecalhoPagina } from "../components/ui/Controles";
import { formatarMoeda } from "../lib/formato";

const perguntar = (corpo) => api.post("/assistente", corpo);

function Mensagem({ m, aoEscolher }) {
  if (m.autor === "voce") {
    return (
      <div className="balao balao-voce">
        <p>{m.texto}</p>
      </div>
    );
  }
  return (
    <div className="balao balao-racha">
      <p>{m.texto}</p>
      {m.dados?.length > 0 && (
        <table className="linhas" style={{ marginTop: 8 }}>
          <tbody>
            {m.dados.map((d, i) => (
              <tr key={i}>
                <th scope="row">
                  {d.rotulo}
                  {d.detalhe && <span className="linha-sub" style={{ display: "block" }}>{d.detalhe}</span>}
                </th>
                <td className="num">{formatarMoeda(d.valor)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {m.opcoes?.length > 0 && (
        <div className="chips" style={{ marginTop: 8 }}>
          {m.opcoes.map((o) => (
            <button key={o.intencao} type="button" className="chip" onClick={() => aoEscolher(o)}>
              {o.rotulo}
            </button>
          ))}
        </div>
      )}
      {m.entendi && <p className="linha-sub entendi">Entendi: {m.entendi}</p>}
      {m.sugestoes?.length > 0 && (
        <div className="chips" style={{ marginTop: 6 }}>
          {m.sugestoes.map((s) => (
            <button key={s} type="button" className="chip" onClick={() => aoEscolher({ pergunta: s })}>
              {s}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function AssistentePage() {
  const [mensagens, setMensagens] = useState([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [sugestoes, setSugestoes] = useState([]);
  const contexto = useRef(null);
  const fim = useRef(null);

  useEffect(() => {
    api.get("/assistente/sugestoes").then((r) => setSugestoes(r.sugestoes)).catch(() => setSugestoes([]));
  }, []);

  useEffect(() => {
    fim.current?.scrollIntoView({ behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }, [mensagens]);

  async function enviar(pergunta, intencao) {
    const limpa = pergunta.trim();
    if (!limpa || enviando) return;
    setMensagens((m) => [...m, { autor: "voce", texto: limpa }]);
    setTexto("");
    setEnviando(true);
    try {
      const r = await perguntar({ pergunta: limpa, contexto: contexto.current, intencao });
      if (r.contexto) contexto.current = r.contexto;
      setMensagens((m) => [...m, { autor: "racha", ...r }]);
    } catch (e) {
      setMensagens((m) => [...m, { autor: "racha", texto: e.rede ? "Sem conexão agora. Tente de novo quando a rede voltar." : e.message }]);
    } finally {
      setEnviando(false);
    }
  }

  function escolher(opcao) {
    if (opcao.intencao) {
      const ultima = [...mensagens].reverse().find((m) => m.autor === "voce");
      enviar(ultima?.texto ?? opcao.rotulo, opcao.intencao);
    } else {
      enviar(opcao.pergunta);
    }
  }

  return (
    <>
      <CabecalhoPagina titulo="Pergunte ao Racha" subtitulo="Em português, sobre os gastos de vocês ou sobre o app. Funciona sem IA externa: seus dados não saem do servidor." />
      <Card className="chat">
        <div className="chat-mensagens" aria-live="polite">
          {mensagens.length === 0 && (
            <div className="chat-vazio">
              <Sparkles size={28} aria-hidden="true" />
              <p>Experimente:</p>
              <div className="chips" style={{ flexWrap: "wrap", justifyContent: "center" }}>
                {sugestoes.map((s) => (
                  <button key={s} type="button" className="chip" onClick={() => enviar(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {mensagens.map((m, i) => (
            <Mensagem key={i} m={m} aoEscolher={escolher} />
          ))}
          {enviando && <div className="balao balao-racha digitando" aria-label="Respondendo">…</div>}
          <div ref={fim} />
        </div>
        <form
          className="chat-entrada"
          onSubmit={(e) => {
            e.preventDefault();
            enviar(texto);
          }}
        >
          <label className="visualmente-oculto" htmlFor="pergunta">Sua pergunta</label>
          <input id="pergunta" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Quanto gastamos com mercado este mês?" maxLength={300} autoComplete="off" />
          <button type="submit" className="btn btn-primario btn-icone" aria-label="Enviar" disabled={!texto.trim() || enviando}>
            <Send size={18} aria-hidden="true" />
          </button>
        </form>
      </Card>
    </>
  );
}
