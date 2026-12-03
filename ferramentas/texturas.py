"""Gera as texturas 2D (HTML -> PNG nitido, fundo transparente) de um projeto.
Uso: python3 ferramentas/texturas.py projetos/r15
Le projetos/<p>/texturas/lista.txt, uma por linha:
    nome  LARGURAxALTURA  arquivo.html[?consulta]  [fatias=N]
Saida: projetos/<p>/texturas/out/nome.png (ou nome_0.png..nome_N-1.png quando fatiado na vertical)."""
import os, subprocess, sys, shutil, pathlib
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
proj = sys.argv[1]
base = os.path.abspath(os.path.join(proj, "texturas"))
out = os.path.join(base, "out")
os.makedirs(out, exist_ok=True)
chrome = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
print("chrome:", chrome)

for linha in open(os.path.join(base, "lista.txt"), encoding="utf8"):
    linha = linha.split("#")[0].strip()
    if not linha:
        continue
    partes = linha.split()
    nome, tam, arq = partes[0], partes[1], partes[2]
    opc = dict(p.split("=", 1) for p in partes[3:])
    w, h = [int(x) for x in tam.lower().split("x")]
    arq_, _, consulta = arq.partition("?")
    url = pathlib.Path(os.path.join(base, arq_)).as_uri() + ("?" + consulta if consulta else "")
    destino = os.path.join(out, nome + ".png")
    cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
           "--force-device-scale-factor=1", "--default-background-color=00000000", "--virtual-time-budget=6000",
           "--window-size=%d,%d" % (w, h), "--screenshot=" + destino, url]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if not os.path.exists(destino):
        print(r.stdout, r.stderr)
        raise SystemExit("falhou: " + nome)
    im = Image.open(destino)
    if im.size != (w, h):
        im = im.crop((0, 0, w, h))
        im.save(destino)
    n = int(opc.get("fatias", "1"))
    if n > 1:
        im = Image.open(destino)
        for i in range(n):
            im.crop((0, h * i // n, w, h * (i + 1) // n)).save(os.path.join(out, "%s_%d.png" % (nome, i)))
    print("ok", nome, im.size, "fatias=%d" % n, flush=True)
