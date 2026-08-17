import sys
sys.path.insert(0, "/Users/kovganovaekaterirna/2D_flat_DeCo/.venv/lib/python3.13/site-packages")
from gguf.constants import GGMLQuantizationType
for q in GGMLQuantizationType:
    print(q.value, q.name)