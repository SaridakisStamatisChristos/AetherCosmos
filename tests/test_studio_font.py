import os

from PySide6.QtGui import QRawFont
from PySide6.QtWidgets import QApplication

from aethercosmos.studio import Studio,initialize_studio_font


def test_studio_font_glyphs_and_reuse():
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    app=QApplication.instance() or QApplication([])
    first=initialize_studio_font()
    assert initialize_studio_font().family()==first.family()
    window=Studio()
    window.show()
    app.processEvents()
    raw=QRawFont.fromFont(window.run_button.font())
    assert raw.isValid()
    glyphs=raw.glyphIndexesForString("Run 0123 Ω")
    assert all(glyphs) and len(set(glyphs))>=8
    for glyph in (glyphs[0],glyphs[-1]):
        bitmap=raw.alphaMapForGlyph(glyph)
        assert not bitmap.isNull() and bitmap.width()>0
    window.close()
    app.processEvents()
