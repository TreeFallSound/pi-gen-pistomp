#!/usr/bin/env python3
"""Generate a C font header from a PSF1 or PSF2 console font (.psf[u][.gz]).

usage: gen-font-h.py <font.psf[.gz]> [prefix]

The prefix names the symbols: <PREFIX>_W, <PREFIX>_H, <PREFIX>_BPG, <PREFIX>_N and
<prefix>_data. The default prefix "font" keeps the names short in the C source.
"""

import gzip
import struct
import sys

PSF2_MAGIC = 0x864AB572
PSF1_MAGIC = b"\x36\x04"

path = sys.argv[1]
prefix = sys.argv[2] if len(sys.argv) > 2 else "font"
P = prefix.upper()

opener = gzip.open if path.endswith(".gz") else open
with opener(path, "rb") as f:
    data = f.read()

if data[:2] == PSF1_MAGIC:
    # Terminus sizes 8 px wide (14, 16) ship as PSF1.
    mode, bpg = data[2], data[3]
    hdrsize, width, height = 4, 8, bpg
    numglyph = 512 if mode & 0x01 else 256
else:
    magic, ver, hdrsize, flags, numglyph, bpg, height, width = struct.unpack_from("<8I", data)
    if magic != PSF2_MAGIC:
        print(f"Not a PSF font: {path}", file=sys.stderr)
        sys.exit(1)

glyphs = data[hdrsize : hdrsize + numglyph * bpg]

print(f"#define {P}_W   {width}")
print(f"#define {P}_H   {height}")
print(f"#define {P}_BPG {bpg}")
print(f"#define {P}_N   {numglyph}")
print(f"static const unsigned char {prefix}_data[{numglyph}][{bpg}] = {{")
for i in range(numglyph):
    g = glyphs[i * bpg : (i + 1) * bpg]
    print("  {" + ",".join(f"0x{b:02x}" for b in g) + "},")
print("};")
