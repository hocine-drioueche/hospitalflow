"""Regenerate the README's figure from archived experiment results.
Optional dependency: matplotlib (the app does not require this script)."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results/release"
def load(group):
    return pd.read_csv(RESULTS / group / "replications.csv")
def ci(a, b):
    d = a - b
    m = d.mean()
    w = t.ppf(.975, len(d)-1) * d.std(ddof=1) / len(d)**.5
    return m, w
urgent = load("urgences").pivot(index="seed", columns="scenario", values="attente_urgences_p90_min")
opt = load("optimisation")
sens = load("sensibilites")
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":11, "axes.spines.top":False, "axes.spines.right":False, "axes.labelcolor":"#17374b", "xtick.color":"#17374b","ytick.color":"#17374b"})
fig, axes = plt.subplots(1,3,figsize=(15,5.1),facecolor="#f5f9fb",layout="constrained",gridspec_kw={"width_ratios":[1,1.3,1.25]})
blue, teal, coral, gray = "#185774","#007C88","#C56D56","#708691"
for ax in axes:
    ax.set_facecolor("#f5f9fb")
    ax.grid(axis="x",alpha=.18)
    ax.set_axisbelow(True)
a=axes[0]
values=[urgent["S0"].mean(),urgent["S0_astreinte"].mean()]
a.barh(["S0","Disponibilité\nspécialisée"],values,color=[gray,teal],height=.48)
a.invert_yaxis();a.set_xlim(0,215);a.set_xlabel("minutes")
for i,v in enumerate(values):a.text(v+3,i,f"{v:.1f}",va="center",color=blue,fontweight="bold")
a.set_title("A. P90 urgences\n365 j · 10 réplications",loc="left",fontweight="bold",color=blue)
b=axes[1]
p=opt.pivot(index="seed",columns="scenario",values="terminees")
labels=["Glouton","CP-SAT","R1","R2","SSPI +6"]
for i,key in enumerate(["GREEDY_final","OPT_final","R1_final","R2_final","SSPI_plus6"]):
    m,w=ci(p[key],p["S3"])
    b.errorbar(m,i,xerr=w,fmt="o",color=teal if i==1 else blue,capsize=4,markersize=7)
b.axvline(0,color=gray,linestyle="--",linewidth=1.2);b.set_yticks(range(5),labels);b.invert_yaxis();b.set_xlabel("Parcours terminés : écart vs S3 (IC95 %)")
b.set_title("B. Programmation\n30 j · 10 réplications",loc="left",fontweight="bold",color=blue)
c=axes[2]
means=sens.assign(rate=sens.terminees/sens.demandes*100).groupby("scenario").rate.mean()
keys=["D90","S3","D110","M100","SSPI_plus6"]
vals=[means[k] for k in keys]
c.barh(["Demande −10 %","Référence S3","Demande +10 %","Mix court 100 %","SSPI +6"],vals,color=[teal,gray,coral,blue,blue],height=.5)
c.invert_yaxis();c.set_xlim(0,112);c.set_xlabel("Part des demandes terminées (%)")
for i,v in enumerate(vals):c.text(v+1.5,i,f"{v:.1f} %",va="center",color=blue,fontweight="bold")
c.set_title("C. Sensibilité\n30 j · 20 réplications",loc="left",fontweight="bold",color=blue)
fig.suptitle("HospitalFlow  |  Résultats simulés — données fictives, non validés aux HUG",fontsize=16,fontweight="bold",color=blue)
fig.savefig(Path(__file__).with_name("resultats.png"),dpi=170,bbox_inches="tight")
