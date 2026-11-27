#!/usr/bin/env python3
"""Calcula en qué página cae cada título del Manual de usuario y lo guarda en
docs/paginas_manual_usuario.json para que el generador complete el contenido.
Uso: python calcular_paginas_manual.py <Manual_Usuario.pdf> <titulos.json>"""
import json, subprocess, sys, re
from pathlib import Path

pdf, salida = Path(sys.argv[1]), Path(sys.argv[2])
n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout).group(1))
paginas = [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", str(pdf), "-"], capture_output=True, text=True).stdout for i in range(1, n + 1)]
lineas = [[l.strip() for l in p.splitlines()] for p in paginas]
titulos = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
inicio = next(i for i, ls in enumerate(lineas) if "1. Introducción" in ls)
res = {}
for t in titulos:
    for i in range(inicio, n):
        if t in lineas[i]:
            res[t] = i + 1
            break
    else:
        raise SystemExit(f"No se encontró el título: {t}")
salida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(n, "páginas;", len(res), "títulos ubicados")
