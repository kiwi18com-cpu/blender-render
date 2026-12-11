# Imagens por IA nos Spaces do Hugging Face.
# Uso: python imagem_ia.py api ESPACO [ESPACO...]
#      python imagem_ia.py editar NOME "instrução" URL_IMAGEM [espaço]
#      python imagem_ia.py gerar NOME "descrição" [largura] [altura]
import os, sys, shutil, json
from gradio_client import Client, handle_file
TOKEN = os.environ.get("HF_TOKEN") or None

def api(espacos):
    for e in espacos:
        print("\n==================", e)
        try:
            Client(e, token=TOKEN).view_api(print_info=True)
        except Exception as ex:
            print("ERRO:", ex)

if __name__ == "__main__" and sys.argv[1] == "api":
    api(sys.argv[2:])
