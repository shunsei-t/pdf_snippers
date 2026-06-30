"""PDF操作のコアロジック"""

from pathlib import Path

import fitz
from pypdf import PdfReader, PdfWriter


def _validate_input(path: str) -> Path:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"ファイルが見つかりません: {path}")
    if p.suffix.lower() != ".pdf":
        raise ValueError(f"PDFファイルではありません: {path}")
    return p


def _validate_output(path: str) -> Path:
    p = Path(path)
    if p.suffix.lower() != ".pdf":
        raise ValueError("出力ファイルは .pdf 拡張子である必要があります")
    if p.exists() and p.is_dir():
        raise ValueError(f"出力先がディレクトリです: {path}")
    return p


def parse_page_numbers(text: str, total_pages: int) -> list[int]:
    """「1,3,5-7」形式のページ指定を1始まりのページ番号リストに変換する。"""
    text = text.strip()
    if not text:
        raise ValueError("ページ番号を入力してください")

    pages: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            if len(bounds) != 2 or not bounds[0].strip() or not bounds[1].strip():
                raise ValueError(f"無効な範囲指定です: {part}")
            start = int(bounds[0].strip())
            end = int(bounds[1].strip())
            if start > end:
                raise ValueError(f"範囲の開始が終了より大きいです: {part}")
            for page in range(start, end + 1):
                pages.add(page)
        else:
            pages.add(int(part))

    if not pages:
        raise ValueError("有効なページ番号がありません")

    invalid = sorted(p for p in pages if p < 1 or p > total_pages)
    if invalid:
        raise ValueError(
            f"範囲外のページ番号です (1〜{total_pages}): {', '.join(map(str, invalid))}"
        )
    return sorted(pages)


def delete_pages(input_path: str, output_path: str, pages_to_delete: list[int]) -> int:
    """指定ページを削除して新しいPDFを保存する。残ったページ数を返す。"""
    src = _validate_input(input_path)
    dst = _validate_output(output_path)

    reader = PdfReader(str(src))
    total = len(reader.pages)
    delete_set = set(pages_to_delete)

    if delete_set == set(range(1, total + 1)):
        raise ValueError("すべてのページを削除することはできません")

    writer = PdfWriter()
    for i, page in enumerate(reader.pages, start=1):
        if i not in delete_set:
            writer.add_page(page)

    with open(dst, "wb") as f:
        writer.write(f)

    return len(writer.pages)


def extract_pages(
    input_path: str, output_path: str, pages_to_extract: list[int]
) -> int:
    """指定ページのみを抽出して新しいPDFを保存する。出力ページ数を返す。"""
    src = _validate_input(input_path)
    dst = _validate_output(output_path)

    reader = PdfReader(str(src))
    extract_set = set(pages_to_extract)

    writer = PdfWriter()
    for i, page in enumerate(reader.pages, start=1):
        if i in extract_set:
            writer.add_page(page)

    with open(dst, "wb") as f:
        writer.write(f)

    return len(writer.pages)


def merge_pdfs(input_paths: list[str], output_path: str) -> int:
    """複数のPDFを順に結合する（最大4つ）。出力ページ数を返す。"""
    if len(input_paths) < 2:
        raise ValueError("結合するPDFは2つ以上指定してください")
    if len(input_paths) > 4:
        raise ValueError("結合できるPDFは最大4つまでです")

    paths = [_validate_input(p) for p in input_paths]
    dst = _validate_output(output_path)

    writer = PdfWriter()
    for path in paths:
        reader = PdfReader(str(path))
        for page in reader.pages:
            writer.add_page(page)

    with open(dst, "wb") as f:
        writer.write(f)

    return len(writer.pages)


def insert_pdf(
    base_path: str, insert_path: str, output_path: str, insert_at: int
) -> int:
    """
    base_path の insert_at ページの直前に insert_path を挿入する。
    insert_at=1 なら先頭、insert_at=total+1 なら末尾に相当。
    出力ページ数を返す。
    """
    base = _validate_input(base_path)
    insert = _validate_input(insert_path)
    dst = _validate_output(output_path)

    base_reader = PdfReader(str(base))
    insert_reader = PdfReader(str(insert))
    base_total = len(base_reader.pages)

    if insert_at < 1 or insert_at > base_total + 1:
        raise ValueError(
            f"挿入位置は 1 〜 {base_total + 1} の範囲で指定してください"
        )

    writer = PdfWriter()
    for i, page in enumerate(base_reader.pages, start=1):
        if i == insert_at:
            for insert_page in insert_reader.pages:
                writer.add_page(insert_page)
        writer.add_page(page)

    if insert_at == base_total + 1:
        for insert_page in insert_reader.pages:
            writer.add_page(insert_page)

    with open(dst, "wb") as f:
        writer.write(f)

    return len(writer.pages)


def _validate_image_format(image_format: str) -> str:
    fmt = image_format.lower().strip()
    if fmt in ("jpg", "jpeg"):
        return "jpg"
    if fmt == "png":
        return "png"
    raise ValueError("画像形式は jpg または png を指定してください")


def _validate_output_dir(path: str) -> Path:
    p = Path(path)
    if p.exists() and not p.is_dir():
        raise ValueError(f"出力先はフォルダを指定してください: {path}")
    p.mkdir(parents=True, exist_ok=True)
    return p


def pdf_to_images(
    input_path: str,
    output_dir: str,
    image_format: str,
    pages: list[int] | None = None,
    dpi: int = 150,
) -> list[str]:
    """PDFの各ページを画像ファイルに変換する。保存したファイルパスのリストを返す。"""
    src = _validate_input(input_path)
    dst_dir = _validate_output_dir(output_dir)
    ext = _validate_image_format(image_format)

    if dpi < 72 or dpi > 600:
        raise ValueError("解像度は 72 〜 600 DPI の範囲で指定してください")

    doc = fitz.open(str(src))
    try:
        total = len(doc)
        if pages is None:
            page_nums = list(range(1, total + 1))
        else:
            page_nums = pages

        zoom = dpi / 72
        matrix = fitz.Matrix(zoom, zoom)
        output_files: list[str] = []

        for page_num in page_nums:
            page = doc[page_num - 1]
            pixmap = page.get_pixmap(matrix=matrix)
            out_path = dst_dir / f"{src.stem}_{page_num:03d}.{ext}"
            if ext == "jpg":
                pixmap.save(str(out_path), output="jpeg", jpg_quality=90)
            else:
                pixmap.save(str(out_path))
            output_files.append(str(out_path))

        return output_files
    finally:
        doc.close()
