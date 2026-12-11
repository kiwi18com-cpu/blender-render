# Texto -> imagem (FLUX) -> modelo 3D (Hunyuan3D) pelos Spaces do Hugging Face.
# Uso: python modelo3d.py api            (mostra as APIs dos Spaces)
#      python modelo3d.py gerar NOME "descrição" [url_da_imagem]
import os, sys, shutil, json
from gradio_client import Client, handle_file

TOKEN = os.environ.get("HF_TOKEN") or None
ESPACOS_3D = ["tencent/Hunyuan3D-2.1", "tencent/Hunyuan3D-2"]
ESPACO_IMG = "black-forest-labs/FLUX.1-schnell"

def api():
    print("token presente:", bool(TOKEN))
    for e in [ESPACO_IMG] + ESPACOS_3D:
        print("\n==================", e)
        try:
            c = Client(e, hf_token=TOKEN)
            c.view_api(print_info=True)
        except Exception as ex:
            print("ERRO:", ex)

if __name__ == "__main__":
    if sys.argv[1] == "api":
        api()
