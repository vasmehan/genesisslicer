"""Rebuild the ready-made meshes in genesis/meshes/ (needs the 'triangle' package).

Run this after changing a test part. The compute pool then uses these files,
so volunteers don't need a mesher and everyone gets the same mesh.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from genesis.parts import all_parts
from genesis.mesh import save_cache

for part in all_parts():
    for area in (0.8, 0.5, 0.3, 0.2, 0.12):
        print(f"{part.key:<11} max area {area}: {save_cache(part.key, part.profile, area)} triangles")
