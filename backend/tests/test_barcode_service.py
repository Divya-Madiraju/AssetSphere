"""Unit tests for QR code and Code128 barcode SVG generation."""

from app.services.barcode_service import generate_barcode_svg, generate_qr_svg


def test_generate_qr_svg_returns_valid_svg() -> None:
    """QR generator emits valid SVG markup encoding the asset tag."""
    svg = generate_qr_svg("AST-2026-0001")
    assert "<svg" in svg
    assert "</svg>" in svg
    assert "rect" in svg or "path" in svg


def test_generate_barcode_svg_includes_caption_and_bars() -> None:
    """Code128 barcode generator emits SVG bars and caption text."""
    svg = generate_barcode_svg("AST-2026-0001", label="MacBook Pro 16")
    assert "<svg" in svg
    assert "AST-2026-0001" in svg
    assert "MacBook Pro 16" in svg
