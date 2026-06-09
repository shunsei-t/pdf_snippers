"""PDF操作のコアロジック"""

from pathlib import Path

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


def merge_pdfs(first_path: str, second_path: str, output_path: str) -> int:
    """2つのPDFを順に結合する。出力ページ数を返す。"""
    first = _validate_input(first_path)
    second = _validate_input(second_path)
    dst = _validate_output(output_path)

    writer = PdfWriter()
    for path in (first, second):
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
