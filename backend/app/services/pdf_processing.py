from pathlib import Path
import pymupdf as fitz

MAX_PAGES=100

def inspect_pdf(path: Path):
    try:
        # Opening corrupt PDFs by filename can retain a Windows file handle in
        # the native parser's exception. A bounded upload buffer avoids that lock.
        with fitz.open(stream=path.read_bytes(),filetype='pdf') as doc:
            if not doc.is_pdf or doc.is_encrypted or not 1 <= len(doc) <= MAX_PAGES:
                raise ValueError('Use an unencrypted PDF with 1–100 pages.')
            pages=[]
            for index,p in enumerate(doc):
                if p.rect.width <= 0 or p.rect.height <= 0 or p.rect.width > 20000 or p.rect.height > 20000:
                    raise ValueError('PDF page dimensions are unsupported.')
                pages.append({'page_number':index,'width':p.rect.width,'height':p.rect.height,'embedded_text':p.get_text()[:20000]})
            return pages
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('This file is not a readable PDF.') from exc

def preview(sheet, max_edge=1800):
    path=Path(sheet['pdf_path'])
    cache=path.parent / f"{path.stem}-page-{sheet['page_number']}-{max_edge}.png"
    if not cache.exists():
        with fitz.open(path) as doc:
            p=doc[sheet['page_number']]
            scale=max_edge / max(p.rect.width,p.rect.height)
            pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
            pix.save(cache)
    return cache
