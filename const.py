import os

TXT = 'raw_nodos.txt'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

NODOS_CLEAN = os.path.join(BASE_DIR, 'intermediate', 'clean_nodos.json')
NODOS_RAW = os.path.join(BASE_DIR, 'intermediate', 'nodos.json')
RAW_TXT = os.path.join(BASE_DIR, 'sources', TXT)
