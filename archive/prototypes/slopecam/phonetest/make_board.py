"""Draws board.pdf: four A4 pages, two STILL boards and one MOVING board, plus a ruler strip page. Vector drawing, no pictures."""
import cv2
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

SIDE = 160                                                  # black square, mm
NAMES = {0: "STILL, left", 1: "MOVING, middle", 2: "STILL, right"}


def marker(i):
    return cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), i, 6)


if __name__ == "__main__":
    c = canvas.Canvas("board.pdf", pagesize=A4, invariant=1)
    c.setTitle("slopecam test boards")
    W, H = A4
    for i, name in NAMES.items():
        x0, y0, q = (W - SIDE * mm) / 2, 95 * mm, SIDE * mm / 6
        m = marker(i)
        for r in range(6):
            for k in range(6):
                if m[r, k] == 0:
                    c.rect(x0 + k * q - .05, y0 + (5 - r) * q - .05, q + .1, q + .1, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 20)
        c.drawCentredString(W / 2, 72 * mm, name)
        c.setFont("Helvetica", 11)
        c.drawCentredString(W / 2, 63 * mm, "This way up. Print at 100 % (no 'fit to page'). The black square must be 160 mm wide.")
        c.drawCentredString(W / 2, 56 * mm, "Do not cut off the white edge.")
        x = (W - 100 * mm) / 2
        for k in range(101):
            c.setLineWidth(.4)
            c.line(x + k * mm, 35 * mm, x + k * mm, (35 + (8 if k % 10 == 0 else 5 if k % 5 == 0 else 3)) * mm)
            if k % 10 == 0:
                c.drawCentredString(x + k * mm, 29 * mm, str(k))
        c.drawCentredString(W / 2, 21 * mm, "check with a real ruler: 100 mm")
        c.showPage()
    c.save()
