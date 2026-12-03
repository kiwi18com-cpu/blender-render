# Recriacao r11 (voo rasante sobre um site 3D). 8 s.
# A pagina e montada "de pe" (plano XZ) e depois deitada no chao: topo da pagina aponta pra +Y.
# Camera entra pelo rodape em alta velocidade (desfoque de movimento), passa pelas secoes
# e sobe ate ficar de cima, pousando no hero com envelopes 3D flutuando.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *

FIM = 240
s = preparar(FIM, olhar="None", desfoque_mov=0.6, exposicao=0.3)
s.view_settings.view_transform = "Standard"
mundo_degrade([(0.0, (0.80, 0.82, 0.86)), (1.0, (0.74, 0.77, 0.82))], luz=(0.9, 0.93, 1.0), forca_luz=0.75, angulo=90)
compositor(brilho=-0.9, limiar=1.5, tamanho=6, dispersao=0.005, vinheta=0.12)
random.seed(11)

AZUL = (0.12, 0.45, 1.0)
AZUL_CLARO = (0.55, 0.80, 1.0)
m_pagina = mat("pagina", cor=(0.92, 0.93, 0.95), rug=0.6)
m_hero = mat_degrade("hero", (0.04, 0.30, 1.0), (0.30, 0.66, 1.0), eixo="X", rug=0.3, coat=0.6)
m_hero2 = mat_degrade("hero2", (0.02, 0.22, 0.95), (0.20, 0.55, 1.0), eixo="Z", rug=0.3, coat=0.6)
m_azul = mat("azul", cor=AZUL, rug=0.28, coat=0.8, coat_rug=0.05)
m_azul_claro = mat("azul_claro", cor=AZUL_CLARO, rug=0.3, coat=0.6)
m_branco = mat("branco", cor=(0.98, 0.98, 1.0), rug=0.3, coat=0.8, coat_rug=0.05)
m_preto = mat("preto", cor=(0.02, 0.02, 0.03), rug=0.25, coat=1.0, coat_rug=0.04)
m_txt = mat("txt", cor=(0.06, 0.07, 0.1), rug=0.5)
m_txt_cinza = mat("txt_cinza", cor=(0.45, 0.47, 0.55), rug=0.5)
m_txt_branco = mat("txt_branco", cor=(1, 1, 1), rug=0.4, emis=(1, 1, 1), forca=0.25)
m_linha = mat("linha", cor=(0.62, 0.65, 0.72), rug=0.5)
m_env = mat("envelope", cor=(0.96, 0.965, 0.98), rug=0.28, coat=0.8, coat_rug=0.06, sss=0.1)
m_env_sombra = mat("envelope_dobra", cor=(0.86, 0.88, 0.92), rug=0.35, coat=0.6)
CORES_PIL = [((0.25, 0.95, 0.2), "Jogos"), ((1.0, 0.8, 0.1), "Notícias"), ((1.0, 0.45, 0.1), "Reviews"), ((0.15, 0.5, 1.0), "Ao vivo")]

# ---------------- luzes
sol_d = D.lights.new("sol", "SUN")
sol_d.energy = 3.2
sol_d.angle = math.radians(9)
sol = D.objects.new("sol", sol_d)
ligar(sol)
sol.rotation_euler = (math.radians(25), math.radians(-18), math.radians(30))
luz_area("chave", 2500, 10, (-6, -4, 9), (0, -6, 0), cor=(1.0, 0.98, 0.95))
softbox("janela", 8, 3, 3.0, (0, 6, 7), (0, -2, 0))

# ---------------- pagina (montada de pe; filhos usam y negativo = "pra fora da pagina")
pag = vazio("pagina", (0, 0, 0))
placa("fundo", 6.6, 28, 0.08, 0.3, m_pagina, loc=(0, 0.04, -9.6), pai=pag)
placa("mesa", 60, 60, 0.02, 0.0001, m_pagina, loc=(0, 0.1, -9.6), pai=pag)
F = -0.005   # superficie da pagina

def t(corpo, tam, x, z, m=m_txt, fonte_n="Montserrat-700.ttf", alin="CENTER", italico=False, alt=0.02):
    o = texto(corpo, tam, fonte_n, m, loc=(x, F - alt / 2 - 0.002, z), extr=alt / 2, alin=alin, pai=pag)
    if italico:
        o.data.shear = 0.22
    return o

# --- topo: selo + titulo + hero
selo = caixa("selo", 1.25, 0.04, 0.3, raio=0.15, mat=m_branco, loc=(0, F - 0.03, 4.35), pai=pag)
esfera("selo_ic", 0.09, m_azul, loc=(-0.42, F - 0.08, 4.35), pai=pag)
t("Novidade", 0.13, 0.08, 4.35, m_txt)
t("Seu canal,", 0.46, 0, 3.75)
t("outro nível", 0.46, 0, 3.18)
hero = placa("hero", 4.9, 2.9, 0.12, 0.28, m_hero, loc=(0, F - 0.06, 1.15), pai=pag)
# barra de navegacao
caixa("nav", 4.3, 0.03, 0.22, raio=0.11, mat=m_branco, loc=(0, F - 0.14, 2.25), pai=pag)
esfera("nav_logo", 0.07, m_azul, loc=(-1.95, F - 0.17, 2.25), pai=pag)
for k in range(4):
    caixa("nav_i", 0.32, 0.02, 0.05, raio=0.025, mat=m_linha, loc=(-1.3 + k * 0.5, F - 0.17, 2.25), pai=pag)
caixa("nav_bt", 0.55, 0.03, 0.15, raio=0.075, mat=m_preto, loc=(1.78, F - 0.17, 2.25), pai=pag)
# avatares
for k in range(3):
    esfera("av", 0.08, (m_azul, m_branco, m_preto)[k], loc=(-0.5 + k * 0.12, F - 0.16, 1.72), pai=pag)
caixa("av_txt", 0.75, 0.02, 0.06, raio=0.03, mat=m_branco, loc=(0.35, F - 0.15, 1.72), pai=pag)
o = texto("Edição que prende.", 0.27, "Montserrat-800.ttf", m_txt_branco, loc=(0, F - 0.15, 1.28), extr=0.012, alin="CENTER", pai=pag)
caixa("sub", 2.2, 0.02, 0.05, raio=0.025, mat=m_branco, loc=(0, F - 0.14, 0.92), pai=pag)
bt1 = caixa("bt1", 0.9, 0.06, 0.24, raio=0.12, mat=m_preto, loc=(-0.52, F - 0.16, 0.5), pai=pag)
bt2 = caixa("bt2", 0.9, 0.06, 0.24, raio=0.12, mat=m_branco, loc=(0.52, F - 0.16, 0.5), pai=pag)
texto("Começar", 0.075, "Montserrat-700.ttf", m_txt_branco, loc=(-0.52, F - 0.195, 0.5), pai=pag)
texto("Ver mais", 0.075, "Montserrat-700.ttf", m_txt, loc=(0.52, F - 0.195, 0.5), pai=pag)

# --- secao: planos
t("Planos simples", 0.32, -3.0, -0.95, alin="LEFT", italico=True)
for k in range(3):
    x = -1.95 + k * 1.95
    placa("plano", 1.75, 1.45, 0.08, 0.16, m_hero2, loc=(x, F - 0.04, -2.2), pai=pag)
    caixa("plano_ic", 0.42, 0.18, 0.32, raio=0.06, mat=m_branco, loc=(x, F - 0.17, -2.1), pai=pag)
    caixa("plano_l", 0.9, 0.02, 0.05, raio=0.025, mat=m_branco, loc=(x, F - 0.1, -2.65), pai=pag)

# --- secao: categorias com pilulas 3D
t("Categorias?", 0.36, 0, -3.85, italico=True)
t("Feito pra você!", 0.36, 0, -4.35, italico=True)
for k, (cor, nome) in enumerate(CORES_PIL):
    x = (-2.1, 1.9, -1.6, 2.2)[k]
    z = (-3.35, -3.4, -5.0, -5.05)[k]
    mp = mat("pil%d" % k, cor=cor, rug=0.22, coat=1.0, coat_rug=0.03, sss=0.25)
    caixa("pil", 1.05, 0.22, 0.34, raio=0.17, mat=mp, loc=(x, F - 0.14, z), pai=pag, seg=12)
    texto(nome, 0.1, "Montserrat-700.ttf", m_txt_branco, loc=(x, F - 0.255, z), pai=pag)

# --- secao: recursos (lista em card azul)
t("Recursos que", 0.3, -3.0, -6.25, alin="LEFT", italico=True)
t("você vai amar.", 0.3, -3.0, -6.7, alin="LEFT", italico=True)
for k in range(4):
    caixa("rl", 1.6 - k * 0.2, 0.02, 0.06, raio=0.03, mat=m_linha, loc=(-2.2 + 0.0, F - 0.01, -7.25 - k * 0.22), pai=pag)
placa("rec_card", 2.6, 2.0, 0.08, 0.2, m_hero, loc=(1.6, F - 0.04, -7.0), pai=pag)
for k in range(3):
    caixa("rec_l", 2.2, 0.04, 0.42, raio=0.1, mat=m_branco, loc=(1.6, F - 0.11, -6.4 - k * 0.55), pai=pag)
    esfera("rec_av", 0.12, (m_azul, m_preto, m_azul_claro)[k], loc=(0.8, F - 0.17, -6.4 - k * 0.55), pai=pag)
    caixa("rec_t", 1.1, 0.02, 0.05, raio=0.025, mat=m_linha, loc=(1.55, F - 0.15, -6.4 - k * 0.55), pai=pag)

# --- secao: por que amam (faixa azul)
placa("faixa", 6.2, 2.6, 0.08, 0.25, m_hero2, loc=(0, F - 0.04, -9.7), pai=pag)
texto("Por que todo mundo", 0.33, "Montserrat-800.ttf", m_txt_branco, loc=(0, F - 0.1, -8.85), extr=0.01, pai=pag)
for k in range(3):
    placa("faixa_card", 1.75, 1.2, 0.06, 0.12, m_branco, loc=(-1.95 + k * 1.95, F - 0.11, -10.05), pai=pag)
    esfera("fc_av", 0.12, m_azul, loc=(-2.5 + k * 1.95, F - 0.17, -9.75), pai=pag)
    caixa("fc_l", 1.2, 0.02, 0.05, raio=0.025, mat=m_linha, loc=(-1.9 + k * 1.95, F - 0.15, -10.15), pai=pag)
    caixa("fc_l2", 0.9, 0.02, 0.05, raio=0.025, mat=m_linha, loc=(-2.05 + k * 1.95, F - 0.15, -10.35), pai=pag)

# --- secao: ferramentas (icones pretos brilhantes)
t("Funciona com tudo...", 0.3, 0, -11.75, italico=True)
for k in range(7):
    x = -2.4 + k * 0.8
    z = -12.45 + (0.18 if k % 2 else -0.05)
    if k % 3 == 0:
        esfera("ferr", 0.17, m_preto, loc=(x, F - 0.18, z), pai=pag)
    elif k % 3 == 1:
        caixa("ferr", 0.3, 0.2, 0.3, raio=0.08, mat=m_preto, loc=(x, F - 0.12, z), pai=pag)
    else:
        toro("ferr", 0.13, 0.05, m_preto, loc=(x, F - 0.06, z), pai=pag)

# --- secao: perguntas
t("Perguntas", 0.28, -3.0, -13.6, alin="LEFT", italico=True)
for k in range(4):
    caixa("faq", 3.4, 0.02, 0.06, raio=0.03, mat=m_linha, loc=(1.05, F - 0.01, -13.55 - k * 0.42), pai=pag)
    caixa("faq_t", 1.6, 0.02, 0.06, raio=0.03, mat=m_txt_cinza, loc=(0.2, F - 0.012, -13.4 - k * 0.42), pai=pag)

# --- secao: precos
t("Preços", 0.3, -3.0, -15.6, alin="LEFT", italico=True)
for k, preco in enumerate(("R$ 0", "R$ 30", "R$ 100")):
    x = -1.95 + k * 1.95
    placa("preco_card", 1.75, 2.4, 0.06, 0.16, m_branco, loc=(x, F - 0.03, -17.0), pai=pag)
    texto(preco, 0.26, "Montserrat-800.ttf", m_txt, loc=(x, F - 0.07, -16.25), extr=0.008, pai=pag)
    caixa("preco_bt", 1.2, 0.04, 0.2, raio=0.1, mat=m_preto, loc=(x, F - 0.08, -16.7), pai=pag)
    for j in range(4):
        caixa("preco_l", 1.1, 0.02, 0.045, raio=0.022, mat=m_linha, loc=(x, F - 0.07, -17.15 - j * 0.22), pai=pag)

# --- rodape: palavra gigante
placa("rodape", 6.6, 5.0, 0.06, 0.3, m_hero2, loc=(0, F - 0.03, -21.2), pai=pag)
pal = texto("EDIT", 2.6, "Anton-Regular.ttf", m_branco, loc=(0, F - 0.25, -20.9), extr=0.18, chanfro=0.02, pai=pag, espaco=1.05)
for k in range(3):
    caixa("rod_l", 0.8, 0.02, 0.05, raio=0.025, mat=m_branco, loc=(-1.0 + k * 1.0, F - 0.07, -23.2), pai=pag)

# ---------------- envelopes 3D em volta do hero
def envelope(nome, pai):
    e = vazio(nome, (0, 0, 0), pai=pai)
    caixa(nome + "_c", 0.9, 0.07, 0.62, raio=0.035, mat=m_env, pai=e)
    prisma(nome + "_aba", [(-0.43, 0.29), (0.43, 0.29), (0.0, -0.06)], 0.02, m_env_sombra, loc=(0, -0.045, 0), pai=e, chanfro=0.006)
    prisma(nome + "_base", [(-0.43, -0.29), (0.43, -0.29), (0.0, 0.03)], 0.012, m_env, loc=(0, -0.042, 0), pai=e, chanfro=0.004)
    return e

envs = [((-2.65, -0.9, 2.3), (20, -30, 25), 0.85), ((2.7, -1.2, 2.2), (-15, 25, -30), 0.95), ((-2.75, -1.4, 0.2), (30, 20, -15), 1.0),
        ((2.65, -0.8, 0.05), (-25, -20, 35), 0.9), ((1.7, -1.6, 1.55), (10, 40, 10), 0.45), ((-1.55, -1.3, -0.35), (-10, -35, 20), 0.5)]
for i, (pos, rot, esc) in enumerate(envs):
    f = vazio("envf%d" % i, pos, pai=pag)
    deriva(f, "location", 1, 0.06, 80 + i * 9, fase=i, q0=1, q1=FIM)
    deriva(f, "location", 2, 0.05, 95 + i * 7, fase=i * 2, q0=1, q1=FIM)
    e = envelope("env%d" % i, f)
    e.scale = (esc, esc, esc)
    r = tuple(math.radians(v) for v in rot)
    anim(e, "rotation_euler", [(1, r, "LINEAR"), (FIM, (r[0] + 0.35, r[1] - 0.3, r[2] + 0.4))])

# deita a pagina: topo -> +Y, "pra fora" -> +Z
pag.rotation_euler = (math.radians(-90), 0, 0)

# ---------------- camera (voo)
cam = camera(loc=(0.3, -24, 1.5), lente=30)
cam.rotation_euler = (math.radians(48), 0, math.radians(8))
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
