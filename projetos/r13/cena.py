# r13 (mundo 3D pastel com vidro), 8 s. Objetos em 3D; tela do monitor e conteudo dos cards sao texturas 2D.
# Monitor em pedestal de vidro, barras 3D saltando do grafico, cards de vidro fosco saindo da tela,
# esferas de vidro, toros, cursor 3D que clica no botao do card (onda de luz). Camera orbita com profundidade de campo.
import sys, os, math, random
AQUI_P = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI_P, "..", "..", "cenas")))
from comum import *

TX = os.path.join(AQUI_P, "texturas", "out")
FIM = 240
s = preparar(FIM, olhar="AgX - Medium High Contrast", desfoque_mov=0.5, exposicao=0.1)
mundo_degrade([(0.0, (0.30, 0.10, 0.85)), (0.5, (0.22, 0.30, 0.95)), (1.0, (0.35, 0.80, 1.0))],
              luz=(0.42, 0.40, 0.85), forca_luz=0.9, angulo=35,
              hdri="photo_studio_loft_hall_2k.hdr", hdri_forca=0.8, hdri_tinta=(0.8, 0.78, 1.0), hdri_giro=120)
compositor(brilho=-0.85, limiar=1.2, tamanho=7, dispersao=0.004, vinheta=0.18)
random.seed(3)

ROXO = (0.38, 0.22, 0.95)
AZUL = (0.15, 0.45, 1.0)
LARANJA = (1.0, 0.42, 0.12)
ROSA = (1.0, 0.35, 0.55)

m_corpo = mat("corpo", cor=(0.86, 0.87, 0.94), rug=0.32, coat=0.6, coat_rug=0.1, sss=0.05)
m_vidro = vidro("vidro", cor=(0.95, 0.97, 1.0), rug=0.02, ior=1.5)
m_fosco = mat("fosco", cor=(0.96, 0.97, 1.0), rug=0.22, transm=1.0, ior=1.45)
m_laranja = mat("laranja", cor=LARANJA, rug=0.25, coat=1.0, coat_rug=0.05, sss=0.2)
m_roxo = mat("roxo", cor=ROXO, rug=0.3, coat=0.8, coat_rug=0.08)
m_azul = mat("azul", cor=AZUL, rug=0.3, coat=0.8, coat_rug=0.08)
m_rosa = mat("rosa", cor=ROSA, rug=0.3, coat=0.8)
m_amarelo = mat("amarelo", cor=(1.0, 0.75, 0.2), rug=0.3, coat=0.8)
m_branco = mat("branco", cor=(0.97, 0.97, 1.0), rug=0.25, coat=1.0, coat_rug=0.03)

m_onda = luz_pura("onda", (0.7, 0.85, 1.0), 6.0)
_nt = m_onda.node_tree
_tr = _nt.nodes.new("ShaderNodeBsdfTransparent")
_mx = _nt.nodes.new("ShaderNodeMixShader")
_nt.links.new(_tr.outputs[0], _mx.inputs[1])
_nt.links.new(_nt.nodes["Emission"].outputs[0], _mx.inputs[2])
_nt.links.new(_mx.outputs[0], _nt.nodes["Material Output"].inputs["Surface"])
ONDA_FAC = _mx.inputs[0]

# ---------------- luzes
luz_area("chave", 1400, 5, (-5, -5, 6), (0, 0, 0.5), cor=(1.0, 0.95, 0.92))
luz_area("recorte", 900, 3, (5, 4, 3), (0, 0, 0.5), cor=(0.5, 0.85, 1.0))
luz_area("preench", 350, 6, (4, -6, 0), (0, 0, 0.5), cor=(0.85, 0.75, 1.0))
softbox("janela", 3.5, 2.0, 5.0, (-3.5, -4.5, 3.5), (0, 0, 0.6))
softbox("tira", 0.4, 5, 5.0, (4.5, -3, 1.0), (0, 0, 0.6))

# ---------------- monitor
mon = vazio("monitor", (0, 0.4, 0.75))
placa("mon_corpo", 3.4, 2.15, 0.14, 0.16, m_corpo, pai=mon)
TW, TH = 3.1, 1.86
textura_plano("mon_tela", TW, TH, os.path.join(TX, "monitor.png"), modo="emis", forca=1.45, loc=(0, -0.072, 0), pai=mon)
caixa("haste", 0.32, 0.18, 0.9, raio=0.06, mat=m_corpo, loc=(0, 0.12, -1.35), pai=mon)
disco("base", 0.75, 0.08, m_corpo, loc=(0, 0.1, -1.8), rot=(math.radians(-90), 0, 0), pai=mon, chanfro=0.035)
disco("pedestal", 1.25, 0.35, m_vidro, loc=(0, 0.1, -2.03), rot=(math.radians(-90), 0, 0), pai=mon, chanfro=0.06)

# barras 3D saindo do grafico da textura (base no eixo do painel)
def uv_para(u, v):
    return ((u - 0.5) * TW, (0.5 - v) * TH)
alturas = [0.30, 0.42, 0.36, 0.47, 0.40, 0.22, 0.27]
for k, alt in enumerate(alturas):
    xpx = 510 + 940 * (k + 0.5) / 7
    x, zb = uv_para(xpx / 2400, 920 / 1440)
    base = vazio("barra_base%d" % k, (x, -0.12, zb), pai=mon)
    caixa("barra%d" % k, 0.105, 0.09, alt, raio=0.045, mat=(m_laranja if k == 3 else m_azul), loc=(0, 0, alt / 2), pai=base, seg=8)
    anim(base, "scale", [(6 + k * 3, (1, 1, 0.01), "BACK", "EASE_OUT", 1.3), (30 + k * 3, (1, 1, 1))])

# ---------------- cards de vidro fosco
CW, CH = 1.14, 0.741
cards = []
specs = [((-1.75, -1.2, 1.25), (8, 0, 16)), ((1.85, -1.5, 1.05), (4, 0, -18)), ((1.55, -1.0, -0.45), (-6, 0, -12))]
for i, (pos, rot) in enumerate(specs):
    flut = vazio("flutc%d" % i, pos)
    deriva(flut, "location", 2, 0.05, 110, fase=i * 2.0, q0=1, q1=FIM)
    deriva(flut, "rotation_euler", 0, math.radians(3), 140, fase=i, q0=1, q1=FIM)
    c = vazio("card%d" % i, (0, 0, 0), pai=flut)
    placa("card_vidro", 1.2, 0.78, 0.05, 0.1, m_fosco, pai=c)
    textura_plano("card_ui%d" % i, CW, CH, os.path.join(TX, "card%d.png" % i), modo="cor", forca=0.35, rug=0.4, loc=(0, -0.03, 0), pai=c)
    q0 = 26 + i * 10
    ini = (-pos[0] * 0.7, 1.7 - pos[1] * 0.2, -pos[2] * 0.5 + 0.75)
    anim(c, "location", [(q0, ini, "EXPO", "EASE_OUT"), (q0 + 34, (0, 0, 0))])
    anim(c, "rotation_euler", [(q0, (math.radians(rot[0] - 20), 0, math.radians(rot[2] * 2)), "EXPO", "EASE_OUT"), (q0 + 38, tuple(math.radians(r) for r in rot))])
    anim(c, "scale", [(q0, (0.3, 0.3, 0.3), "EXPO", "EASE_OUT"), (q0 + 30, (1, 1, 1))])
    cards.append(c)

# clique: o card "Equipe" afunda um pouco e solta uma onda de luz no botao
BT = (0.0, -0.05, -0.261)
anim(cards[2], "scale", [(150, (1, 1, 1), "SINE", "EASE_OUT"), (155, (0.97, 0.97, 0.97), "BACK", "EASE_OUT", 2.0), (170, (1, 1, 1))])
onda = toro("onda", 0.24, 0.007, m_onda, rot=(math.radians(90), 0, 0), loc=BT, pai=cards[2])
anim(onda, "scale", [(154, (0.25, 0.25, 0.25), "EXPO", "EASE_OUT"), (186, (2.4, 2.4, 2.4))])
anim(ONDA_FAC, "default_value", [(1, 0.0, "CONSTANT"), (154, 1.0, "QUAD", "EASE_OUT"), (186, 0.0)])

# cursor 3D preso ao card (a ponta e a origem da seta)
seta_pts = [(0, 0), (0, -0.42), (0.1, -0.32), (0.17, -0.47), (0.24, -0.44), (0.17, -0.29), (0.31, -0.29)]
cur = vazio("cursor", (0.9, -0.3, -0.9), pai=cards[2])
prisma("seta", seta_pts, 0.06, m_branco, pai=cur, chanfro=0.018)
cur.rotation_euler = (0, 0, math.radians(8))
cur.scale = (0.7, 0.7, 0.7)
alvo = (0.06, -0.14, -0.25)
anim(cur, "location", [(96, (1.3, -0.3, -1.4), "QUART", "EASE_IN_OUT"), (148, alvo, "SINE", "EASE_IN_OUT"), (155, (alvo[0], alvo[1] + 0.06, alvo[2]), "SINE", "EASE_OUT"), (166, alvo, "SINE", "EASE_IN_OUT"), (FIM, (alvo[0] + 0.3, alvo[1], alvo[2] - 0.18))])

# ---------------- decoracao flutuante
dec = [
    ("toro", (-2.7, -0.4, 2.0), 0.32, m_laranja),
    ("toro", (2.9, 1.2, -1.2), 0.26, m_rosa),
    ("esf", (-2.2, -1.9, -1.0), 0.28, m_vidro),
    ("esf", (0.6, -2.4, 1.85), 0.16, m_vidro),
    ("esf", (2.7, 0.8, 1.9), 0.22, m_vidro),
    ("esf", (-3.4, 1.4, 0.2), 0.35, m_roxo),
    ("cubo", (-1.0, -2.2, -1.65), 0.3, m_azul),
    ("cubo", (3.4, 0.5, 0.6), 0.22, m_amarelo),
]
for i, (tipo, pos, tam, m) in enumerate(dec):
    f = vazio("dec%d" % i, pos)
    deriva(f, "location", 2, 0.08 + tam * 0.1, 100 + i * 13, fase=i * 1.3, q0=1, q1=FIM)
    if tipo == "toro":
        o = toro("t%d" % i, tam, tam * 0.38, m, pai=f, rot=(math.radians(60), math.radians(20), 0))
    elif tipo == "esf":
        o = esfera("e%d" % i, tam, m, pai=f)
    else:
        o = caixa("c%d" % i, tam, tam, tam, raio=tam * 0.22, mat=m, pai=f, rot=(0.5, 0.3, 0.7))
    r0 = tuple(o.rotation_euler)
    anim(o, "rotation_euler", [(1, r0, "LINEAR"), (FIM, (r0[0] + 1.2 * (1 if i % 2 else -1), r0[1] + 0.8, r0[2] + 1.5))])
    anim(o, "scale", [(1 + i * 4, (0, 0, 0), "BACK", "EASE_OUT", 1.5), (24 + i * 4, (1, 1, 1))])

# ---------------- camera
foco = vazio("foco", (0.3, -0.6, 0.6))
cam = camera(loc=(4.2, -8.8, 1.6), lente=48, foco=foco, f=2.0)
anim(cam, "location", [(1, (4.6, -8.6, 2.0), "SINE", "EASE_IN_OUT"), (FIM, (-1.6, -8.0, 1.1))])
alvo_cam = vazio("alvo_cam", (0.6, 0, 0.55))
anim(alvo_cam, "location", [(1, (0.8, 0, 0.75), "SINE", "EASE_IN_OUT"), (FIM, (0.3, 0, 0.4))])
tc = cam.constraints.new("TRACK_TO")
tc.target = alvo_cam
tc.track_axis = "TRACK_NEGATIVE_Z"
tc.up_axis = "UP_Y"
anim(foco, "location", [(1, (0.0, 0.3, 0.6), "SINE", "EASE_IN_OUT"), (70, (1.6, -1.3, 0.4), "SINE", "EASE_IN_OUT"), (150, (1.6, -1.3, -0.7), "SINE", "EASE_IN_OUT"), (FIM, (1.6, -1.3, -0.7))])

renderizar()
