import argparse
import logging
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext

from src.controller import process_folder, export_to_excel


def setup_logging(log_file: str = "resume_parser.log", level=logging.INFO):
    logger = logging.getLogger()
    logger.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setLevel(level)
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(level)
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    return logger


def run_cli(input_folder: str, output_path: str):
    """CLI mode: process folder and export to Excel."""
    logger = setup_logging()
    logger.info(f"Starting resume parsing: input={input_folder}, output={output_path}")

    if not os.path.isdir(input_folder):
        logger.error(f"Input folder not found: {input_folder}")
        sys.exit(1)

    total_pdf = 0
    lock = threading.Lock()

    def progress(current, total, filename, status):
        nonlocal total_pdf
        with lock:
            total_pdf = total
            status_text = {"parsing": "解析PDF", "extracting": "AI提取", "done": "完成", "failed": "失败"}
            print(f"\r[{current}/{total}] {filename} - {status_text.get(status, status)}", end="", flush=True)

    resumes = process_folder(input_folder, progress_callback=progress)
    print()  # newline after progress

    if not resumes:
        logger.warning("No resumes extracted")
        return

    success_count = sum(1 for r in resumes if r.parse_status == "success")
    failed_count = sum(1 for r in resumes if r.parse_status == "failed")
    logger.info(f"Extraction complete: {success_count} success, {failed_count} failed")

    export_to_excel(resumes, output_path)
    logger.info(f"Results saved to {output_path}")


def run_gui():
    """GUI mode: tkinter window for folder selection and progress display."""

    def select_input_folder():
        folder = filedialog.askdirectory(title="选择包含PDF简历的文件夹")
        if folder:
            input_var.set(folder)

    def select_output_file():
        filepath = filedialog.asksaveasfilename(
            title="保存Excel文件",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
        )
        if filepath:
            output_var.set(filepath)

    def log_message(msg: str):
        log_text.insert(tk.END, msg + "\n")
        log_text.see(tk.END)
        root.update_idletasks()

    def update_progress(current, total, filename, status):
        status_text = {"parsing": "解析PDF", "extracting": "AI提取", "done": "完成", "failed": "失败"}
        msg = f"[{current}/{total}] {filename} - {status_text.get(status, status)}"
        progress_var.set(current / total * 100 if total > 0 else 0)
        progress_label_var.set(msg)
        log_message(msg)

    def start_processing():
        input_folder = input_var.get().strip()
        output_path = output_var.get().strip()

        if not input_folder:
            log_message("错误：请选择输入文件夹")
            return
        if not os.path.isdir(input_folder):
            log_message(f"错误：文件夹不存在 - {input_folder}")
            return
        if not output_path:
            log_message("错误：请选择输出文件路径")
            return

        start_btn.config(state="disabled")
        log_message(f"开始解析: {input_folder}")
        log_message(f"输出文件: {output_path}")

        def worker():
            resumes = process_folder(input_folder, progress_callback=update_progress)
            if resumes:
                success = sum(1 for r in resumes if r.parse_status == "success")
                failed = sum(1 for r in resumes if r.parse_status == "failed")
                log_message(f"解析完成: {success} 成功, {failed} 失败")
                export_to_excel(resumes, output_path)
                log_message(f"结果已保存到: {output_path}")
            else:
                log_message("未提取到任何简历")
            root.after(0, lambda: start_btn.config(state="normal"))
            root.after(0, lambda: progress_var.set(100))

        threading.Thread(target=worker, daemon=True).start()

    logger = setup_logging()

    root = tk.Tk()
    root.title("简历解析工具")
    root.geometry("700x500")
    root.resizable(True, True)

    # Input folder row
    input_frame = ttk.Frame(root, padding="10")
    input_frame.pack(fill=tk.X)
    ttk.Label(input_frame, text="输入文件夹:").pack(side=tk.LEFT)
    input_var = tk.StringVar()
    ttk.Entry(input_frame, textvariable=input_var, width=40).pack(side=tk.LEFT, padx=5)
    ttk.Button(input_frame, text="浏览...", command=select_input_folder).pack(side=tk.LEFT)

    # Output file row
    output_frame = ttk.Frame(root, padding="10")
    output_frame.pack(fill=tk.X)
    ttk.Label(output_frame, text="输出文件:").pack(side=tk.LEFT)
    output_var = tk.StringVar(value="resume_output.xlsx")
    ttk.Entry(output_frame, textvariable=output_var, width=40).pack(side=tk.LEFT, padx=5)
    ttk.Button(output_frame, text="浏览...", command=select_output_file).pack(side=tk.LEFT)

    # Start button
    btn_frame = ttk.Frame(root, padding="10")
    btn_frame.pack(fill=tk.X)
    start_btn = ttk.Button(btn_frame, text="开始解析", command=start_processing)
    start_btn.pack()

    # Progress bar
    progress_frame = ttk.Frame(root, padding="10")
    progress_frame.pack(fill=tk.X)
    progress_var = tk.DoubleVar(value=0)
    progress_bar = ttk.Progressbar(progress_frame, variable=progress_var, maximum=100)
    progress_bar.pack(fill=tk.X)
    progress_label_var = tk.StringVar(value="就绪")
    ttk.Label(progress_frame, textvariable=progress_label_var).pack()

    # Log text area
    log_frame = ttk.Frame(root, padding="10")
    log_frame.pack(fill=tk.BOTH, expand=True)
    ttk.Label(log_frame, text="日志:").pack(anchor=tk.W)
    log_text = scrolledtext.ScrolledText(log_frame, height=12, wrap=tk.WORD)
    log_text.pack(fill=tk.BOTH, expand=True)

    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="简历解析工具 - 从PDF提取简历信息汇总到Excel")
    parser.add_argument("--input", "-i", help="输入文件夹路径（包含PDF文件）")
    parser.add_argument("--output", "-o", help="输出Excel文件路径", default="resume_output.xlsx")
    args = parser.parse_args()

    if args.input:
        run_cli(args.input, args.output)
    else:
        run_gui()


if __name__ == "__main__":
    main()
