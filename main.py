import os
import queue
import re
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pymupdf

from answer import generate_answer
from chunk import create_chunk
from searchengine import build_tfidf, search_documents


def clean_pdf_text(text):
    """Normalize common line-break artifacts from PDF text extraction."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def read_pdf(file_path):
    with pymupdf.open(file_path) as pdf:
        text = "\n".join(page.get_text() for page in pdf)
    return clean_pdf_text(text)


def build_index(folder):
    chunks = []
    pdf_files = [
        os.path.join(folder, name)
        for name in sorted(os.listdir(folder))
        if name.lower().endswith(".pdf")
    ]

    for file_path in pdf_files:
        content = read_pdf(file_path)
        chunks.extend(create_chunk(content, 100))

    if not chunks:
        raise ValueError("No readable PDF files were found in that folder.")

    vectorizer, tfidf_matrix = build_tfidf(chunks)
    return vectorizer, tfidf_matrix, chunks, len(pdf_files)


class DocumentQAApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Question and Answer")
        self.root.geometry("760x560")
        self.root.minsize(560, 420)

        self.events = queue.Queue()
        self.vectorizer = None
        self.tfidf_matrix = None
        self.chunks = []

        self.folder_var = tk.StringVar(value="No document folder selected")
        self.status_var = tk.StringVar(value="Choose a folder containing PDF files to begin.")

        self._build_layout()
        self.root.after(100, self._process_events)

        default_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "documents")
        if os.path.isdir(default_folder):
            self._load_folder(default_folder)

    def _build_layout(self):
        container = ttk.Frame(self.root, padding=20)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(4, weight=1)

        ttk.Label(
            container,
            text="Ask questions about your PDFs",
            font=("Segoe UI", 18, "bold"),
        ).grid(row=0, column=0, sticky="w")

        folder_row = ttk.Frame(container)
        folder_row.grid(row=1, column=0, sticky="ew", pady=(16, 4))
        folder_row.columnconfigure(0, weight=1)
        ttk.Label(folder_row, textvariable=self.folder_var).grid(row=0, column=0, sticky="w")
        self.folder_button = ttk.Button(
            folder_row, text="Choose PDF folder", command=self._choose_folder
        )
        self.folder_button.grid(row=0, column=1, padx=(12, 0))

        ttk.Label(container, text="Your question").grid(row=2, column=0, sticky="w", pady=(16, 5))
        question_row = ttk.Frame(container)
        question_row.grid(row=3, column=0, sticky="ew")
        question_row.columnconfigure(0, weight=1)
        self.question_entry = ttk.Entry(question_row, font=("Segoe UI", 11))
        self.question_entry.grid(row=0, column=0, sticky="ew", ipady=7)
        self.question_entry.bind("<Return>", lambda _event: self._ask_question())
        self.ask_button = ttk.Button(question_row, text="Ask", command=self._ask_question)
        self.ask_button.grid(row=0, column=1, padx=(10, 0), ipadx=14, ipady=4)

        answer_frame = ttk.LabelFrame(container, text="Answer", padding=10)
        answer_frame.grid(row=4, column=0, sticky="nsew", pady=(18, 10))
        answer_frame.rowconfigure(0, weight=1)
        answer_frame.columnconfigure(0, weight=1)
        self.answer_text = tk.Text(
            answer_frame,
            wrap="word",
            font=("Segoe UI", 11),
            padx=8,
            pady=8,
            relief="flat",
            height=10,
        )
        self.answer_text.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(answer_frame, orient="vertical", command=self.answer_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.answer_text.configure(yscrollcommand=scrollbar.set)
        self.answer_text.insert("1.0", "Your answer will appear here.")
        self.answer_text.configure(state="disabled")

        ttk.Label(container, textvariable=self.status_var).grid(row=5, column=0, sticky="w")

    def _choose_folder(self):
        folder = filedialog.askdirectory(title="Choose the folder containing your PDFs")
        if folder:
            self._load_folder(folder)

    def _load_folder(self, folder):
        self.folder_var.set(folder)
        self.status_var.set("Reading PDFs and building the search index…")
        self._set_busy(True)

        def worker():
            try:
                result = build_index(folder)
                self.events.put(("loaded", folder, result))
            except Exception as error:
                self.events.put(("error", str(error)))

        threading.Thread(target=worker, daemon=True).start()

    def _ask_question(self):
        question = self.question_entry.get().strip()
        if not question:
            self.status_var.set("Enter a question first.")
            return
        if self.vectorizer is None:
            self.status_var.set("Choose a folder containing PDF files first.")
            return

        self.status_var.set("Searching your documents…")
        self._set_busy(True)

        def worker():
            try:
                passages = search_documents(
                    question, self.vectorizer, self.tfidf_matrix, self.chunks
                )
                answer = generate_answer(passages, question)
                self.events.put(("answer", answer))
            except Exception as error:
                self.events.put(("error", str(error)))

        threading.Thread(target=worker, daemon=True).start()

    def _set_answer(self, answer):
        self.answer_text.configure(state="normal")
        self.answer_text.delete("1.0", "end")
        self.answer_text.insert("1.0", answer)
        self.answer_text.configure(state="disabled")

    def _set_busy(self, busy):
        state = "disabled" if busy else "normal"
        self.folder_button.configure(state=state)
        self.ask_button.configure(state=state)

    def _process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "loaded":
                    _, folder, result = event
                    self.vectorizer, self.tfidf_matrix, self.chunks, pdf_count = result
                    self.folder_var.set(folder)
                    self.status_var.set(
                        f"Ready: {pdf_count} PDF file(s), {len(self.chunks)} text chunks."
                    )
                    self._set_answer("Ask a question about the information in these PDFs.")
                    self._set_busy(False)
                elif event[0] == "answer":
                    self._set_answer(event[1])
                    self.status_var.set("Answer ready. Ask another question whenever you like.")
                    self._set_busy(False)
                elif event[0] == "error":
                    self.status_var.set("Could not complete that action.")
                    self._set_busy(False)
                    messagebox.showerror("PDF Question and Answer", event[1])
        except queue.Empty:
            pass

        self.root.after(100, self._process_events)


if __name__ == "__main__":
    window = tk.Tk()
    app = DocumentQAApp(window)
    window.mainloop()
