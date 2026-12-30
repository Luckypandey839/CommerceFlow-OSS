"""Generate real QR codes as vector SVG, with a four-module quiet zone."""
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderSVG
from reportlab.lib.colors import white

def make_svg(url: str) -> str:
    widget = qr.QrCodeWidget(url, barLevel="M", barBorder=4)
    widget.barWidth = 240
    widget.barHeight = 240
    drawing = Drawing(240, 240)
    from reportlab.graphics.shapes import Rect
    drawing.add(Rect(0, 0, 240, 240, fillColor=white, strokeColor=None))
    drawing.add(widget)
    return renderSVG.drawToString(drawing)
