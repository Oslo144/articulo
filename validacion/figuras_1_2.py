import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["font.family"]="Liberation Serif"
def canvas(W,H):
    f=plt.figure(figsize=(W/100,H/100),dpi=200); a=f.add_axes([0,0,1,1]); a.set_xlim(0,W); a.set_ylim(H,0); a.axis("off"); return f,a
def box(a,x,y,w,h): a.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0,rounding_size=14",fc="#f1f1f1",ec="#777",lw=1.2))
def t(a,x,y,s,px,**k): a.text(x,y,s,fontsize=px*.72,va="center",**k)
def arr(a,p,q): a.annotate("",xy=q,xytext=p,arrowprops=dict(arrowstyle="-|>",color="#444",lw=1.4,shrinkA=0,shrinkB=0))
# Figura 1
f,a=canvas(1187,748)
def block(x,y,w,h,title,lines):
    box(a,x,y,w,h); t(a,x+26,y+32,title,25,fontweight="bold")
    for i,l in enumerate(lines): t(a,x+26,y+79+i*31,l,23)
block(20,20,720,190,"Variable independiente",["Modelo predictivo de aprendizaje automático","(Random Forest, Scikit-learn) aplicado a series","históricas de vigilancia epidemiológica"])
block(860,20,307,222,"Fuentes de datos",["SNIS-VE (2017–2019","y 2024)","SUIS (2026)","Serie nacional","semanal de IRAs"])
block(20,300,720,190,"Mecanismos de validación",["• Validación cronológica (principal) y dejando un año fuera","• Líneas base: persistencia, promedio móvil, estacional, logística","• Intervalos por bootstrap por bloques y calibración"])
block(20,580,720,148,"Variable dependiente",["Apoyo al pronóstico y a la alerta temprana de las","IRAs en Bolivia (casos y alertas de incremento)"])
arr(a,(852,115),(750,115)); t(a,800,88,"alimenta",22,ha="center",style="italic",color="#444")
for y,s in ((215,"se evalúa con"),(495,"mide el desempeño sobre")):
    arr(a,(380,y),(380,y+80)); t(a,405,y+38,s,22,style="italic",color="#444")
f.savefig("figuras/fig1.png",dpi=200)
# Figura 2
f,a=canvas(687,641)
S=[("1. Delimitación","Problema, objetivos y matriz de consistencia"),("2. Recolección y unificación","Boletines SNIS-VE y SUIS; 2017–2019, 2024 y 2026"),("3. Control de calidad","Semanas parciales, de prensa y dudosas: exclusión o marca"),("4. Variables y alerta","Rezagos, cambios y semana; alerta: +10 % sobre media de 3 semanas"),("5. Modelado y validación","RF y líneas base; cronológica y LOYO; bootstrap y calibración"),("6. Resultados y panel","Casos a 1 semana, alerta a 1–4 semanas y panel con base SQLite")]
for i,(h,s) in enumerate(S):
    y=8+i*108; box(a,10,y,667,80); t(a,28,y+24,h,21,fontweight="bold"); t(a,28,y+57,s,19)
    if i<5: arr(a,(343,y+82),(343,y+106))
f.savefig("figuras/fig2.png",dpi=200)
