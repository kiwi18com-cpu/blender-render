# Recriacao r13 (mundo 3D pastel com vidro). 8 s.
# Monitor branco em pedestal de vidro, cards de vidro fosco que saltam da tela,
# esferas de vidro, toros laranja, cone, cursor 3D que clica num botao (onda de luz).
# Camera orbita devagar com profundidade de campo.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *

FIM = 240
s = preparar(FIM, olhar="AgX - Medium High Contrast", desfoque_mov=0.5, exposicao=0.1)
mundo_degrade([(0.0, (0.30, 0.10, 0.85)), (0.5, (0.22, 0.30, 0.95)), (1.0, (0.35, 0.80, 1.0))],
              luz=(0.42, 0.40, 0.85), forca_luz=0.9, angulo=35)
compositor(brilho=-0.85, limiar=1.2, tamanho=7, dispersao=0.004, vinheta=0.18)
random.seed(3)

ROXO = (0.38, 0.22, 0.95)
AZUL = (0.15, 0.45, 1.0)
LARANJA = (1.0, 0.42, 0.12)
ROSA = (1.0, 0.35, 0.55)

m_corpo = mat("corpo", cor=(0.86, 0.87, 0.94), rug=0.32, coat=0.6, coat_rug=0.1, sss=0.05)
m_tela = mat("tela", cor=(0.95, 0.96, 1.0), rug=0.25, emis=(0.95, 0.96, 1.0), forca=0.22)
m_vidro = vidro("vidro", cor=(0.95, 0.97, 1.0), rug=0.02, ior=1.5)
m_fosco = mat("fosco", cor=(0.96, 0.97, 1.0), rug=0.22, transm=1.0, ior=1.45)
m_laranja = mat("laranja", cor=LARANJA, rug=0.25, coat=1.0, coat_rug=0.05, sss=0.2)
m_roxo = mat("roxo", cor=ROXO, rug=0.3, coat=0.8, coat_rug=0.08)
m_azul = mat("azul", cor=AZUL, rug=0.3, coat=0.8, coat_rug=0.08)
m_rosa = mat("rosa", cor=ROSA, rug=0.3, coat=0.8)
m_cinza = mat("cinza", cor=(0.55, 0.58, 0.7), rug=0.45)
m_amarelo = mat("amarelo", cor=(1.0, 0.75, 0.2), rug=0.3, coat=0.8)
m_branco = mat("branco", cor=(0.97, 0.97, 1.0), rug=0.25, coat=1.0, coat_rug=0.03)
m_botao = mat("botao", cor=AZUL, rug=0.2, coat=1.0, emis=AZUL, forca=0.4)
m_onda = luz_pura("onda", (0.7, 0.85, 1.0), 6.0)
_nt = m_onda.node_tree
_tr = _nt.nodes.new("ShaderNodeBsdfTransparent")
_mx = _nt.nodes.new("ShaderNodeMixShader")
_out = _nt.nodes["Material Output"]
_nt.links.new(_tr.outputs[0], _mx.inputs[1])
_nt.links.new(_nt.nodes["Emission"].outputs[0], _mx.inputs[2])
_nt.links.new(_mx.outputs[0], _out.inputs["Surface"])
ONDA_FAC = _mx.inputs[0]
m_txt = mat("txt", cor=(0.18, 0.2, 0.35), rug=0.5)
m_txt_branco = mat("txt_branco", cor=(1, 1, 1), rug=0.4, emis=(1, 1, 1), forca=0.6)

# ---------------- luzes
luz_area("chave", 1400, 5, (-5, -5, 6), (0, 0, 0.5), cor=(1.0, 0.95, 0.92))
luz_area("recorte", 900, 3, (5, 4, 3), (0, 0, 0.5), cor=(0.5, 0.85, 1.0))
luz_area("preench", 350, 6, (4, -6, 0), (0, 0, 0.5), cor=(0.85, 0.75, 1.0))
softbox("janela", 3.5, 2.0, 5.0, (-3.5, -4.5, 3.5), (0, 0, 0.6))
softbox("tira", 0.4, 5, 5.0, (4.5, -3, 1.0), (0, 0, 0.6))

# ---------------- monitor
mon = vazio("monitor", (0, 0.4, 0.75))
placa("mon_corpo", 3.4, 2.15, 0.14, 0.16, m_corpo, pai=mon)
placa("mon_tela", 3.18, 1.93, 0.02, 0.09, m_tela, loc=(0, -0.075, 0), pai=mon)
caixa("haste", 0.32, 0.18, 0.9, raio=0.06, mat=m_corpo, loc=(0, 0.12, -1.35), pai=mon)
disco("base", 0.75, 0.08, m_corpo, loc=(0, 0.1, -1.8), rot=(math.radians(-90), 0, 0), pai=mon, chanfro=0.035)
disco("pedestal", 1.25, 0.35, m_vidro, loc=(0, 0.1, -2.03), rot=(math.radians(-90), 0, 0), pai=mon, chanfro=0.06)
# interface na tela: barra lateral, cabecalho, grafico de barras, avatares, tabela
U = -0.09
caixa("lateral", 0.55, 0.01, 1.7, raio=0.06, mat=m_branco, loc=(-1.22, U, 0), pai=mon)
for k in range(6):
    caixa("item", 0.36, 0.012, 0.06, raio=0.03, mat=m_cinza if k else m_azul, loc=(-1.22, U - 0.008, 0.62 - k * 0.2), pai=mon)
caixa("cabeca", 2.35, 0.01, 0.22, raio=0.06, mat=m_branco, loc=(0.25, U, 0.78), pai=mon)
texto("Visão geral", 0.11, "Montserrat-700.ttf", m_txt, loc=(-0.7, U - 0.01, 0.78), alin="LEFT", pai=mon)
for k, c in enumerate((m_laranja, m_azul, m_roxo)):
    esfera("avatar", 0.075, c, loc=(0.95 + k * 0.17, U - 0.02, 0.78), pai=mon)
painel = caixa("painel_graf", 1.15, 0.01, 0.9, raio=0.07, mat=m_branco, loc=(-0.25, U, 0.08), pai=mon)
for k in range(7):
    alt = random.uniform(0.2, 0.65)
    b = caixa("barra", 0.09, 0.03, alt, raio=0.035, mat=(m_laranja if k == 4 else m_azul), loc=(-0.68 + k * 0.145, U - 0.02, -0.3 + alt / 2), pai=mon)
    anim(b, "scale", [(8 + k * 3, (1, 1, 0.02), "BACK", "EASE_OUT", 1.3), (30 + k * 3, (1, 1, 1))])
caixa("painel_lista", 0.95, 0.01, 0.9, raio=0.07, mat=m_branco, loc=(0.92, U, 0.08), pai=mon)
for k in range(5):
    caixa("linha", 0.7, 0.012, 0.05, raio=0.025, mat=m_cinza, loc=(0.98, U - 0.008, 0.38 - k * 0.15), pai=mon)
    esfera("pt", 0.035, (m_laranja, m_azul, m_roxo, m_rosa, m_amarelo)[k], loc=(0.58, U - 0.02, 0.38 - k * 0.15), pai=mon)
caixa("rodape", 2.35, 0.01, 0.42, raio=0.07, mat=m_branco, loc=(0.25, U, -0.64), pai=mon)
for k in range(4):
    caixa("chip", 0.42, 0.02, 0.12, raio=0.06, mat=(m_azul, m_roxo, m_laranja, m_cinza)[k], loc=(-0.6 + k * 0.55, U - 0.012, -0.64), pai=mon)

# ---------------- cards de vidro fosco que saltam da tela
cards = []
specs = [((-1.75, -1.2, 1.25), (8, 0, 16), "Tarefas"), ((1.85, -1.5, 1.05), (4, 0, -18), "Agenda"), ((1.55, -1.0, -0.45), (-6, 0, -12), "Equipe")]
for i, (pos, rot, nome) in enumerate(specs):
    flut = vazio("flutc%d" % i, pos)
    deriva(flut, "location", 2, 0.05, 110, fase=i * 2.0, q0=1, q1=FIM)
    deriva(flut, "rotation_euler", 0, math.radians(3), 140, fase=i, q0=1, q1=FIM)
    c = vazio("card%d" % i, (0, 0, 0), pai=flut)
    placa("card_vidro", 1.2, 0.78, 0.05, 0.1, m_fosco, pai=c)
    texto(nome, 0.1, "Montserrat-700.ttf", m_txt_branco, loc=(-0.48, -0.04, 0.24), alin="LEFT", pai=c)
    for k in range(3):
        caixa("l", 0.8 - k * 0.15, 0.012, 0.05, raio=0.025, mat=m_branco, loc=(-0.08 - k * 0.07, -0.035, 0.05 - k * 0.12), pai=c)
    esfera("dot", 0.05, (m_laranja, m_azul, m_rosa)[i], loc=(0.45, -0.05, 0.24), pai=c)
    q0 = 26 + i * 10
    # sai da tela (atras, pequeno) e vem pra frente
    ini = (-pos[0] * 0.7 + 0.0, 1.7 - pos[1] * 0.2, -pos[2] * 0.5 + 0.75)
    anim(c, "location", [(q0, ini, "EXPO", "EASE_OUT"), (q0 + 34, (0, 0, 0))])
    anim(c, "rotation_euler", [(q0, (math.radians(rot[0] - 20), 0, math.radians(rot[2] * 2)), "EXPO", "EASE_OUT"), (q0 + 38, tuple(math.radians(r) for r in rot))])
    anim(c, "scale", [(q0, (0.3, 0.3, 0.3), "EXPO", "EASE_OUT"), (q0 + 30, (1, 1, 1))])
    cards.append(c)

# botao + cursor + onda (no card "Equipe")
bt_piv = vazio("botao", (0.0, -0.06, -0.24), pai=cards[2])
caixa("bt", 0.5, 0.06, 0.15, raio=0.075, mat=m_botao, pai=bt_piv, seg=10)
texto("Abrir", 0.07, "Montserrat-700.ttf", m_txt_branco, loc=(0, -0.035, 0), pai=bt_piv)
anim(bt_piv, "scale", [(150, (1, 1, 1), "SINE", "EASE_OUT"), (155, (0.9, 0.9, 0.9), "BACK", "EASE_OUT", 2.0), (168, (1, 1, 1))])
onda = toro("onda", 0.3, 0.008, m_onda, rot=(math.radians(90), 0, 0), loc=(0, -0.08, 0), pai=bt_piv)
anim(onda, "scale", [(154, (0.2, 0.2, 0.2), "EXPO", "EASE_OUT"), (185, (2.2, 2.2, 2.2))])
anim(ONDA_FAC, "default_value", [(1, 0.0, "CONSTANT"), (154, 1.0, "QUAD", "EASE_OUT"), (185, 0.0)])

# cursor 3D (seta branca brilhante)
seta_pts = [(0, 0), (0, -0.42), (0.1, -0.32), (0.17, -0.47), (0.24, -0.44), (0.17, -0.29), (0.31, -0.29)]
cur = vazio("cursor", (0.9, -0.3, -0.9), pai=cards[2])
prisma("seta", seta_pts, 0.06, m_branco, pai=cur, chanfro=0.018)
cur.rotation_euler = (0, 0, math.radians(8))
cur.scale = (0.75, 0.75, 0.75)
# vai ate o botao do card 2 (posicao do mundo aproximada) e clica
alvo = (0.08, -0.16, -0.27)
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
tremor(cam, 0.002, 50)

renderizar()
