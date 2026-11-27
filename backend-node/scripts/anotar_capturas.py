#!/usr/bin/env python3
"""Dibuja círculos numerados sobre las capturas del manual de usuario.

Lee evidencias/manual_usuario/<n>.png y escribe evidencias/manual_usuario_anotadas/<n>.png.
Las coordenadas están en píxeles de la captura original (1440 px de ancho).
Cada número se explica en la leyenda que acompaña a la figura en el manual.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
ORIGEN = RAIZ / "evidencias" / "manual_usuario"
DESTINO = RAIZ / "evidencias" / "manual_usuario_anotadas"
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
RADIO = 24
COLOR = (220, 38, 38)

MARCAS = {
    "01_login": [(493, 229), (493, 315), (493, 369)],
    "33_residente_inicio": [(1348, 24), (335, 70), (690, 60), (40, 160), (1296, 68)],
    "04_residente_mis_cuentas": [(40, 420), (525, 404), (585, 436), (245, 471), (40, 785), (290, 824)],
    "05_residente_reportar_pago": [(245, 471), (360, 512), (680, 512), (990, 512), (1310, 512), (975, 641), (335, 687)],
    "11_residente_reserva_con_comprobante": [(1405, 362), (1405, 447), (1405, 534), (1405, 620), (1405, 706), (1405, 792), (1405, 879), (1405, 958), (300, 1037)],
    "17_residente_generar_qr": [(1392, 481), (1392, 567), (1392, 653), (1392, 739), (1392, 824), (1392, 910), (305, 964), (250, 1210), (170, 1675), (259, 1675), (361, 1675)],
    "07_admin_pagos_por_verificar": [(615, 430), (700, 493), (300, 612), (205, 653), (1392, 740), (215, 795)],
    "14_admin_comunicado_nuevo": [(1392, 435), (1392, 562), (1392, 688), (1392, 764), (1392, 843), (1392, 921), (1392, 1000), (209, 1054)],
    "19_vigilante_validar_qr": [(885, 529), (1388, 703), (1388, 790), (352, 869)],
}


def anotar(nombre, puntos):
    imagen = Image.open(ORIGEN / f"{nombre}.png").convert("RGB")
    dibujo = ImageDraw.Draw(imagen)
    fuente = ImageFont.truetype(FUENTE, 28)
    for numero, (x, y) in enumerate(puntos, start=1):
        dibujo.ellipse([x - RADIO - 3, y - RADIO - 3, x + RADIO + 3, y + RADIO + 3], fill=(255, 255, 255))
        dibujo.ellipse([x - RADIO, y - RADIO, x + RADIO, y + RADIO], fill=COLOR)
        dibujo.text((x, y), str(numero), font=fuente, fill=(255, 255, 255), anchor="mm")
    imagen.save(DESTINO / f"{nombre}.png", optimize=True)


if __name__ == "__main__":
    DESTINO.mkdir(parents=True, exist_ok=True)
    for nombre, puntos in MARCAS.items():
        anotar(nombre, puntos)
        print("anotada", nombre, len(puntos), "marcas")
