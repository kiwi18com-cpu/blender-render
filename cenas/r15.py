# Recriacao r15 (neon / vidro escuro). 8 s.
# Ato 1 (0-3,4 s): titulo com pilula de destaque + 3 moedas de vidro que chegam girando.
# Chicote de camera pra direita (desfoque de movimento).
# Ato 2 (3,6-8 s): monitor de vidro escuro em perspectiva com grafico se desenhando,
# celular ao lado e pilula 3D "NA NUVEM" que tomba pra frente. Faixa de luz varre os reflexos.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *

FIM = 240
s = preparar(FIM, olhar="AgX - Punchy", desfoque_mov=0.5)
mundo_degrade([(0.0, (0.020, 0.085, 0.060)), (0.55, (0.004, 0.022, 0.016)), (1.0, (0.0008, 0.003, 0.0025))],
              luz=(0.004, 0.02, 0.014), forca_luz=1.0, radial=True)
compositor(brilho=-0.55, limiar=0.9, tamanho=8, dispersao=0.006, vinheta=0.35)

VERDE = (0.10, 1.0, 0.42)
VERDE_ESC = (0.015, 0.22, 0.09)
random.seed(7)

# ---------------- materiais
m_neon = luz_pura("neon", VERDE, 9.0)
m_neon_fraco = luz_pura("neon_fraco", VERDE, 1.6)
m_branco_luz = luz_pura("branco_luz", (1, 1, 1), 5.0)
m_vidro_moeda = mat("vidro_moeda", cor=(0.55, 1.0, 0.75), rug=0.03, transm=1.0, ior=1.52, espec=0.8, coat=1.0, coat_rug=0.02)
m_cromo = mat("cromo", cor=(0.95, 0.97, 0.96), rug=0.12, metal=1.0)
m_icone = mat("icone", cor=VERDE, rug=0.2, emis=VERDE, forca=4.0, coat=1.0)
m_pilula = mat("pilula", cor=(0.02, 0.75, 0.22), rug=0.22, coat=1.0, coat_rug=0.03, emis=(0.05, 1.0, 0.35), forca=0.12, sss=0.1)
m_texto_branco = mat("texto_branco", cor=(1, 1, 1), rug=0.3, emis=(1, 1, 1), forca=1.4)
m_texto_preto = mat("texto_preto", cor=(0.005, 0.02, 0.012), rug=0.35)
m_tela = mat("tela", cor=(0.004, 0.012, 0.01), rug=0.08, coat=1.0, coat_rug=0.02)
m_moldura = mat("moldura", cor=(0.02, 0.05, 0.04), rug=0.25, metal=0.6)
m_vermelho = luz_pura("vermelho", (1.0, 0.12, 0.15), 3.0)
m_verde_barra = luz_pura("verde_barra", VERDE, 3.0)
m_grade = luz_pura("grade", (0.12, 0.6, 0.35), 0.18)
m_texto_ui = luz_pura("texto_ui", (0.75, 0.95, 0.85), 1.1)

# ---------------- luzes (estudio escuro)
luz_area("chave", 900, 4.0, (-4, -5, 5), (0, 0, 0.3), cor=(0.85, 1.0, 0.92))
luz_area("recorte_esq", 700, 0.6, (-5, 3, 1), (0, 0, 0), cor=VERDE, tam_y=6)
luz_area("recorte_dir", 700, 0.6, (5, 3, 1), (0, 0, 0), cor=VERDE, tam_y=6)
luz_area("baixo", 300, 6, (0, -2, -4), (0, 0, 0), cor=(0.2, 1.0, 0.5))
softbox("janela_cima", 6, 0.5, 6.0, (0, -3, 4.5), (0, 0, 0))
softbox("janela_lado", 0.5, 4, 4.0, (-5.5, -3, 0.5), (0, 0, 0))
softbox("janela_frente", 5.0, 1.2, 3.5, (-1.5, -6.5, 3.2), (0, 0, 0.1))
softbox("janela_frente2", 0.6, 3.0, 3.0, (3.2, -6.0, 0.2), (0, 0, 0.1))

# =====================================================================
# ATO 1 — centro em x=0
# =====================================================================
# titulo: "A NOVA ERA" + pilula "DOS JOGOS"
t1 = texto("A NOVA ERA", 0.42, "Montserrat-700.ttf", m_texto_branco, loc=(0, 0.2, 1.95), extr=0.01)
pil_dest = caixa("pilula_destaque", 3.1, 0.18, 0.62, raio=0.12, mat=m_pilula, loc=(0, 0.25, 1.3))
t2 = texto("DOS JOGOS", 0.40, "Montserrat-800.ttf", m_texto_preto, loc=(0, 0.13, 1.3), extr=0.025)
# entrada do titulo: sobe e acende
anim(t1, "location", [(1, (0, 0.2, 1.55), "EXPO", "EASE_OUT"), (22, (0, 0.2, 1.95))])
anim(bsdf(m_texto_branco).inputs["Emission Strength"], "default_value", [(1, 0.0, "SINE", "EASE_OUT"), (16, 1.4)])
anim(t1, "scale", [(1, (0.96, 0.96, 0.96), "EXPO", "EASE_OUT"), (22, (1, 1, 1))])
# pilula estica da esquerda pra direita
anim(pil_dest, "scale", [(8, (0.02, 1, 1), "EXPO", "EASE_OUT"), (30, (1, 1, 1))])
anim(t2, "scale", [(14, (0.0, 0.0, 0.0), "BACK", "EASE_OUT", 1.3), (32, (1, 1, 1))])

# moedas de vidro
icones = []
def icone_play(pai):
    pts = [(-0.16, -0.2), (0.22, 0.0), (-0.16, 0.2)]
    return prisma("play", pts, 0.08, m_icone, loc=(0.02, 0, 0), pai=pai, chanfro=0.025)

def icone_x(pai):
    a = caixa("x1", 0.48, 0.08, 0.11, raio=0.04, mat=m_icone, rot=(0, math.radians(45), 0), pai=pai)
    b = caixa("x2", 0.48, 0.08, 0.11, raio=0.04, mat=m_icone, rot=(0, math.radians(-45), 0), pai=pai)
    return a

def icone_nuvem(pai):
    esfera("n1", 0.14, m_icone, loc=(-0.12, 0, -0.03), pai=pai)
    esfera("n2", 0.19, m_icone, loc=(0.05, 0, 0.05), pai=pai)
    esfera("n3", 0.12, m_icone, loc=(0.2, 0, -0.05), pai=pai)
    return caixa("n4", 0.52, 0.2, 0.14, raio=0.07, mat=m_icone, loc=(0.03, 0, -0.1), pai=pai)

X_MOEDAS = (-1.45, 0.0, 1.45)
for i, (x, fn) in enumerate(zip(X_MOEDAS, (icone_play, icone_x, icone_nuvem))):
    flut = vazio("flut%d" % i, (x, 0, 0.05))
    deriva(flut, "location", 2, 0.05, 90, fase=i * 1.7, q0=1, q1=FIM)
    deriva(flut, "rotation_euler", 2, math.radians(6), 120, fase=i * 2.1, q0=1, q1=FIM)
    piv = vazio("moeda%d" % i, (0, 0, 0), pai=flut)
    corpo = disco("vidro%d" % i, 0.5, 0.16, m_vidro_moeda, pai=piv, chanfro=0.07)
    aro = toro("aro%d" % i, 0.5, 0.022, m_neon, rot=(math.radians(90), 0, 0), pai=piv)
    aro2 = toro("aro_int%d" % i, 0.40, 0.008, m_neon_fraco, rot=(math.radians(90), 0, 0), loc=(0, -0.085, 0), pai=piv)
    ic_piv = vazio("ic%d" % i, (0, 0, 0), pai=piv)
    fn(ic_piv)
    q0 = 10 + i * 6
    anim(piv, "location", [(q0, (0, 7.0, -0.6), "EXPO", "EASE_OUT"), (q0 + 30, (0, 0, 0))])
    anim(piv, "rotation_euler", [(q0, (0, 0, math.radians(-200)), "EXPO", "EASE_OUT"), (q0 + 36, (0, 0, 0))])
    anim(piv, "scale", [(q0, (0.4, 0.4, 0.4), "EXPO", "EASE_OUT"), (q0 + 30, (1, 1, 1))])

foco1 = vazio("foco1", (0, 0, 0.3))

# =====================================================================
# ATO 2 — centro em x=14
# =====================================================================
X2 = 14.0
grupo = vazio("ato2", (X2, 0.6, 0.0))
monitor = vazio("monitor", (-0.55, 0.6, 0.15), pai=grupo)
monitor.rotation_euler = (math.radians(6), 0, math.radians(-16))
placa("moldura", 4.3, 2.55, 0.1, 0.12, m_moldura, pai=monitor)
placa("tela", 4.16, 2.41, 0.02, 0.09, m_tela, loc=(0, -0.055, 0), pai=monitor)
# borda neon da tela
for (dx, dz, lx, lz) in ((4.18, 0.012, 0, 1.215), (4.18, 0.012, 0, -1.215), (0.012, 2.43, 2.09, 0), (0.012, 2.43, -2.09, 0)):
    caixa("borda", dx, 0.01, dz, raio=0.004, mat=m_neon_fraco, loc=(lx, -0.07, lz), pai=monitor)
# grade
for k in range(1, 6):
    z = -1.0 + k * 0.36
    caixa("g", 3.6, 0.004, 0.004, raio=0, mat=m_grade, loc=(0.15, -0.068, z), pai=monitor)
for k in range(9):
    x = -1.6 + k * 0.42
    caixa("g", 0.004, 0.004, 2.0, raio=0, mat=m_grade, loc=(x, -0.068, 0.0), pai=monitor)
# barra lateral e textos de interface (blocos)
for k in range(6):
    caixa("ui", 0.32 if k else 0.5, 0.004, 0.05, raio=0.02, mat=m_texto_ui, loc=(-1.82 + (0.09 if k else 0.0), -0.07, 0.95 - k * 0.22), pai=monitor)
# grafico (passeio aleatorio) que se desenha
pts = []
v = -0.35
N = 70
for k in range(N):
    v += random.uniform(-0.09, 0.105)
    v = max(-0.85, min(0.85, v))
    pts.append((-1.45 + 3.15 * k / (N - 1), -0.075, v))
graf = linha("grafico", pts, 0.012, m_neon, pai=monitor)
graf.data.bevel_factor_mapping_end = "SPLINE"
anim(graf.data, "bevel_factor_end", [(110, 0.0, "QUART", "EASE_IN_OUT"), (205, 1.0)])
# velas (barras) que sobem
for k in range(18):
    x = -1.4 + k * 0.18
    alt = random.uniform(0.12, 0.42)
    m = m_verde_barra if random.random() > 0.35 else m_vermelho
    b = caixa("vela", 0.07, 0.01, alt, raio=0.01, mat=m, loc=(x, -0.072, -0.95 + alt / 2), pai=monitor)
    anim(b, "scale", [(112 + k * 3, (1, 1, 0.0), "EXPO", "EASE_OUT"), (130 + k * 3, (1, 1, 1))])

# celular
cel = vazio("celular", (2.35, -0.15, -0.05), pai=grupo)
cel.rotation_euler = (math.radians(4), 0, math.radians(14))
placa("cel_corpo", 0.95, 1.95, 0.09, 0.16, m_moldura, pai=cel)
placa("cel_tela", 0.87, 1.87, 0.02, 0.12, m_tela, loc=(0, -0.05, 0), pai=cel)
pts2 = []
v = -0.2
for k in range(30):
    v += random.uniform(-0.07, 0.085)
    v = max(-0.5, min(0.6, v))
    pts2.append((-0.36 + 0.72 * k / 29, -0.063, v))
g2 = linha("grafico_cel", pts2, 0.008, m_neon, pai=cel)
g2.data.bevel_factor_mapping_end = "SPLINE"
anim(g2.data, "bevel_factor_end", [(125, 0.0, "QUART", "EASE_IN_OUT"), (195, 1.0)])
for k in range(4):
    caixa("ui", 0.5 - k * 0.08, 0.004, 0.04, raio=0.02, mat=m_texto_ui, loc=(-0.1, -0.062, 0.78 - k * 0.12), pai=cel)
anim(cel, "location", [(104, (3.2, -0.15, -2.6), "EXPO", "EASE_OUT"), (140, (2.35, -0.15, -0.05))])
anim(cel, "rotation_euler", [(104, (math.radians(-40), 0, math.radians(30)), "EXPO", "EASE_OUT"), (142, (math.radians(4), 0, math.radians(14)))])

# pilula 3D "NA NUVEM"
pil = vazio("pilula3d", (0.15, -1.25, -0.55), pai=grupo)
caixa("pil_corpo", 2.3, 0.34, 0.62, raio=0.3, mat=m_pilula, pai=pil, seg=12)
texto("NA NUVEM", 0.30, "Montserrat-800.ttf", m_texto_preto, loc=(0, -0.19, 0.0), extr=0.02, chanfro=0.003, pai=pil)
anim(pil, "rotation_euler", [(150, (math.radians(-85), 0, math.radians(-8)), "BACK", "EASE_OUT", 1.4), (178, (math.radians(-4), 0, math.radians(-3)))])
anim(pil, "scale", [(150, (0.5, 0.5, 0.5), "EXPO", "EASE_OUT"), (172, (1, 1, 1))])
anim(pil, "location", [(150, (0.15, -1.25, -1.1), "EXPO", "EASE_OUT"), (176, (0.15, -1.25, -0.55))])

# faixa de luz que varre os reflexos (so aparece no reflexo)
varre = softbox("varredura", 0.35, 6.0, 14.0, (X2 - 6, -4.5, 0.5), (X2, 0.6, 0.0))
anim(varre, "location", [(176, (X2 - 7, -4.5, 0.5), "SINE", "EASE_IN_OUT"), (226, (X2 + 7, -4.5, 0.5))])
luz_area("chave2", 800, 4.0, (X2 - 3, -5, 4), (X2, 0.5, 0), cor=(0.85, 1.0, 0.92))
luz_area("fundo2", 900, 1.0, (X2, 4, 3), (X2, 0.5, 0), cor=VERDE, tam_y=8)

foco2 = vazio("foco2", (X2 + 0.15, -1.25, -0.5))

# =====================================================================
# CAMERA
# =====================================================================
foco = vazio("foco", (0, 0, 0.3))
cam = camera(loc=(0, -8.4, 0.95), lente=50, foco=foco, f=2.2)
cam.rotation_euler = (math.radians(90), 0, 0)
# ato 1: aproxima devagar; chicote 98->114; ato 2: dolly suave + leve orbita
anim(cam, "location", [
    (1, (0, -8.4, 0.95), "SINE", "EASE_IN_OUT"),
    (96, (0.15, -7.6, 0.9), "EXPO", "EASE_IN_OUT"),
    (116, (X2 - 0.4, -8.6, 0.55), "SINE", "EASE_OUT"),
    (FIM, (X2 + 0.35, -7.3, 0.35)),
])
anim(cam, "rotation_euler", [
    (1, (math.radians(90), 0, 0), "SINE", "EASE_IN_OUT"),
    (96, (math.radians(90), 0, math.radians(-1.5)), "EXPO", "EASE_IN_OUT"),
    (116, (math.radians(88), 0, math.radians(0.5)), "SINE", "EASE_OUT"),
    (FIM, (math.radians(88.5), 0, math.radians(-1.5))),
])
anim(foco, "location", [(1, (0, 0, 0.3), "CONSTANT"), (104, (X2 - 0.2, 0.6, 0.2), "EXPO", "EASE_OUT"), (160, (X2 + 0.15, -1.25, -0.5))])
tremor(cam, 0.0025, 45)

renderizar()
