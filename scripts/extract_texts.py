# Bu dosya data/raw klasöründeki PDF, Word (docx) ve web sayfalarından kaydedilen txt belgelerini düz metne çevirir.
# Metinler temizlendikten sonra data/processed klasörüne, her belge için ayrı bir .txt olarak kaydedilir.
# Kullanmak için: python scripts/extract_texts.py

import sys
from pathlib import Path

import docx
import pymupdf
from docx.table import Table

from trchunk.data.clean import clean_pages, clean_text


def pdf_to_pages(path):
    pages = []
    with pymupdf.open(path) as pdf:
        for page in pdf:
            blocks = page.get_text("blocks", sort=True)
            paragraphs = []
            for block in blocks:
                text = block[4].strip()
                # block[6] yazı için 0, resim için 1. Resimleri atlıyoruz.
                if block[6] == 0 and text:
                    paragraphs.append(text)
            pages.append("\n\n".join(paragraphs))
    # Üst/alt bilgileri sayfa sayfa sileceğimiz için sayfaları ayrı döndürüyoruz.
    return pages


def table_to_text(table):
    rows = []
    for row in table.rows:
        cells = []
        for cell in row.cells:
            text = cell.text.strip().replace("\n", " ")
            # Aynı metni tekrar eklemiyoruz (hücreler için ortak başlık alanları).
            if not cells or cells[-1] != text:
                cells.append(text)
        rows.append(" | ".join(cells))
    return "\n".join(rows)


def docx_to_text(path):
    document = docx.Document(path)
    parts = []
    # Tabloysa table_to_text ile yazıya çeviriyoruz, paragrafsa yazısını doğrudan alıyoruz.
    for item in document.iter_inner_content():
        if isinstance(item, Table):
            text = table_to_text(item)
        else:
            text = item.text.strip()
        if text:
            parts.append(text)
    return "\n\n".join(parts)


def main():
    input_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/raw")
    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/processed")
    output_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in input_dir.iterdir() if p.suffix.lower() in (".pdf", ".docx", ".txt"))
    if not files:
        print(f"{input_dir} klasöründe PDF, DOCX veya TXT dosyası bulunamadı.")
        return

    done = set()
    for file in files:
        # Aynı isimdeki belgeler birbiri üzerine yazılmasın
        if file.stem in done:
            print(f"UYARI  {file.name}: aynı isimde başka bir belge zaten çevrildi, atlandı.")
            continue

        try:
            if file.suffix.lower() == ".pdf":
                text = clean_pages(pdf_to_pages(file))
            elif file.suffix.lower() == ".txt":
                # Web sayfalarından kaydedilen metinlerde her satır zaten bir paragraf
                text = clean_text(file.read_text(encoding="utf-8").replace("\n", "\n\n"))
            else:
                text = clean_text(docx_to_text(file))
        except Exception as e:
            print(f"HATA   {file.name}: {e}")
            continue

        if not text.strip():
            print(f"UYARI  {file.name}: yazı okunamadı.")
            continue

        out_path = output_dir / f"{file.stem}.txt"
        out_path.write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"dosya okundu:  {file.name} -> {out_path.name} ({len(text)} karakter)")
        done.add(file.stem)

    old_files = [p.name for p in input_dir.iterdir() if p.suffix.lower() == ".doc"]
    if old_files:
        print("eski .doc dosyaları okunamıyor, Word'de .docx olarak kaydedin:", ", ".join(old_files))


if __name__ == "__main__":
    main()
