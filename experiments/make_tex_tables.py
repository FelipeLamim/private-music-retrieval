"""Generate the LaTeX result tables of the report from results/summary/*.json and
results/sealpir/summary.json.

python experiments/make_tex_tables.py  ->  results/report_tables/*.tex (+ results/report_tables/SOURCES.md)

Layout rules (IC PFG report, text width 152 mm): \\footnotesize (9 pt) with no automatic scaling,
two-line headers, at most ~8 columns per table (wide tables are split). Numbers use siunitx \\num{}
(decimal comma set in the preamble). Each table ends with a note naming the raw run directory, and
each file starts with a comment naming the summary file it was computed from.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUM = ROOT / "results" / "summary"
OUT = ROOT / "results" / "report_tables"
SOURCES: list[tuple[str, str]] = []


# ----------------------------------------------------------------------------- helpers

def n(x, nd=2):
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return "--"
    return f"\\num{{{x:.{nd}f}}}"


def med(e, k, scale=1.0):
    v = e.get(k)
    if isinstance(v, dict):
        v = v.get("median")
    return None if v is None else v * scale


def span(e, k, scale=1.0, nd=2):
    v = e.get(k) or {}
    return f"{n(v.get('min', float('nan')) * scale, nd)}--{n(v.get('max', float('nan')) * scale, nd)}"


def load(name):
    return json.loads((SUM / f"{name}.json").read_text(encoding="utf-8"))


def by_name(s):
    return {e["experiment"]: e for e in s["experiments"]}


def hdr(*lines):
    """Header cell; several lines become a \\makecell."""
    return lines[0] if len(lines) == 1 else "\\makecell{" + "\\\\".join(lines) + "}"


def path(p: str) -> str:
    return "\\path{" + p + "}"


def table(name, *, caption, label, colspec, header, rows, note, source, comment, tabcolsep="4pt",
          header_top=None):
    lines = [f"% Gerado por experiments/make_tex_tables.py a partir de {comment}",
             f"% Dados brutos: {source}",
             "\\begin{table}[htbp]", "\\centering", f"\\caption{{{caption}}}", f"\\label{{{label}}}",
             "\\footnotesize", f"\\setlength{{\\tabcolsep}}{{{tabcolsep}}}",
             f"\\begin{{tabular}}{{{colspec}}}", "\\toprule"]
    if header_top:
        lines += header_top
    lines += [" & ".join(header) + " \\\\", "\\midrule"]
    lines += rows
    lines += ["\\bottomrule", "\\end{tabular}", f"\\notatabela{{{note}}}", "\\end{table}", ""]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.tex").write_text("\n".join(lines), encoding="utf-8")
    SOURCES.append((name, source))


def row(*cells):
    return " & ".join(cells) + " \\\\"


LABELS = {
    "did_u8": "Didático, 1~B/\\textit{slot}",
    "did_u16": "Didático, 2~B/\\textit{slot}",
    "opt_u8": "Otimizado, 1~B/\\textit{slot}",
    "opt_u16": "Otimizado, 2~B/\\textit{slot}",
    "opt_u16_exp": "\\makecell[l]{Otimizado, 2~B/\\textit{slot},\\\\consulta expandida}",
    "conv_track": "\\makecell[l]{Convencional: faixa\\\\(sem privacidade)}",
    "conv_db": "\\makecell[l]{Convencional: banco\\\\inteiro (PIR trivial)}",
}
PIR_E1 = ("did_u8", "did_u16", "opt_u8", "opt_u16", "opt_u16_exp")


# ----------------------------------------------------------------------------- E1

def table_e1():
    s = load("e1_main")
    E = by_name(s)
    run = s["run"]
    rows = []
    for k in PIR_E1 + ("conv_track", "conv_db"):
        e = E[k]
        q = med(e, "query_body")
        precision = 3 if k.startswith("conv_") else 2
        rows.append(row(LABELS[k], n(med(e, "total_s"), precision), span(e, "total_s", 1, precision), n(med(e, "ttfa_ms"), 1),
                        n(q / 1e3, 1) if q else "--", n(med(e, "wire_rx", 1e-6), 1), n(med(e, "expansion_rx"), 2)))
    table("tab_e1", label="tab:e1",
          caption="E1: recuperação de uma faixa completa do catálogo \\code{full} (10 faixas, 166--193~s); "
                  "mediana e mínimo--máximo de 15 recuperações (5 por faixa, faixas 2, 3 e 6)",
          colspec="@{}lrrrrrr@{}",
          header=[hdr("Configuração"), hdr("Recuperação", "mediana (s)"), hdr("Recuperação", "mín.--máx. (s)"),
                  hdr("TTFA", "(ms)"), hdr("Consulta", "(kB)"), hdr("Recebido", "(MB)"), hdr("Expansão", "(×)")],
          rows=rows, source=run, comment="results/summary/e1_main.json",
          note='TTFA: tempo até o primeiro bloco de áudio decifrado. Recebido: bytes lidos do soquete pelo cliente (cabeçalhos HTTP e corpos). Expansão: bytes recebidos por byte de PCM entregue. Política \\code{pad}; um processo servidor. Consulta: corpo criptográfico online, sem material de sessão. As linhas convencionais têm três casas decimais no tempo para evitar arredondamento a zero.')

    rows = []
    for k in PIR_E1:
        e = E[k]
        rows.append(row(LABELS[k], n(med(e, "query_gen_ms"), 1), n(med(e, "server_prepare_ms"), 1),
                        n(med(e, "server_compute_s"), 2), n(med(e, "client_decode_s"), 2),
                        n(med(e, "server_compute_ms_per_block"), 2), n(med(e, "client_decode_ms_per_block"), 2),
                        n(med(e, "response_bytes_per_block") / 1e3, 1)))
    table("tab_e1_decomp", label="tab:e1-decomp",
          caption="E1: decomposição dos custos por recuperação e por bloco (medianas)",
          colspec="@{}lrrrrrrr@{}",
          header_top=["& \\multicolumn{4}{c}{Por recuperação} & \\multicolumn{3}{c}{Por bloco} \\\\",
                      "\\cmidrule(lr){2-5}\\cmidrule(l){6-8}"],
          header=[hdr("Configuração"), hdr("Gerar", "consulta (ms)"), hdr("Preparo", "serv. (ms)"),
                  hdr("Servidor", "(s)"), hdr("Cliente", "(s)"), hdr("Servidor", "(ms)"), hdr("Cliente", "(ms)"),
                  hdr("Resposta", "(kB)")],
          rows=rows, source=run, comment="results/summary/e1_main.json",
          note="Servidor: avaliação homomórfica e serialização das respostas (medidas no servidor). "
               "Cliente: desserialização, decifração e decodificação. Preparo serv.: desserialização da consulta, "
               f"expansão (modo expandido) e transformação para NTT.")

    rows = []
    for k in PIR_E1 + ("conv_track", "conv_db"):
        e = E[k]
        keys = e["client_setup"].get("session_setup_body_bytes")
        rows.append(row(LABELS[k], str(e["num_blocks"]) if e.get("num_blocks") else "--",
                        n(e["server_cpu_s_per_retrieval"], 2), n(med(e, "client_cpu_s"), 2),
                        n(e["server_hwm_mib"], 0), n(e["client_hwm_mib"], 0),
                        n(e["server_preprocess_s"], 2) if e.get("server_preprocess_s") is not None else "--",
                        n(keys / 1e3, 1) if keys else ("0" if keys == 0 else "--")))
    table("tab_e1_rec", label="tab:e1-rec",
          caption="E1: processamento, memória e custos únicos de cada configuração",
          colspec="@{}lrrrrrrr@{}",
          header=[hdr("Configuração"), hdr("Blocos"), hdr("CPU serv.", "(s/rec.)"), hdr("CPU cliente", "(s/rec.)"),
                  hdr("RSS serv.", "(MiB)"), hdr("RSS cliente", "(MiB)"), hdr("Pré-proc.", "(s)"),
                  hdr("Sessão", "(kB)")],
          rows=rows, source=run, comment="results/summary/e1_main.json",
          note="CPU: tempo de usuário e de sistema por recuperação (servidor: \\code{/proc/<pid>/stat} durante toda a "
               "execução, dividido pelo número de recuperações). RSS: pico de memória residente (\\code{VmHWM}). "
               "Pré-proc.: codificação do banco na inicialização (custo único). Sessão: material público enviado "
               f"uma vez por sessão (contexto público ou chaves de Galois).")


# ----------------------------------------------------------------------------- E2

# same short labels as in the E2 figure (experiments/analyze.py, fig_e2); details in the table note
ABL = {
    "ref": "Referência",
    "db_plain": "Banco sem NTT",
    "db_raw": "Sem pré-processamento",
    "no_modsw": "Sem troca de módulo",
    "no_seed": "Consulta sem semente",
    "workers2": "2 processos",
    "workers4": "4 processos",
    "batch1": "1 bloco por pedido",
    "batch32": "32 blocos por pedido",
    "w4_batch32": "4 processos, 32 blocos",
    "stop_policy": "Política \\code{stop}",
}


def table_e2():
    s = load("e2_ablation")
    E = by_name(s)
    run = s["run"]
    rows = [row(lab, n(med(E[k], "total_s"), 2), span(E[k], "total_s", 1, 2),
                n(med(E[k], "server_compute_ms_per_block"), 2), n(med(E[k], "client_decode_s"), 2),
                n(med(E[k], "query_body") / 1e3, 1), n(med(E[k], "wire_rx", 1e-6), 1), n(E[k]["server_hwm_mib"], 0))
            for k, lab in ABL.items()]
    table("tab_e2", label="tab:e2",
          caption="E2: ablação e variante combinada em torno da configuração otimizada (catálogo \\code{full}); "
                  "mediana e mínimo--máximo de 6 recuperações",
          colspec="@{}lrrrrrrr@{}", tabcolsep="4pt",
          header_top=["& \\multicolumn{2}{c}{Recuperação (s)} & & & & & \\\\", "\\cmidrule(lr){2-3}"],
          header=[hdr("Variante"), hdr("mediana"), hdr("mín.--máx."),
                  hdr("Serv./bloco", "(ms)"), hdr("Cliente", "(s)"), hdr("Consulta", "(kB)"), hdr("Recebido", "(MB)"),
                  hdr("Mem. serv.", "(MiB)")],
          rows=rows, source=run, comment="results/summary/e2_ablation.json",
          note='Referência: \\textit{backend} otimizado com 2~B/\\textit{slot}, banco na forma NTT, troca de módulo, consulta seletora com semente, um processo servidor, pedidos de 8 blocos (o primeiro, de 1) e política \\code{pad}. Banco sem NTT: textos claros codificados, fora da forma NTT; sem pré-processamento: codificação a cada pedido. A política \\code{stop} revela o comprimento da faixa (vazamento L3). Com mais de um processo servidor, o tempo efetivo por bloco é o máximo dos tempos dos trabalhadores no lote dividido pelo número de blocos, e a memória soma os máximos residentes por processo. Cliente: desserialização, decifração e decodificação de todos os blocos. Faixas 3 e 6 (175,9~s e 192,7~s).')



# ----------------------------------------------------------------------------- E3

RS = (2, 5, 10, 20, 40, 80, 160)


def table_e3():
    s = load("e3_catalog")
    E = by_name(s)
    run = s["run"]
    rows = []
    for R in RS:
        o, x = E[f"opt_u16_R{R}"], E[f"opt_u16_exp_R{R}"]
        d = E.get(f"did_u8_R{R}")
        rows.append(row(str(R), n(med(o, "total_s"), 2), n(med(o, "ttfa_ms"), 0), n(med(x, "total_s"), 2),
                        n(med(x, "ttfa_ms"), 0), n(med(x, "server_prepare_ms"), 1), n(med(d, "total_s"), 2) if d else "--",
                        n(med(o, "server_compute_ms_per_block"), 2)))
    table("tab_e3", label="tab:e3",
          caption="E3: tempos em função do número de faixas $R$ (faixas de 30~s, 118 blocos de 8192~B); medianas de 6 recuperações",
          colspec="@{}rrrrrrrr@{}",
          header_top=["& \\multicolumn{2}{c}{Seletor} & \\multicolumn{3}{c}{Expandida} & & \\\\",
                      "\\cmidrule(lr){2-3}\\cmidrule(lr){4-6}"],
          header=[hdr("$R$"), hdr("Recuperação", "(s)"), hdr("TTFA", "(ms)"), hdr("Recuperação", "(s)"), hdr("TTFA", "(ms)"),
                  hdr("Preparo", "(ms)"), hdr("Didático", "1~B (s)"), hdr("Serv./bloco", "(ms)")],
          rows=rows, source=run, comment="results/summary/e3_catalog.json",
          note='Seletor e Expandida: \\textit{backend} otimizado com 2~B/\\textit{slot}. Preparo: desserialização, expansão e preparação da consulta no servidor no modo expandido. Didático: medido até $R = 40$. Serv./bloco: modo seletor (semelhante no expandido).')

    rows = []
    for R in RS:
        o, x, c = E[f"opt_u16_R{R}"], E[f"opt_u16_exp_R{R}"], E[f"conv_db_R{R}"]
        rows.append(row(str(R), n(med(o, "query_body") / 1e3, 1), n(med(x, "query_body") / 1e3, 1),
                        n((x["client_setup"]["session_setup_body_bytes"] or 0) / 1e3, 0), n(med(o, "wire_rx", 1e-6), 2),
                        n(med(c, "wire_rx", 1e-6), 1), n(o["server_hwm_mib"], 0)))
    table("tab_e3_bytes", label="tab:e3-bytes",
          caption="E3: comunicação e memória em função do número de faixas $R$ (faixas de 30~s); medianas",
          colspec="@{}rrrrrrr@{}",
          header=[hdr("$R$"), hdr("Consulta", "seletor (kB)"), hdr("Consulta", "expandida (kB)"), hdr("Chaves de", "Galois (kB)"),
                  hdr("Recebido", "PIR (MB)"), hdr("Recebido banco", "inteiro (MB)"), hdr("RSS serv.", "(MiB)")],
          rows=rows, source=run, comment="results/summary/e3_catalog.json",
          note="Chaves de Galois: enviadas uma vez por sessão no modo expandido. Recebido PIR: igual nos dois modos de "
               "consulta. Banco inteiro: download trivial de todas as faixas; a faixa convencional isolada recebe "
               f"sempre 0,96~MB.")


# ----------------------------------------------------------------------------- E4

def table_e4():
    s = load("e4_duration")
    E = by_name(s)
    e1 = by_name(load("e1_main"))
    run = s["run"]
    rows = []
    for d in (10, 30, 60, 120):
        o, c = E[f"opt_u16_d{d}"], E[f"conv_track_d{d}"]
        dd = E.get(f"did_u8_d{d}")
        rows.append(row(str(d), str(o["num_blocks"]), n(med(o, "total_s"), 3), n(med(o, "ttfa_ms"), 1),
                        n(med(dd, "total_s"), 2) if dd else "--", n(med(o, "wire_rx", 1e-6), 2),
                        n(med(c, "wire_rx", 1e-6), 2), n(med(o, "throughput_x"), 0)))
    o = e1["opt_u16"]
    rows.append(row("166--193", str(o["num_blocks"]), n(med(o, "total_s"), 3), n(med(o, "ttfa_ms"), 1),
                    n(med(e1["did_u8"], "total_s"), 2), n(med(o, "wire_rx", 1e-6), 2),
                    n(med(e1["conv_track"], "wire_rx", 1e-6), 2), n(med(o, "throughput_x"), 0)))
    table("tab_e4", label="tab:e4",
          caption="E4: escala com a duração das faixas ($R = 10$); medianas de 6 recuperações (última linha: E1, 15 recuperações)",
          colspec="@{}rrrrrrrr@{}",
          header=[hdr("Duração", "(s)"), hdr("Blocos"), hdr("Otimizado", "(s)"), hdr("TTFA", "(ms)"), hdr("Didático", "1~B (s)"),
                  hdr("Recebido", "PIR (MB)"), hdr("Recebido", "conv. (MB)"), hdr("Vazão", "(×)")],
          rows=rows, source=run + " e " + load("e1_main")["run"], comment="results/summary/e4_duration.json e e1_main.json",
          note="Vazão: segundos de áudio recuperados por segundo de relógio, configuração otimizada. Didático: medido "
               f"até 60~s e no catálogo completo.")


# ----------------------------------------------------------------------------- E6

def table_e6():
    s = load("e6_link")
    E = by_name(s)
    run = s["run"]
    names = {"opt_u16": "Otimizado, 2~B", "did_u8": "Didático, 1~B", "conv_track": "Convencional"}
    rows = []
    for rate in (5, 10, 25):
        for base, lab in names.items():
            e = E[f"{base}_{rate}mbps"]
            pm1, pm0 = e["playback_model"]["1"], e["playback_model"]["0.256"]
            rows.append(row(str(rate), lab, n(med(e, "total_s"), 2), n(med(e, "throughput_x"), 2), ("$<1$" if base == "conv_track" and rate >= 10 else n(med(e, "ttfa_ms"), 0)),
                            ("$<0{,}01$" if base == "conv_track" else n(pm1["startup_s"]["median"], 2)), f"{pm1['stalls']['median']:.0f}/{pm1['stalls']['max']:.0f}",
                            n(pm1["stall_s"]["median"], 2), f"{pm0['stalls']['median']:.0f}/{pm0['stalls']['max']:.0f}"))
        if rate != 25:
            rows.append("\\addlinespace")
    table("tab_e6", label="tab:e6",
          caption="E6: enlace de descida \\emph{emulado} (catálogo \\code{mini}, faixas de 12--20~s); medianas de 4 "
                  "recuperações e modelo de reprodução aplicado às chegadas medidas",
          colspec="@{}rlrrrrrrr@{}", tabcolsep="3.5pt",
          header_top=["& & & & & \\multicolumn{3}{c}{\\textit{Buffer} de 1~s} & \\textit{Buffer} 0,256~s \\\\",
                      "\\cmidrule(lr){6-8}\\cmidrule(l){9-9}"],
          header=[hdr("Mbit/s"), hdr("Configuração"), hdr("Recup.", "(s)"), hdr("Vazão", "(×)"), hdr("TTFA", "(ms)"),
                  hdr("Início", "(s)"), hdr("Paradas", "med./máx."), hdr("Parado", "(s)"), hdr("Paradas", "med./máx.")],
          rows=rows, source=run, comment="results/summary/e6_link.json",
          note='Emulação: taxa média de escrita no servidor, sobre \\textit{loopback}; pedaços de 16~KiB no PIR e 64~KiB no convencional são enviados antes da espera, o que antecipa o início modelado convencional. Não há latência, perdas nem dinâmica de TCP de uma rede real. Vazão abaixo de 1: a recuperação é mais lenta que a reprodução. Modelo de reprodução: Seção~\\ref{sec:metricas}.')



# ----------------------------------------------------------------------------- SealPIR

def table_sealpir():
    sp = json.loads((ROOT / "results" / "sealpir" / "summary.json").read_text(encoding="utf-8"))
    t = sp["trials"]
    e3 = by_name(load("e3_catalog"))

    def tm(label, key):
        v = t[label]["timings_ms"].get(key)
        return v.get("median") if isinstance(v, dict) else v

    def sz(label, key):
        v = t[label]["sizes_bytes"].get(key)
        return v.get("median") if isinstance(v, dict) else v

    rows = []
    for R in (10, 20, 40):
        for size in (8192, 10240):
            lab = f"A_R{R}_S{size}"
            payload = sz(lab, "payload_bytes") or size
            rows.append(row(f"SealPIR, itens de {size}~B", str(R), n(sz(lab, "query") / 1e3, 1), n(sz(lab, "galois_keys") / 1e6, 2),
                            n(sz(lab, "reply") / 1e3, 1), n(sz(lab, "reply") * 8192 / payload / 1e3, 1),
                            n(tm(lab, "server_reply_total"), 2), n(tm(lab, "reuse_server_block_total"), 2)))
        o, x = e3[f"opt_u16_R{R}"], e3[f"opt_u16_exp_R{R}"]
        rows.append(row("\\makecell[l]{Este trabalho, seletor\\\\(expandida)}", str(R),
                        f"\\makecell[r]{{{n(med(o, 'query_body') / 1e3, 1)}\\\\({n(med(x, 'query_body') / 1e3, 1)})}}",
                        f"\\makecell[r]{{0\\\\({n((x['client_setup']['session_setup_body_bytes'] or 0) / 1e6, 2)})}}",
                        n(med(o, "response_bytes_per_block") / 1e3, 1), n(med(o, "response_bytes_per_block") / 1e3, 1),
                        "--", n(med(o, "server_compute_ms_per_block"), 2)))
        if R != 40:
            rows.append("\\addlinespace")
    src = "results/sealpir/summary.json e " + load("e3_catalog")["run"]
    table("tab_sealpir", label="tab:sealpir",
          caption="SealPIR (C++, SEAL 4.0.0) e este trabalho (Python, SEAL 4.1.1) por bloco, $d = 1$; medianas",
          colspec="@{}lrrrrrrr@{}", tabcolsep="3.5pt",
          header=[hdr("Implementação"), hdr("$R$"), hdr("Consulta", "(kB)"), hdr("Chaves", "(MB)"), hdr("Resposta", "(kB)"),
                  hdr("Resposta por", "8192~B (kB)"), hdr("Serv. API", "(ms)"), hdr("Serv. reuso", "(ms)")],
          rows=rows, source=src, comment="results/sealpir/summary.json e results/summary/e3_catalog.json",
          note="O SealPIR empacota 20 bits por posição ($\\log t = 20$): um texto claro comporta até \\num{10240}~B; com itens "
               "de 8192~B ele fica parcialmente vazio. Chaves: chaves de Galois; o SealPIR gera os 12 elementos, este "
               "trabalho só os $\\lceil \\log_2 R \\rceil$ do modo expandido. Serv. API: \\code{generate\\_reply} do "
               "SealPIR, que refaz a expansão a cada bloco. Serv. reuso: produtos, NTT inversa, troca de módulo e "
               "serialização com a consulta já expandida; neste trabalho, o tempo de servidor por bloco. "
               "SealPIR: 10 repetições. Versões do SEAL e compiladores diferentes.")


def main():
    table_e1()
    table_e2()
    table_e3()
    table_e4()
    table_e6()
    table_sealpir()
    lines = ["# Sources of generated report tables", ""]
    for name, src in SOURCES:
        lines.append(f"- `results/report_tables/{name}.tex` <- `{src}` (via `results/summary/`)")
    (OUT / "SOURCES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
