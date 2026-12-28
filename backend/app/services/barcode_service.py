"""QR code and Code128 barcode SVG label generator built on ReportLab."""

from reportlab.graphics import renderSVG
from reportlab.graphics.barcode import createBarcodeDrawing, qr
from reportlab.graphics.shapes import Drawing, Group, String
from reportlab.lib import colors


def generate_qr_svg(payload: str, *, size: int = 180) -> str:
    """Render a crisp SVG QR code for the provided asset payload."""
    widget = qr.QrCodeWidget(payload)
    bounds = widget.getBounds()
    width = max(bounds[2] - bounds[0], 1.0)
    height = max(bounds[3] - bounds[1], 1.0)
    drawing = Drawing(
        size,
        size,
        transform=[size / width, 0, 0, size / height, 0, 0],
    )
    drawing.add(widget)
    svg_output = renderSVG.drawToString(drawing)
    return str(svg_output)


def generate_barcode_svg(
    code: str,
    *,
    label: str | None = None,
    bar_width: float = 1.25,
    bar_height: float = 44.0,
) -> str:
    """Render a Code128 SVG barcode with human-readable code caption."""
    barcode_drawing = createBarcodeDrawing(
        "Code128",
        value=code,
        barWidth=bar_width,
        barHeight=bar_height,
        humanReadable=False,
    )
    bc_width = float(barcode_drawing.width)
    padding_x = 12.0
    total_width = max(bc_width + padding_x * 2, 180.0)
    total_height = bar_height + 28.0

    drawing = Drawing(total_width, total_height)
    barcode_group = Group(*barcode_drawing.contents)
    barcode_group.translate((total_width - bc_width) / 2.0, 16.0)
    drawing.add(barcode_group)

    caption = code if not label else f"{code} | {label[:36]}"
    drawing.add(
        String(
            total_width / 2.0,
            4.0,
            caption,
            textAnchor="middle",
            fontName="Helvetica",
            fontSize=8.5,
            fillColor=colors.HexColor("#111827"),
        )
    )
    svg_output = renderSVG.drawToString(drawing)
    return str(svg_output)
