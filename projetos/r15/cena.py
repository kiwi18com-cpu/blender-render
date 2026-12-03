# r15 (neon / vidro escuro), 8 s. So objetos em 3D; telas e rotulos sao texturas 2D (texturas/),
# titulos sao HyperFrames por cima (frente/).
# Ato 1 (0-3,3 s): 3 moedas de vidro chegam girando (titulo 2D em cima).
# Chicote de camera (3,2-3,9 s). Ato 2: monitor e celular com telas reais, linha neon
# que se desenha sobre o grafico, pilula 3D "NA NUVEM" tomba pra frente, faixa de luz varre os reflexos.
import sys, os, math, random
AQUI_P = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI_P, "..", "..", "cenas")))
from comum import *

TX = os.path.join(AQUI_P, "texturas", "out")
FIM = 240
s = preparar(FIM, olhar="AgX - Punchy", desfoque_mov=0.5)
mundo_degrade([(0.0, (0.020, 0.085, 0.060)), (0.55, (0.004, 0.022, 0.016)), (1.0, (0.0008, 0.003, 0.0025))],
              luz=(0.004, 0.02, 0.014), forca_luz=1.0, radial=True,
              hdri="studio_small_09_2k.hdr", hdri_forca=0.12, hdri_tinta=(0.55, 1.0, 0.75), hdri_giro=40)
compositor(brilho=-0.55, limiar=0.9, tamanho=8, dispersao=0.006, vinheta=0.35)

VERDE = (0.10, 1.0, 0.42)

m_neon = luz_pura("neon", VERDE, 9.0)
m_neon_fraco = luz_pura("neon_fraco", VERDE, 1.6)
m_vidro_moeda = mat("vidro_moeda", cor=(0.55, 1.0, 0.75), rug=0.03, transm=1.0, ior=1.52, espec=0.8, coat=1.0, coat_rug=0.02)
m_icone = mat("icone", cor=VERDE, rug=0.2, emis=VERDE, forca=4.0, coat=1.0)
m_pilula = mat("pilula", cor=(0.02, 0.75, 0.22), rug=0.22, coat=1.0, coat_rug=0.03, emis=(0.05, 1.0, 0.35), forca=0.12, sss=0.1)
m_tela = mat("tela", cor=(0.004, 0.012, 0.01), rug=0.08, coat=1.0, coat_rug=0.02)
m_moldura = mat("moldura", cor=(0.02, 0.05, 0.04), rug=0.25, metal=0.6)

# ---------------- luzes
luz_area("chave", 900, 4.0, (-4, -5, 5), (0, 0, 0.3), cor=(0.85, 1.0, 0.92))
luz_area("recorte_esq", 700, 0.6, (-5, 3, 1), (0, 0, 0), cor=VERDE, tam_y=6)
luz_area("recorte_dir", 700, 0.6, (5, 3, 1), (0, 0, 0), cor=VERDE, tam_y=6)
luz_area("baixo", 300, 6, (0, -2, -4), (0, 0, 0), cor=(0.2, 1.0, 0.5))
softbox("janela_cima", 6, 0.5, 6.0, (0, -3, 4.5), (0, 0, 0))
softbox("janela_lado", 0.5, 4, 4.0, (-5.5, -3, 0.5), (0, 0, 0))
softbox("janela_frente", 5.0, 1.2, 3.5, (-1.5, -6.5, 3.2), (0, 0, 0.1))
softbox("janela_frente2", 0.6, 3.0, 3.0, (3.2, -6.0, 0.2), (0, 0, 0.1))

# =====================================================================
# ATO 1 — moedas de vidro (x=0)
# =====================================================================
def icone_play(pai):
    return prisma("play", [(-0.16, -0.2), (0.22, 0.0), (-0.16, 0.2)], 0.08, m_icone, loc=(0.02, 0, 0), pai=pai, chanfro=0.025)

def icone_x(pai):
    caixa("x1", 0.48, 0.08, 0.11, raio=0.04, mat=m_icone, rot=(0, math.radians(45), 0), pai=pai)
    caixa("x2", 0.48, 0.08, 0.11, raio=0.04, mat=m_icone, rot=(0, math.radians(-45), 0), pai=pai)

def icone_nuvem(pai):
    esfera("n1", 0.14, m_icone, loc=(-0.12, 0, -0.03), pai=pai)
    esfera("n2", 0.19, m_icone, loc=(0.05, 0, 0.05), pai=pai)
    esfera("n3", 0.12, m_icone, loc=(0.2, 0, -0.05), pai=pai)
    caixa("n4", 0.52, 0.2, 0.14, raio=0.07, mat=m_icone, loc=(0.03, 0, -0.1), pai=pai)

for i, (x, fn) in enumerate(zip((-1.45, 0.0, 1.45), (icone_play, icone_x, icone_nuvem))):
    flut = vazio("flut%d" % i, (x, 0, 0.0))
    deriva(flut, "location", 2, 0.05, 90, fase=i * 1.7, q0=1, q1=FIM)
    deriva(flut, "rotation_euler", 2, math.radians(6), 120, fase=i * 2.1, q0=1, q1=FIM)
    piv = vazio("moeda%d" % i, (0, 0, 0), pai=flut)
    disco("vidro%d" % i, 0.5, 0.16, m_vidro_moeda, pai=piv, chanfro=0.07)
    toro("aro%d" % i, 0.5, 0.022, m_neon, rot=(math.radians(90), 0, 0), pai=piv)
    toro("aro_int%d" % i, 0.40, 0.008, m_neon_fraco, rot=(math.radians(90), 0, 0), loc=(0, -0.085, 0), pai=piv)
    fn(vazio("ic%d" % i, (0, 0, 0), pai=piv))
    q0 = 14 + i * 6
    anim(piv, "location", [(q0, (0, 7.0, -0.6), "EXPO", "EASE_OUT"), (q0 + 30, (0, 0, 0))])
    anim(piv, "rotation_euler", [(q0, (0, 0, math.radians(-200)), "EXPO", "EASE_OUT"), (q0 + 36, (0, 0, 0))])
    anim(piv, "scale", [(q0, (0.4, 0.4, 0.4), "EXPO", "EASE_OUT"), (q0 + 30, (1, 1, 1))])

# =====================================================================
# ATO 2 — monitor, celular e pilula (x=14)
# =====================================================================
X2 = 14.0
grupo = vazio("ato2", (X2, 0.6, 0.0))
monitor = vazio("monitor", (-0.55, 0.6, 0.15), pai=grupo)
monitor.rotation_euler = (math.radians(6), 0, math.radians(-16))
placa("moldura", 4.3, 2.55, 0.1, 0.12, m_moldura, pai=monitor)
placa("tela_fundo", 4.16, 2.41, 0.02, 0.09, m_tela, loc=(0, -0.052, 0), pai=monitor)
MW, MH = 4.04, 2.339
textura_plano("tela_ui", MW, MH, os.path.join(TX, "monitor.png"), modo="emis", forca=1.15, loc=(0, -0.064, 0), pai=monitor)
for (dx, dz, lx, lz) in ((4.18, 0.012, 0, 1.215), (4.18, 0.012, 0, -1.215), (0.012, 2.43, 2.09, 0), (0.012, 2.43, -2.09, 0)):
    caixa("borda", dx, 0.01, dz, raio=0.004, mat=m_neon_fraco, loc=(lx, -0.07, lz), pai=monitor)

# linha neon seguindo as velas da textura (mesmo gerador do monitor.html)
def lehmer(seed):
    s_ = seed
    while True:
        s_ = (s_ * 16807) % 2147483647
        yield s_ / 2147483647
r = lehmer(7)
GW, GH, GX, GY = 1488, 834, 408, 347
v = 0.55
pts = []
for i in range(46):
    x = 16 + i * (GW - 80) / 46
    o = v
    v = min(0.9, max(0.15, v + (next(r) - 0.47) * 0.12))
    next(r); next(r)  # hi, lo usam 2 sorteios
    u = (GX + x + 9) / 2400.0
    vv = (GY + v * GH) / 1390.0
    pts.append(((u - 0.5) * MW, -0.085, (0.5 - vv) * MH))
graf = linha("grafico", pts, 0.011, m_neon, pai=monitor)
graf.data.bevel_factor_mapping_end = "SPLINE"
anim(graf.data, "bevel_factor_end", [(112, 0.0, "QUART", "EASE_IN_OUT"), (200, 1.0)])

# celular
cel = vazio("celular", (2.35, -0.15, -0.05), pai=grupo)
placa("cel_corpo", 0.95, 1.95, 0.09, 0.16, m_moldura, pai=cel)
placa("cel_tela_fundo", 0.87, 1.87, 0.02, 0.12, m_tela, loc=(0, -0.047, 0), pai=cel)
CW, CH = 0.84, 1.806
textura_plano("cel_ui", CW, CH, os.path.join(TX, "celular.png"), modo="emis", forca=1.15, loc=(0, -0.059, 0), pai=cel)
random.seed(4)
pts2 = []
v = 0.62
for k in range(32):
    v = min(0.92, max(0.12, v + random.uniform(-0.11, 0.09)))
    u = (40 + 820 * k / 31) / 900.0
    vv = (600 + v * 560) / 1935.0
    pts2.append(((u - 0.5) * CW, -0.068, (0.5 - vv) * CH))
g2 = linha("grafico_cel", pts2, 0.007, m_neon, pai=cel)
g2.data.bevel_factor_mapping_end = "SPLINE"
anim(g2.data, "bevel_factor_end", [(124, 0.0, "QUART", "EASE_IN_OUT"), (196, 1.0)])
anim(cel, "location", [(104, (3.2, -0.15, -2.6), "EXPO", "EASE_OUT"), (140, (2.35, -0.15, -0.05))])
anim(cel, "rotation_euler", [(104, (math.radians(-40), 0, math.radians(30)), "EXPO", "EASE_OUT"), (142, (math.radians(4), 0, math.radians(14)))])

# pilula 3D com rotulo 2D
pil = vazio("pilula3d", (0.15, -1.25, -0.55), pai=grupo)
caixa("pil_corpo", 2.3, 0.34, 0.62, raio=0.3, mat=m_pilula, pai=pil, seg=12)
textura_plano("pil_rotulo", 1.9, 0.507, os.path.join(TX, "pilula.png"), modo="cor", forca=0.0, rug=0.35, loc=(0, -0.176, 0), pai=pil)
anim(pil, "rotation_euler", [(150, (math.radians(-85), 0, math.radians(-8)), "BACK", "EASE_OUT", 1.4), (178, (math.radians(-4), 0, math.radians(-3)))])
anim(pil, "scale", [(150, (0.5, 0.5, 0.5), "EXPO", "EASE_OUT"), (172, (1, 1, 1))])
anim(pil, "location", [(150, (0.15, -1.25, -1.1), "EXPO", "EASE_OUT"), (176, (0.15, -1.25, -0.55))])

varre = softbox("varredura", 0.35, 6.0, 14.0, (X2 - 7, -4.5, 0.5), (X2, 0.6, 0.0))
anim(varre, "location", [(1, (X2 - 7, -4.5, 0.5), "CONSTANT"), (176, (X2 - 7, -4.5, 0.5), "SINE", "EASE_IN_OUT"), (226, (X2 + 7, -4.5, 0.5))])
luz_area("chave2", 800, 4.0, (X2 - 3, -5, 4), (X2, 0.5, 0), cor=(0.85, 1.0, 0.92))
luz_area("fundo2", 900, 1.0, (X2, 4, 3), (X2, 0.5, 0), cor=VERDE, tam_y=8)

# =====================================================================
# CAMERA
# =====================================================================
foco = vazio("foco", (0, 0, 0.0))
cam = camera(loc=(0, -8.4, 0.5), lente=50, foco=foco, f=2.2)
anim(cam, "location", [
    (1, (0, -8.4, 0.5), "SINE", "EASE_IN_OUT"),
    (96, (0.15, -7.6, 0.45), "EXPO", "EASE_IN_OUT"),
    (116, (X2 - 0.4, -8.6, 0.55), "SINE", "EASE_OUT"),
    (FIM, (X2 + 0.35, -7.3, 0.35)),
])
anim(cam, "rotation_euler", [
    (1, (math.radians(90), 0, 0), "SINE", "EASE_IN_OUT"),
    (96, (math.radians(90), 0, math.radians(-1.5)), "EXPO", "EASE_IN_OUT"),
    (116, (math.radians(88), 0, math.radians(0.5)), "SINE", "EASE_OUT"),
    (FIM, (math.radians(88.5), 0, math.radians(-1.5))),
])
anim(foco, "location", [(1, (0, 0, 0.0), "CONSTANT"), (104, (X2 - 0.2, 0.6, 0.2), "EXPO", "EASE_OUT"), (160, (X2 + 0.15, -1.25, -0.5))])
tremor(cam, 0.0025, 45)

renderizar()
