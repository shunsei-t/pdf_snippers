"""PDF Snippers - 手軽なPDF編集ツール"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from pdf_tools import (
    delete_pages,
    extract_pages,
    insert_pdf,
    merge_pdfs,
    parse_page_numbers,
    pdf_to_images,
)
from pypdf import PdfReader


class PdfSnippersApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("PDF Snippers")
        self.minsize(520, 420)
        self._build_ui()

    def _build_ui(self) -> None:
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.delete_tab = ttk.Frame(notebook, padding=12)
        self.extract_tab = ttk.Frame(notebook, padding=12)
        self.merge_tab = ttk.Frame(notebook, padding=12)
        self.insert_tab = ttk.Frame(notebook, padding=12)
        self.convert_tab = ttk.Frame(notebook, padding=12)

        notebook.add(self.delete_tab, text="ページ削除")
        notebook.add(self.extract_tab, text="ページ抽出")
        notebook.add(self.merge_tab, text="PDF結合")
        notebook.add(self.insert_tab, text="PDF挿入")
        notebook.add(self.convert_tab, text="画像変換")

        self._build_delete_tab()
        self._build_extract_tab()
        self._build_merge_tab()
        self._build_insert_tab()
        self._build_convert_tab()

    def _file_row(
        self,
        parent: ttk.Frame,
        label: str,
        variable: tk.StringVar,
        row: int,
        save: bool = False,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=4)
        entry = ttk.Entry(parent, textvariable=variable, width=48)
        entry.grid(row=row, column=1, sticky=tk.EW, padx=(8, 4), pady=4)

        def browse() -> None:
            if save:
                path = filedialog.asksaveasfilename(
                    title=label,
                    defaultextension=".pdf",
                    filetypes=[("PDFファイル", "*.pdf"), ("すべてのファイル", "*.*")],
                )
            else:
                path = filedialog.askopenfilename(
                    title=label,
                    filetypes=[("PDFファイル", "*.pdf"), ("すべてのファイル", "*.*")],
                )
            if path:
                variable.set(path)

        ttk.Button(parent, text="参照...", command=browse, width=8).grid(
            row=row, column=2, pady=4
        )
        parent.columnconfigure(1, weight=1)

    def _dir_row(
        self, parent: ttk.Frame, label: str, variable: tk.StringVar, row: int
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Entry(parent, textvariable=variable, width=48).grid(
            row=row, column=1, sticky=tk.EW, padx=(8, 4), pady=4
        )

        def browse() -> None:
            path = filedialog.askdirectory(title=label)
            if path:
                variable.set(path)

        ttk.Button(parent, text="参照...", command=browse, width=8).grid(
            row=row, column=2, pady=4
        )
        parent.columnconfigure(1, weight=1)

    def _build_delete_tab(self) -> None:
        self.delete_input = tk.StringVar()
        self.delete_output = tk.StringVar()
        self.delete_pages_text = tk.StringVar()
        self.delete_info = tk.StringVar(value="PDFを選択するとページ数が表示されます")

        self._file_row(self.delete_tab, "入力PDF", self.delete_input, 0)
        self._file_row(self.delete_tab, "出力PDF", self.delete_output, 1, save=True)

        ttk.Label(self.delete_tab, text="削除するページ").grid(
            row=2, column=0, sticky=tk.W, pady=4
        )
        pages_entry = ttk.Entry(
            self.delete_tab, textvariable=self.delete_pages_text, width=48
        )
        pages_entry.grid(row=2, column=1, sticky=tk.EW, padx=(8, 4), pady=4)
        ttk.Label(
            self.delete_tab,
            text="例: 1,3,5-7 （1始まり、カンマ区切り）",
            foreground="gray",
        ).grid(row=3, column=1, sticky=tk.W, padx=(8, 0))

        ttk.Label(self.delete_tab, textvariable=self.delete_info).grid(
            row=4, column=0, columnspan=3, sticky=tk.W, pady=(8, 12)
        )

        ttk.Button(
            self.delete_tab, text="ページを削除して保存", command=self._run_delete
        ).grid(row=5, column=0, columnspan=3, sticky=tk.E)

        self.delete_input.trace_add("write", self._update_delete_info)

    def _build_extract_tab(self) -> None:
        self.extract_input = tk.StringVar()
        self.extract_output = tk.StringVar()
        self.extract_pages_text = tk.StringVar()
        self.extract_info = tk.StringVar(value="PDFを選択するとページ数が表示されます")

        self._file_row(self.extract_tab, "入力PDF", self.extract_input, 0)
        self._file_row(self.extract_tab, "出力PDF", self.extract_output, 1, save=True)

        ttk.Label(self.extract_tab, text="抽出するページ").grid(
            row=2, column=0, sticky=tk.W, pady=4
        )
        pages_entry = ttk.Entry(
            self.extract_tab, textvariable=self.extract_pages_text, width=48
        )
        pages_entry.grid(row=2, column=1, sticky=tk.EW, padx=(8, 4), pady=4)
        ttk.Label(
            self.extract_tab,
            text="例: 1,3,5-7 （1始まり、カンマ区切り）",
            foreground="gray",
        ).grid(row=3, column=1, sticky=tk.W, padx=(8, 0))

        ttk.Label(self.extract_tab, textvariable=self.extract_info).grid(
            row=4, column=0, columnspan=3, sticky=tk.W, pady=(8, 12)
        )

        ttk.Button(
            self.extract_tab, text="ページを抽出して保存", command=self._run_extract
        ).grid(row=5, column=0, columnspan=3, sticky=tk.E)

        self.extract_input.trace_add("write", self._update_extract_info)

    def _build_merge_tab(self) -> None:
        self.merge_inputs = [tk.StringVar() for _ in range(4)]
        self.merge_output = tk.StringVar()

        labels = (
            "1つ目のPDF",
            "2つ目のPDF",
            "3つ目のPDF（任意）",
            "4つ目のPDF（任意）",
        )
        for i, label in enumerate(labels):
            self._file_row(self.merge_tab, label, self.merge_inputs[i], i)
        self._file_row(self.merge_tab, "出力PDF", self.merge_output, 4, save=True)

        ttk.Label(
            self.merge_tab,
            text="上から順にPDFを連結します（3・4つ目は任意）",
            foreground="gray",
        ).grid(row=5, column=0, columnspan=3, sticky=tk.W, pady=(8, 12))

        ttk.Button(
            self.merge_tab, text="PDFを結合して保存", command=self._run_merge
        ).grid(row=6, column=0, columnspan=3, sticky=tk.E)

    def _build_insert_tab(self) -> None:
        self.insert_base = tk.StringVar()
        self.insert_file = tk.StringVar()
        self.insert_output = tk.StringVar()
        self.insert_position = tk.StringVar(value="1")
        self.insert_info = tk.StringVar(value="ベースPDFを選択すると挿入可能位置が表示されます")

        self._file_row(self.insert_tab, "ベースPDF", self.insert_base, 0)
        self._file_row(self.insert_tab, "挿入するPDF", self.insert_file, 1)
        self._file_row(self.insert_tab, "出力PDF", self.insert_output, 2, save=True)

        ttk.Label(self.insert_tab, text="挿入位置").grid(
            row=3, column=0, sticky=tk.W, pady=4
        )
        ttk.Entry(self.insert_tab, textvariable=self.insert_position, width=12).grid(
            row=3, column=1, sticky=tk.W, padx=(8, 4), pady=4
        )
        ttk.Label(
            self.insert_tab,
            text="指定ページの直前に挿入（末尾なら 最終ページ+1）",
            foreground="gray",
        ).grid(row=4, column=1, sticky=tk.W, padx=(8, 0))

        ttk.Label(self.insert_tab, textvariable=self.insert_info).grid(
            row=5, column=0, columnspan=3, sticky=tk.W, pady=(8, 12)
        )

        ttk.Button(
            self.insert_tab, text="PDFを挿入して保存", command=self._run_insert
        ).grid(row=6, column=0, columnspan=3, sticky=tk.E)

        self.insert_base.trace_add("write", self._update_insert_info)

    def _build_convert_tab(self) -> None:
        self.convert_input = tk.StringVar()
        self.convert_output_dir = tk.StringVar()
        self.convert_pages_text = tk.StringVar()
        self.convert_format = tk.StringVar(value="png")
        self.convert_info = tk.StringVar(value="PDFを選択するとページ数が表示されます")

        self._file_row(self.convert_tab, "入力PDF", self.convert_input, 0)
        self._dir_row(self.convert_tab, "出力フォルダ", self.convert_output_dir, 1)

        ttk.Label(self.convert_tab, text="画像形式").grid(
            row=2, column=0, sticky=tk.W, pady=4
        )
        format_frame = ttk.Frame(self.convert_tab)
        format_frame.grid(row=2, column=1, sticky=tk.W, padx=(8, 4), pady=4)
        ttk.Radiobutton(
            format_frame, text="PNG", variable=self.convert_format, value="png"
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Radiobutton(
            format_frame, text="JPEG", variable=self.convert_format, value="jpg"
        ).pack(side=tk.LEFT)

        ttk.Label(self.convert_tab, text="変換するページ").grid(
            row=3, column=0, sticky=tk.W, pady=4
        )
        ttk.Entry(
            self.convert_tab, textvariable=self.convert_pages_text, width=48
        ).grid(row=3, column=1, sticky=tk.EW, padx=(8, 4), pady=4)
        ttk.Label(
            self.convert_tab,
            text="空欄なら全ページ。例: 1,3,5-7",
            foreground="gray",
        ).grid(row=4, column=1, sticky=tk.W, padx=(8, 0))

        ttk.Label(self.convert_tab, textvariable=self.convert_info).grid(
            row=5, column=0, columnspan=3, sticky=tk.W, pady=(8, 12)
        )

        ttk.Button(
            self.convert_tab, text="画像に変換して保存", command=self._run_convert
        ).grid(row=6, column=0, columnspan=3, sticky=tk.E)

        self.convert_input.trace_add("write", self._update_convert_info)

    def _update_delete_info(self, *_args: object) -> None:
        path = self.delete_input.get().strip()
        if not path:
            self.delete_info.set("PDFを選択するとページ数が表示されます")
            return
        try:
            reader = PdfReader(path)
            total = len(reader.pages)
            self.delete_info.set(f"総ページ数: {total}")
        except Exception:
            self.delete_info.set("PDFを読み込めませんでした")

    def _update_extract_info(self, *_args: object) -> None:
        path = self.extract_input.get().strip()
        if not path:
            self.extract_info.set("PDFを選択するとページ数が表示されます")
            return
        try:
            reader = PdfReader(path)
            total = len(reader.pages)
            self.extract_info.set(f"総ページ数: {total}")
        except Exception:
            self.extract_info.set("PDFを読み込めませんでした")

    def _update_insert_info(self, *_args: object) -> None:
        path = self.insert_base.get().strip()
        if not path:
            self.insert_info.set("ベースPDFを選択すると挿入可能位置が表示されます")
            return
        try:
            reader = PdfReader(path)
            total = len(reader.pages)
            self.insert_info.set(
                f"ベースPDF: {total} ページ（挿入位置: 1 〜 {total + 1}）"
            )
        except Exception:
            self.insert_info.set("ベースPDFを読み込めませんでした")

    def _update_convert_info(self, *_args: object) -> None:
        path = self.convert_input.get().strip()
        if not path:
            self.convert_info.set("PDFを選択するとページ数が表示されます")
            return
        try:
            reader = PdfReader(path)
            total = len(reader.pages)
            self.convert_info.set(
                f"総ページ数: {total}（ファイル名は「元の名前_001.拡張子」形式）"
            )
        except Exception:
            self.convert_info.set("PDFを読み込めませんでした")

    def _run_delete(self) -> None:
        try:
            input_path = self.delete_input.get().strip()
            output_path = self.delete_output.get().strip()
            pages_text = self.delete_pages_text.get().strip()

            if not input_path or not output_path:
                raise ValueError("入力PDFと出力PDFを指定してください")

            reader = PdfReader(input_path)
            pages = parse_page_numbers(pages_text, len(reader.pages))
            remaining = delete_pages(input_path, output_path, pages)

            messagebox.showinfo(
                "完了",
                f"{len(pages)} ページを削除しました。\n"
                f"出力: {output_path}\n"
                f"残りページ数: {remaining}",
            )
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))

    def _run_extract(self) -> None:
        try:
            input_path = self.extract_input.get().strip()
            output_path = self.extract_output.get().strip()
            pages_text = self.extract_pages_text.get().strip()

            if not input_path or not output_path:
                raise ValueError("入力PDFと出力PDFを指定してください")

            reader = PdfReader(input_path)
            pages = parse_page_numbers(pages_text, len(reader.pages))
            extracted = extract_pages(input_path, output_path, pages)

            messagebox.showinfo(
                "完了",
                f"{len(pages)} ページを抽出しました。\n"
                f"出力: {output_path}\n"
                f"出力ページ数: {extracted}",
            )
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))

    def _run_merge(self) -> None:
        try:
            paths = [v.get().strip() for v in self.merge_inputs]
            output = self.merge_output.get().strip()

            if not output:
                raise ValueError("出力PDFを指定してください")
            if not paths[0] or not paths[1]:
                raise ValueError("1つ目と2つ目のPDFを指定してください")
            for i, path in enumerate(paths):
                if not path and any(paths[j] for j in range(i + 1, len(paths))):
                    raise ValueError("PDFは上から順に指定してください（空欄を挟めません）")

            active_paths = [p for p in paths if p]
            total = merge_pdfs(active_paths, output)
            messagebox.showinfo(
                "完了",
                f"{len(active_paths)} 個のPDFを結合しました。\n"
                f"出力: {output}\n"
                f"総ページ数: {total}",
            )
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))

    def _run_insert(self) -> None:
        try:
            base = self.insert_base.get().strip()
            insert = self.insert_file.get().strip()
            output = self.insert_output.get().strip()
            position_text = self.insert_position.get().strip()

            if not base or not insert or not output:
                raise ValueError("すべてのファイルを指定してください")
            if not position_text:
                raise ValueError("挿入位置を入力してください")

            position = int(position_text)
            total = insert_pdf(base, insert, output, position)
            messagebox.showinfo(
                "完了",
                f"PDFを挿入しました。\n出力: {output}\n総ページ数: {total}",
            )
        except ValueError as exc:
            messagebox.showerror("エラー", str(exc))
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))

    def _run_convert(self) -> None:
        try:
            input_path = self.convert_input.get().strip()
            output_dir = self.convert_output_dir.get().strip()
            pages_text = self.convert_pages_text.get().strip()
            image_format = self.convert_format.get()

            if not input_path or not output_dir:
                raise ValueError("入力PDFと出力フォルダを指定してください")

            reader = PdfReader(input_path)
            total = len(reader.pages)
            pages = (
                parse_page_numbers(pages_text, total) if pages_text else None
            )
            output_files = pdf_to_images(
                input_path, output_dir, image_format, pages=pages
            )

            preview = "\n".join(output_files[:5])
            if len(output_files) > 5:
                preview += f"\n... 他 {len(output_files) - 5} 件"

            messagebox.showinfo(
                "完了",
                f"{len(output_files)} 件の画像を保存しました。\n"
                f"出力フォルダ: {output_dir}\n\n{preview}",
            )
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))


def main() -> None:
    app = PdfSnippersApp()
    app.mainloop()


if __name__ == "__main__":
    main()
