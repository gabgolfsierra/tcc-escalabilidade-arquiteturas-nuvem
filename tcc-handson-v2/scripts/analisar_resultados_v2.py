"""
Analise estatistica dos resultados da triplicata
TCC - Gabriel Gusmao Santino

Le os 27 arquivos _summary.json do k6 e os 27 arquivos _docker_stats.csv,
calcula media e desvio padrao, aplica Kruskal-Wallis e gera graficos.

Uso:
    cd tcc-handson-v2/scripts
    python analisar_resultados_v2.py
"""
import csv
import json
import os
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from scipy import stats

# ---------------------------------------------------------------------------
# Estilo academico
# ---------------------------------------------------------------------------
rcParams["font.family"] = "serif"
rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]
rcParams["font.size"] = 11
rcParams["axes.titlesize"] = 12
rcParams["axes.titleweight"] = "bold"
rcParams["axes.labelsize"] = 11
rcParams["xtick.labelsize"] = 10
rcParams["ytick.labelsize"] = 10
rcParams["legend.fontsize"] = 10
rcParams["figure.dpi"] = 150
rcParams["savefig.dpi"] = 300
rcParams["savefig.bbox"] = "tight"
rcParams["axes.spines.top"] = False
rcParams["axes.spines.right"] = False
rcParams["axes.grid"] = True
rcParams["grid.linestyle"] = "--"
rcParams["grid.linewidth"] = 0.5
rcParams["grid.alpha"] = 0.6

CORES = {
    "Monolito Vertical":   "#1a1a2e",
    "Monolito Horizontal": "#457b9d",
    u"Microsserviços":     "#a8dadc",
}
MARCADORES = {
    "Monolito Vertical":   "o",
    "Monolito Horizontal": "s",
    u"Microsserviços":     "^",
}
HATCH = {
    "Monolito Vertical":   "",
    "Monolito Horizontal": "//",
    u"Microsserviços":     "xx",
}

PERFIS = ["bancario", "telecom", "ecommerce"]
PERFIS_LABEL = {"bancario": u"Bancário", "telecom": "Telecom", "ecommerce": "E-commerce"}
ARQS = {
    "mv": "Monolito Vertical",
    "mh": "Monolito Horizontal",
    "ms": u"Microsserviços",
}

RAIZ = Path(__file__).resolve().parent.parent
DIR_RESULTADOS = RAIZ / "resultados"
DIR_GRAFICOS = RAIZ / "graficos"
DIR_GRAFICOS.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Leitura
# ---------------------------------------------------------------------------

def ler_summary_k6(caminho):
    """Le um arquivo summary do k6."""
    encoding = "utf-8"
    try:
        with open(caminho, encoding=encoding) as f:
            d = json.load(f)
    except (UnicodeDecodeError, json.JSONDecodeError):
        with open(caminho, encoding="utf-8-sig") as f:
            d = json.load(f)

    m = d.get("metrics", {})

    def get(metric, stat="avg"):
        if metric not in m:
            return None
        v = m[metric]
        if isinstance(v, dict):
            return v.get(stat) if v.get(stat) is not None else v.get("values", {}).get(stat)
        return None

    return {
        "lat_avg":  get("http_req_duration", "avg"),
        "lat_med":  get("http_req_duration", "med"),
        "lat_p95":  get("http_req_duration", "p(95)"),
        "lat_p99":  get("http_req_duration", "p(99)"),
        "lat_max":  get("http_req_duration", "max"),
        "vazao":    get("http_reqs", "rate"),
        "reqs":     get("http_reqs", "count"),
        "falhas":   get("http_req_failed", "rate") or 0,
    }


def ler_docker_stats(caminho):
    """Le CSV de docker stats e calcula medias de CPU e memoria."""
    if not Path(caminho).exists():
        return {"cpu_avg": None, "cpu_max": None, "mem_avg_mb": None, "mem_max_mb": None}

    cpu_vals = []
    mem_vals = []

    try:
        with open(caminho, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    cpu = float(row.get("cpu_pct", "0") or "0")
                    mem = float(row.get("mem_usage_mb", "0") or "0")
                    cpu_vals.append(cpu)
                    mem_vals.append(mem)
                except (ValueError, TypeError):
                    continue
    except Exception:
        return {"cpu_avg": None, "cpu_max": None, "mem_avg_mb": None, "mem_max_mb": None}

    if not cpu_vals:
        return {"cpu_avg": None, "cpu_max": None, "mem_avg_mb": None, "mem_max_mb": None}

    return {
        "cpu_avg": float(np.mean(cpu_vals)),
        "cpu_max": float(np.max(cpu_vals)),
        "mem_avg_mb": float(np.mean(mem_vals)),
        "mem_max_mb": float(np.max(mem_vals)),
    }


def coletar_todos_dados():
    dados = {arq: {perfil: [] for perfil in PERFIS} for arq in ARQS.values()}

    if not DIR_RESULTADOS.exists():
        print(f"ERRO: pasta {DIR_RESULTADOS} nao encontrada")
        sys.exit(1)

    total = 0
    for prefixo, nome_arq in ARQS.items():
        for perfil in PERFIS:
            for rep in [1, 2, 3]:
                tag = f"{prefixo}_{perfil}_r{rep}"
                summary = DIR_RESULTADOS / f"{tag}_summary.json"
                stats_csv = DIR_RESULTADOS / f"{tag}_docker_stats.csv"

                if not summary.exists():
                    print(f"  [aviso] nao encontrado: {summary.name}")
                    continue

                d_k6 = ler_summary_k6(summary)
                d_stats = ler_docker_stats(stats_csv)
                dados[nome_arq][perfil].append({**d_k6, **d_stats, "rep": rep})
                total += 1

    print(f"  {total} execucoes carregadas")
    return dados


# ---------------------------------------------------------------------------
# Estatistica
# ---------------------------------------------------------------------------

def estatisticas(valores):
    arr = np.array([v for v in valores if v is not None])
    if len(arr) == 0:
        return {"media": 0, "desvio": 0, "min": 0, "max": 0}
    return {
        "media": float(np.mean(arr)),
        "desvio": float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
    }


def kruskal_wallis_test(dados, metrica):
    resultados = {}
    for perfil in PERFIS:
        grupos = []
        for arq in ARQS.values():
            valores = [d[metrica] for d in dados[arq][perfil] if d.get(metrica) is not None]
            if valores:
                grupos.append(valores)

        if len(grupos) >= 2 and all(len(g) >= 2 for g in grupos):
            try:
                stat, p = stats.kruskal(*grupos)
                resultados[perfil] = {"H": float(stat), "p_valor": float(p), "significativo": p < 0.05}
            except Exception as e:
                resultados[perfil] = {"erro": str(e)}
    return resultados


# ---------------------------------------------------------------------------
# Graficos
# ---------------------------------------------------------------------------

def barras_com_erro(dados, metrica, titulo, ylabel, nome, ylim_max=None, casas=1):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(PERFIS))
    largura = 0.25
    arqs = list(ARQS.values())

    for i, arq in enumerate(arqs):
        medias = []
        desvios = []
        for perfil in PERFIS:
            valores = [d[metrica] for d in dados[arq][perfil] if d.get(metrica) is not None]
            if valores:
                est = estatisticas(valores)
                medias.append(est["media"])
                desvios.append(est["desvio"])
            else:
                medias.append(0)
                desvios.append(0)

        offset = (i - 1) * largura
        barras = ax.bar(
            x + offset, medias, largura,
            yerr=desvios, capsize=4,
            label=arq, color=CORES[arq], hatch=HATCH[arq],
            edgecolor="white", linewidth=0.6,
            error_kw={"elinewidth": 1, "ecolor": "#444"},
        )
        for barra, m, dp in zip(barras, medias, desvios):
            altura = barra.get_height() + dp
            ref = ylim_max or max(max(medias), 1)
            fmt = f"{{:.{casas}f}}"
            ax.text(
                barra.get_x() + barra.get_width() / 2,
                altura + ref * 0.015,
                fmt.format(m),
                ha="center", va="bottom", fontsize=8.5,
            )

    ax.set_title(titulo)
    ax.set_ylabel(ylabel)
    ax.set_xlabel("Perfil de carga")
    ax.set_xticks(x)
    ax.set_xticklabels([PERFIS_LABEL[p] for p in PERFIS])
    if ylim_max:
        ax.set_ylim(0, ylim_max)
    ax.legend(loc="upper left", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(DIR_GRAFICOS / nome)
    plt.close(fig)
    print(f"  Salvo: {nome}")


def linha_degradacao(dados, metrica, titulo, ylabel, nome, vus_x):
    fig, ax = plt.subplots(figsize=(8, 4.5))

    for arq in ARQS.values():
        medias = []
        desvios = []
        for perfil in PERFIS:
            valores = [d[metrica] for d in dados[arq][perfil] if d.get(metrica) is not None]
            if valores:
                est = estatisticas(valores)
                medias.append(est["media"])
                desvios.append(est["desvio"])
            else:
                medias.append(0)
                desvios.append(0)

        ax.errorbar(
            vus_x, medias, yerr=desvios,
            marker=MARCADORES[arq], color=CORES[arq],
            linewidth=1.8, markersize=7, capsize=4,
            label=arq,
        )

    ax.set_title(titulo)
    ax.set_ylabel(ylabel)
    ax.set_xlabel(u"Volume de usuários simultâneos (VUs)")
    ax.set_xticks(vus_x)
    ax.set_xticklabels([f"{v}\n({PERFIS_LABEL[p]})" for v, p in zip(vus_x, PERFIS)])
    ax.legend(loc="upper left", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(DIR_GRAFICOS / nome)
    plt.close(fig)
    print(f"  Salvo: {nome}")


def barras_ecommerce_horizontal(dados, metrica, titulo, xlabel, nome, casas=0):
    fig, ax = plt.subplots(figsize=(7, 3.5))
    arqs = list(reversed(list(ARQS.values())))

    vals = []
    errs = []
    for a in arqs:
        valores = [d[metrica] for d in dados[a]["ecommerce"] if d.get(metrica) is not None]
        est = estatisticas(valores)
        vals.append(est["media"])
        errs.append(est["desvio"])

    cores = [CORES[a] for a in arqs]
    hatches = [HATCH[a] for a in arqs]

    barras = ax.barh(arqs, vals, xerr=errs, capsize=4, color=cores,
                      edgecolor="white", linewidth=0.6,
                      error_kw={"elinewidth": 1, "ecolor": "#444"})
    for barra, h in zip(barras, hatches):
        barra.set_hatch(h)

    for barra, v in zip(barras, vals):
        largura = barra.get_width()
        fmt = f"{{:.{casas}f}}"
        ax.text(largura + max(vals) * 0.02, barra.get_y() + barra.get_height() / 2,
                fmt.format(v), va="center", fontsize=10)

    ax.set_title(titulo)
    ax.set_xlabel(xlabel)
    ax.spines["left"].set_visible(False)
    ax.tick_params(left=False)
    fig.tight_layout()
    fig.savefig(DIR_GRAFICOS / nome)
    plt.close(fig)
    print(f"  Salvo: {nome}")


# ---------------------------------------------------------------------------
# Relatorio
# ---------------------------------------------------------------------------

def gerar_relatorio(dados):
    print("\n" + "=" * 100)
    print(" TABELA COMPLETA - TRIPLICATA")
    print("=" * 100)

    linhas_csv = ["Arquitetura,Perfil,Metrica,Media,DesvioPadrao,Min,Max"]
    metricas_rel = [
        ("lat_avg", u"Latência média (ms)"),
        ("lat_p95", u"Latência p95 (ms)"),
        ("lat_p99", u"Latência p99 (ms)"),
        ("lat_max", u"Latência máxima (ms)"),
        ("vazao",   u"Vazão (req/s)"),
        ("falhas",  "Taxa de falhas"),
        ("cpu_avg", u"CPU média (%)"),
        ("mem_avg_mb", u"Memória média (MB)"),
    ]

    for arq in ARQS.values():
        print(f"\n{arq}")
        print("-" * 100)
        for perfil in PERFIS:
            execucoes = dados[arq][perfil]
            if not execucoes:
                continue
            print(f"  {PERFIS_LABEL[perfil]} ({len(execucoes)} execucoes):")
            for metrica, label in metricas_rel:
                valores = [d[metrica] for d in execucoes if d.get(metrica) is not None]
                if not valores:
                    print(f"    {label:<28} sem dados")
                    continue
                est = estatisticas(valores)
                print(f"    {label:<28} {est['media']:>10.2f}  +/-  {est['desvio']:>8.2f}  [{est['min']:.2f} - {est['max']:.2f}]")
                linhas_csv.append(
                    f"{arq},{PERFIS_LABEL[perfil]},{label},"
                    f"{est['media']:.4f},{est['desvio']:.4f},{est['min']:.4f},{est['max']:.4f}"
                )

    csv_path = DIR_GRAFICOS / "resultados_estatistica.csv"
    csv_path.write_text("\n".join(linhas_csv), encoding="utf-8")
    print(f"\n  CSV salvo: {csv_path}")


def relatorio_kruskal(dados):
    print("\n" + "=" * 100)
    print(" TESTE DE KRUSKAL-WALLIS")
    print("=" * 100)
    print(" H0: as distribuicoes das tres arquiteturas sao iguais")
    print(" H1: pelo menos uma arquitetura difere das demais")
    print(" alpha = 0.05\n")

    linhas_csv = ["Metrica,Perfil,Estatistica_H,p_valor,Rejeita_H0"]

    for metrica, label in [("lat_avg", u"Latência média"), ("lat_p95", u"Latência p95"),
                            ("lat_max", u"Latência máxima"), ("vazao", u"Vazão"),
                            ("cpu_avg", "CPU"), ("mem_avg_mb", u"Memória")]:
        print(f"  {label}:")
        resultados = kruskal_wallis_test(dados, metrica)
        for perfil, r in resultados.items():
            if "erro" in r:
                print(f"    {PERFIS_LABEL[perfil]:<14} erro: {r['erro']}")
                continue
            sig = "*** REJEITA H0" if r["significativo"] else "nao rejeita H0"
            print(f"    {PERFIS_LABEL[perfil]:<14} H={r['H']:>8.3f}   p={r['p_valor']:.6f}   {sig}")
            linhas_csv.append(f"{label},{PERFIS_LABEL[perfil]},{r['H']:.4f},{r['p_valor']:.6f},{'sim' if r['significativo'] else 'nao'}")
        print()

    csv_path = DIR_GRAFICOS / "kruskal_wallis.csv"
    csv_path.write_text("\n".join(linhas_csv), encoding="utf-8")
    print(f"  CSV salvo: {csv_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("\nColetando dados...")
    dados = coletar_todos_dados()

    print("\nGerando graficos...")
    barras_com_erro(dados, "lat_avg",
                    u"Latência média por arquitetura e perfil de carga",
                    u"Latência média (ms)", "fig1_latencia_media.png")
    barras_com_erro(dados, "lat_p95",
                    u"Latência no percentil 95 por arquitetura e perfil de carga",
                    u"Latência p95 (ms)", "fig2_latencia_p95.png")
    barras_com_erro(dados, "lat_max",
                    u"Latência máxima registrada por arquitetura e perfil de carga",
                    u"Latência máxima (ms)", "fig3_latencia_maxima.png", casas=0)
    barras_com_erro(dados, "vazao",
                    u"Vazão (throughput) por arquitetura e perfil de carga",
                    u"Vazão (requisições/s)", "fig4_vazao.png")
    barras_com_erro(dados, "cpu_avg",
                    u"Consumo médio de CPU por arquitetura e perfil de carga",
                    u"CPU (%)", "fig5_cpu.png", casas=1)
    barras_com_erro(dados, "mem_avg_mb",
                    u"Consumo médio de memória por arquitetura e perfil de carga",
                    u"Memória (MB)", "fig6_memoria.png", casas=0)

    vus_x = [50, 150, 400]
    linha_degradacao(dados, "lat_avg",
                     u"Degradação da latência média com aumento de carga",
                     u"Latência média (ms)", "fig7_degradacao_latencia.png", vus_x)
    linha_degradacao(dados, "vazao",
                     u"Evolução da vazão com aumento de carga",
                     u"Vazão (req/s)", "fig8_evolucao_vazao.png", vus_x)

    barras_ecommerce_horizontal(dados, "lat_max",
                                u"Latência máxima no perfil e-commerce (400 VUs)",
                                u"Latência máxima (ms)", "fig9_ecommerce_lat_max.png")

    gerar_relatorio(dados)
    relatorio_kruskal(dados)

    n_graficos = len([f for f in os.listdir(DIR_GRAFICOS) if f.endswith(".png")])
    print(f"\nConcluido. {n_graficos} graficos gerados em {DIR_GRAFICOS}")
