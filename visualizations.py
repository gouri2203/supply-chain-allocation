import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns, networkx as nx, pandas as pd

def make_charts(data, fr, table, util, sens, outs, elig, out):
    sns.set_theme(style="whitegrid")
    base = outs["S1 Baseline"]; used = base.plant.value_counts()
    def save(name):
        plt.tight_layout(); plt.savefig(out/f"{name}.png", dpi=160); plt.close()
    # 1 network: plants -> ports -> destination, from baseline flows
    flows = base.groupby(["plant", "Origin Port"]).size()
    g = nx.DiGraph()
    for (p, q0), n in flows.items():
        q = q0 + "\norigin"
        g.add_edge(p, q, n=n); g.add_edge(q, "PORT09\ndest.", n=g.get_edge_data(q, "PORT09\ndest.", {"n":0})["n"]+n)
    plants = sorted(flows.index.get_level_values(0).unique()); ports = [q + "\norigin" for q in sorted(flows.index.get_level_values(1).unique())]
    pos = {p:(0,-i) for i,p in enumerate(plants)}
    pos.update({q:(1,-i*(len(plants)-1)/max(1,len(ports)-1)) for i,q in enumerate(ports)})
    pos["PORT09\ndest."] = (2,-(len(plants)-1)/2)
    plt.figure(figsize=(9,6))
    nx.draw(g,pos,with_labels=True,node_size=2400,font_size=8,node_color="#cfe3f5",
            width=[1+g[a][b]["n"]/1500 for a,b in g.edges()])
    nx.draw_networkx_edge_labels(g,pos,{(a,b):g[a][b]["n"] for a,b in g.edges()},font_size=8,label_pos=.35)
    save("fig1_network")
    def bar(series, name, title, ylabel, log=False, fmt="{:,.0f}"):
        plt.figure(figsize=(9,4.5)); ax = series.plot.bar(color="#3b76af")
        ax.set_title(title); ax.set_ylabel(ylabel); ax.set_xlabel("")
        if log: ax.set_yscale("log")
        ax.bar_label(ax.containers[0], labels=[fmt.format(v) for v in series], fontsize=8)
        plt.xticks(rotation=30, ha="right"); save(name)
    bar(used, "fig2_allocation", "Baseline orders per plant", "Orders (log scale)", True)
    bar(util.loc[used.index, "S1 Baseline"], "fig3_utilisation", "Baseline nine-day capacity utilisation", "Percent", fmt="{:.1f}%")
    bar(base.groupby("plant").cost.sum().sort_values(ascending=False)/1e6, "fig4_cost",
        "Baseline warehouse cost by plant", "Million cost units", True, "{:.3f}")
    bar(table.set_index("scenario").cost/1e6, "fig5_scenarios",
        "Scenario warehouse cost (compare only with unassigned counts)", "Million cost units", fmt="{:.2f}")
    bar(fr.status.value_counts(), "fig6_freight", "Freight pricing coverage", "Orders")
    ax = table.set_index("scenario")[["assigned","unassigned"]].plot.bar(stacked=True, figsize=(9,4.5))
    ax.set_title("Demand against assigned orders"); ax.set_ylabel("Orders"); ax.set_xlabel("")
    for i,r in table.iterrows(): ax.text(i, r.orders+80, f"{r.unassigned} unassigned", ha="center", fontsize=8)
    ax.set_ylim(0, 12500); ax.legend(loc="upper left", ncol=2); plt.xticks(rotation=30, ha="right"); save("fig7_demand")
    s = sens[sens.test=="Capacity factor"]
    plt.figure(figsize=(8,4)); plt.plot(s.value, s.unassigned, marker="o")
    for a,b in zip(s.value,s.unassigned): plt.annotate(b,(a,b),fontsize=8)
    plt.title("Unassigned orders against capacity factor (9 days)"); plt.xlabel("Capacity factor"); plt.ylabel("Unassigned orders"); save("fig8_sensitivity")
