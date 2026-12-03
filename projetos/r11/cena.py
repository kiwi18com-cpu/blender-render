# r11 (voo rasante sobre um site), 8 s. A pagina e uma textura 2D nitida (6 fatias) deitada no chao;
# em 3D so o bloco do hero, as pilulas de categoria, os icones de ferramentas e os envelopes.
# A pagina e montada "de pe" (plano XZ) e depois deitada: topo -> +Y, "pra fora" -> +Z.
import sys, os, math, random
AQUI_P = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI_P, "..", "..", "cenas")))
from comum import *

TX = os.path.join(AQUI_P, "texturas", "out")
FIM = 240
s = preparar(FIM, olhar="None", desfoque_mov=0.6, exposicao=-1.3)
s.view_settings.view_transform = "Standard"
mundo_degrade([(0.0, (0.80, 0.82, 0.86)), (1.0, (0.74, 0.77, 0.82))], luz=(0.9, 0.93, 1.0), forca_luz=0.75, angulo=90,
              hdri="brown_photostudio_02_2k.hdr", hdri_forca=0.9, hdri_tinta=(0.95, 0.97, 1.0), hdri_giro=0)
compositor(brilho=-0.9, limiar=1.5, tamanho=6, dispersao=0.005, vinheta=0.12)
random.seed(11)

m_mesa = mat("mesa", cor=(0.905, 0.92, 0.955), rug=0.6)
m_hero = mat_degrade("hero", (0.06, 0.30, 0.95), (0.30, 0.62, 1.0), eixo="X", rug=0.3, coat=0.7)
m_preto = mat("preto", cor=(0.02, 0.02, 0.03), rug=0.25, coat=1.0, coat_rug=0.04)
m_env = mat("envelope", cor=(0.96, 0.965, 0.98), rug=0.28, coat=0.8, coat_rug=0.06, sss=0.1)
m_env_dobra = mat("envelope_dobra", cor=(0.86, 0.88, 0.92), rug=0.35, coat=0.6)
CORES_PIL = [(0.25, 0.85, 0.15), (1.0, 0.72, 0.05), (1.0, 0.40, 0.08), (0.10, 0.42, 1.0)]

# ---------------- luzes
sol_d = D.lights.new("sol", "SUN")
sol_d.energy = 3.2
sol_d.angle = math.radians(9)
sol = D.objects.new("sol", sol_d)
ligar(sol)
sol.rotation_euler = (math.radians(25), math.radians(-18), math.radians(30))
luz_area("chave", 2500, 10, (-6, -4, 9), (0, -6, 0), cor=(1.0, 0.98, 0.95))
softbox("janela", 8, 3, 3.0, (0, 6, 7), (0, -2, 0))

# ---------------- pagina
pag = vazio("pagina", (0, 0, 0))
placa("mesa", 60, 60, 0.02, 0.0001, m_mesa, loc=(0, 0.03, -9.6), pai=pag)
FT = 28.0 / 6
for i in range(6):
    zc = 4.4 - FT * (i + 0.5)
    textura_plano("pag%d" % i, 6.6, FT, os.path.join(TX, "pagina_%d.png" % i), modo="cor", forca=0.0, rug=0.55, loc=(0, 0.0, zc), pai=pag)
F = -0.002

# hero 3D
HZ = 1.0
placa("hero", 4.9, 2.9, 0.12, 0.28, m_hero, loc=(0, F - 0.06, HZ), pai=pag)
textura_plano("hero_ui", 4.8, 2.84, os.path.join(TX, "hero.png"), modo="cor", forca=0.12, rug=0.4, loc=(0, F - 0.123, HZ), pai=pag)

# pilulas 3D de categoria
for k, cor in enumerate(CORES_PIL):
    x = (-2.1, 1.9, -1.6, 2.2)[k]
    z = (-3.35, -3.4, -5.0, -5.05)[k]
    mp = mat("pil%d" % k, cor=cor, rug=0.22, coat=1.0, coat_rug=0.03, sss=0.25)
    pv = vazio("pilv%d" % k, (x, F - 0.14, z), pai=pag)
    pv.rotation_euler = (0, math.radians((-6, 5, 4, -5)[k]), 0)
    caixa("pil", 1.05, 0.22, 0.34, raio=0.17, mat=mp, pai=pv, seg=12)
    textura_plano("pil_rot%d" % k, 0.9, 0.27, os.path.join(TX, "rot%d.png" % k), modo="cor", forca=0.3, loc=(0, -0.112, 0), pai=pv)

# icones de ferramentas 3D (pretos brilhantes)
for k in range(7):
    x = -2.4 + k * 0.8
    z = -12.35 + (0.18 if k % 2 else -0.05)
    if k % 3 == 0:
        esfera("ferr", 0.17, m_preto, loc=(x, F - 0.18, z), pai=pag)
    elif k % 3 == 1:
        caixa("ferr", 0.3, 0.2, 0.3, raio=0.08, mat=m_preto, loc=(x, F - 0.12, z), pai=pag)
    else:
        toro("ferr", 0.13, 0.05, m_preto, loc=(x, F - 0.06, z), pai=pag)

# envelopes em volta do hero
def envelope(nome, pai):
    e = vazio(nome, (0, 0, 0), pai=pai)
    caixa(nome + "_c", 0.9, 0.07, 0.62, raio=0.035, mat=m_env, pai=e)
    prisma(nome + "_aba", [(-0.43, 0.29), (0.43, 0.29), (0.0, -0.06)], 0.02, m_env_dobra, loc=(0, -0.045, 0), pai=e, chanfro=0.006)
    prisma(nome + "_base", [(-0.43, -0.29), (0.43, -0.29), (0.0, 0.03)], 0.012, m_env, loc=(0, -0.042, 0), pai=e, chanfro=0.004)
    return e

envs = [((-2.65, -0.9, 2.15), (20, -30, 25), 0.85), ((2.7, -1.2, 2.05), (-15, 25, -30), 0.95), ((-2.75, -1.4, 0.05), (30, 20, -15), 1.0),
        ((2.65, -0.8, -0.1), (-25, -20, 35), 0.9), ((1.7, -1.6, 1.4), (10, 40, 10), 0.45), ((-1.55, -1.3, -0.5), (-10, -35, 20), 0.5)]
for i, (pos, rot, esc) in enumerate(envs):
    f = vazio("envf%d" % i, pos, pai=pag)
    deriva(f, "location", 1, 0.06, 80 + i * 9, fase=i, q0=1, q1=FIM)
    deriva(f, "location", 2, 0.05, 95 + i * 7, fase=i * 2, q0=1, q1=FIM)
    e = envelope("env%d" % i, f)
    e.scale = (esc, esc, esc)
    r = tuple(math.radians(v) for v in rot)
    anim(e, "rotation_euler", [(1, r, "LINEAR"), (FIM, (r[0] + 0.35, r[1] - 0.3, r[2] + 0.4))])

pag.rotation_euler = (math.radians(-90), 0, 0)

# ---------------- camera (voo)
cam = camera(loc=(0.3, -24, 1.5), lente=30)
foco = vazio("foco", (0, 0, -2.2), pai=cam)
cam.data.dof.use_dof = True
cam.data.dof.focus_object = foco
cam.data.dof.aperture_fstop = 1.8
anim(cam, "location", [
    (1, (0.5, -25.5, 1.4), "QUART", "EASE_OUT"),
    (42, (-0.4, -15.5, 1.15), "EXPO", "EASE_IN_OUT"),
    (92, (0.5, -7.0, 1.55), "EXPO", "EASE_IN_OUT"),
    (138, (0.0, -2.8, 2.6), "QUART", "EASE_IN_OUT"),
    (196, (0.0, 2.0, 7.8), "SINE", "EASE_OUT"),
    (FIM, (0.0, 2.0, 7.5)),
])
anim(cam, "rotation_euler", [
    (1, (math.radians(50), 0, math.radians(10)), "QUART", "EASE_OUT"),
    (42, (math.radians(56), 0, math.radians(-6)), "EXPO", "EASE_IN_OUT"),
    (92, (math.radians(50), 0, math.radians(7)), "EXPO", "EASE_IN_OUT"),
    (138, (math.radians(38), 0, math.radians(0)), "QUART", "EASE_IN_OUT"),
    (196, (0, 0, 0), "SINE", "EASE_OUT"),
    (FIM, (0, 0, 0)),
])
anim(foco, "location", [(1, (0, 0, -2.0), "SINE", "EASE_IN_OUT"), (92, (0, 0, -2.2), "SINE", "EASE_IN_OUT"), (138, (0, 0, -4.0), "SINE", "EASE_IN_OUT"), (196, (0, 0, -7.2)), (FIM, (0, 0, -6.9))])
anim(cam.data.dof, "aperture_fstop", [(1, 1.8, "SINE", "EASE_IN_OUT"), (150, 1.8, "SINE", "EASE_IN_OUT"), (200, 5.6)])
tremor(cam, 0.002, 40)

renderizar()
