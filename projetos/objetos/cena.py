# Recortes PNG (fundo transparente) de objetos 3D reais do Poly Haven (CC0), em 3 ângulos.
# Modo "quadros": cada número da lista é o índice do objeto em OBJ. Saída f_<idx*10+angulo>.png
import sys, os, math, json, urllib.request
AQUI_P = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(AQUI_P, "..", "..", "cenas")))
from comum import *
from mathutils import Vector

OBJ = ["gamepad", "gaming_console", "alarm_clock_01", "Camera_01", "Television_01", "television_02", "boombox",
       "cassette_player", "classic_laptop", "Megaphone_01", "digital_wrist_watch", "dartboard", "cardboard_box_01",
       "treasure_chest", "lightbulb_01", "magnifying_glass_01", "pocket_watch", "rubber_duck_toy", "security_camera_01",
       "vintage_video_camera", "korean_public_payphone_01", "round_spectacles", "spray_paint_bottles", "circuit_board",
       "CashRegister_01", "chess_set", "metal_trash_can", "vintage_microscope"]


def baixar(nome, pasta):
    req = urllib.request.Request(f"https://api.polyhaven.com/files/{nome}", headers={"User-Agent": "render-bot"})
    f = json.load(urllib.request.urlopen(req))["gltf"]
    g = f.get("2k", f.get("1k"))["gltf"]
    os.makedirs(pasta, exist_ok=True)
    def pega(url, destino):
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        urllib.request.urlretrieve(url, destino)
    principal = os.path.join(pasta, os.path.basename(g["url"]))
    pega(g["url"], principal)
    for rel, info in g.get("include", {}).items():
        pega(info["url"], os.path.join(pasta, rel))
    return principal


def renderiza(idx):
    nome = OBJ[idx]
    s = preparar(1, olhar="AgX - Base Contrast", desfoque_mov=0)
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 1400
    s.render.image_settings.color_mode = "RGBA"
    mundo_degrade([(0, (0, 0, 0)), (1, (0, 0, 0))], luz=(0.5, 0.5, 0.5), forca_luz=0.5,
                  hdri="studio_small_09_2k.hdr", hdri_forca=1.0, hdri_giro=30)
    luz_area("chave", 600, 4, (-3, -4, 4), (0, 0, 0))
    luz_area("recorte", 400, 3, (3, 3, 3), (0, 0, 0))
    arq = baixar(nome, os.path.join("/tmp", "ph", nome))
    bpy.ops.import_scene.gltf(filepath=arq)
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    # enquadra: centro e tamanho pela caixa de todos os vértices
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centro, tam = (mn + mx) / 2, max(mx - mn)
    alvo = vazio("alvo", tuple(centro))
    for k, (giro, elev) in enumerate(((35, 18), (-30, 10), (10, 42))):
        d = tam * 2.6
        a, e = math.radians(giro - 90), math.radians(elev)
        pos = centro + Vector((d * math.cos(e) * math.cos(a), d * math.cos(e) * math.sin(a), d * math.sin(e)))
        if k == 0:
            cam = camera(loc=tuple(pos), lente=60)
        cam.location = pos
        mirar(cam, tuple(centro))
        s.render.filepath = os.path.join(SAIDA, "f_%04d.png" % (idx * 10 + k))
        bpy.ops.render.render(write_still=True)
        print("OBJETO", nome, "angulo", k, flush=True)


os.makedirs(SAIDA, exist_ok=True)
for i in [int(x) for x in ARG.split(",") if x.strip()]:
    renderiza(i)
