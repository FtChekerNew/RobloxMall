"""Check exported geometry and generate Studio's local material palette by mesh name."""
import json
from pathlib import Path
import struct
import sys

source = Path(sys.argv[1])
blob = source.read_bytes()
magic, version, declared_size, json_size, chunk_type = struct.unpack_from("<4sIIII", blob)
assert (magic, version, declared_size, chunk_type) == (b"glTF", 2, len(blob), 0x4E4F534A)
data = json.loads(blob[20:20 + json_size])
meshes = data["meshes"]
assert any(node.get("name") == "OrbiSips_Origin" for node in data["nodes"])
materials = {}
for mesh in meshes:
    primitives = mesh["primitives"]
    assert len(primitives) == 1, mesh["name"]
    primitive = primitives[0]
    assert {"POSITION", "TEXCOORD_0", "NORMAL"} <= primitive["attributes"].keys(), mesh["name"]
    mat = data["materials"][primitive["material"]]
    pbr = mat["pbrMetallicRoughness"]
    r, g, b, alpha = pbr.get("baseColorFactor", [1, 1, 1, 1])
    def srgb(value):
        return value * 12.92 if value <= .0031308 else 1.055 * value ** (1 / 2.4) - .055
    materials[mesh["name"]] = [srgb(r), srgb(g), srgb(b), alpha, mat["name"]]
assert len(materials) == len(meshes)
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps(materials, indent=2) + "\n", encoding="utf-8")
print(f"{len(meshes)} meshes with positions, UVs and normals. Ground pivot node present.")
