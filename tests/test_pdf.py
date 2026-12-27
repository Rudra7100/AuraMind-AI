from core.pdf_export import to_pdf


def test_pdf_handles_unicode():
    assert to_pdf("Title’s → done 😀\n\n" + "x" * 300).startswith(b"%PDF")
