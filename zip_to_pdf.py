import zipfile
import os
import sys
import threading
import queue
from tkinter import *
from tkinter import ttk, filedialog, messagebox
from fpdf import FPDF
from pathlib import Path


def resource_path(relative_path):
    """Получает путь к ресурсу (работает и в .py, и в .exe)"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)


class ModernZipToPDFConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("ZIP to PDF Converter")
        self.root.geometry("700x500")
        self.root.configure(bg='#0f172a')
        self.root.resizable(False, False)

        self.queue = queue.Queue()
        self.zip_path = StringVar()
        self.pdf_path = StringVar()
        self.status_text = StringVar(value="Готов к работе")
        self.progress = DoubleVar(value=0)

        self.setup_ui()
        self.check_queue()

    def setup_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Horizontal.TProgressbar",
                        troughcolor='#1e293b',
                        background='#3b82f6',
                        thickness=20)

        self.canvas = Canvas(self.root, bg='#0f172a', highlightthickness=0)
        self.canvas.pack(fill=BOTH, expand=True)

        self.canvas.create_text(350, 40, text="ZIP → PDF",
                                font=('Arial', 28, 'bold'), fill='#ffffff')
        self.canvas.create_text(350, 70, text="Конвертер архивов в PDF документ",
                                font=('Arial', 12), fill='#94a3b8')

        self.create_card(50, 100, 600, 80, "Выбор архива")

        # Поле пути к ZIP - убран state='readonly', добавлен disabledforeground
        self.zip_entry = Entry(self.root, textvariable=self.zip_path, font=('Arial', 10),
                               bg='#1e293b', fg='#ffffff', insertbackground='#ffffff',
                               relief=FLAT, state='readonly', disabledforeground='#ffffff',
                               readonlybackground='#1e293b')
        self.zip_entry.place(x=70, y=140, width=420, height=30)

        Button(self.root, text="Обзор", command=self.browse_zip,
               bg='#3b82f6', fg='white', font=('Arial', 10, 'bold'),
               relief=FLAT, cursor='hand2', activebackground='#2563eb').place(x=500, y=140, width=120, height=30)

        self.create_card(50, 200, 600, 80, "Сохранение результата")

        # Поле пути для PDF
        self.pdf_entry = Entry(self.root, textvariable=self.pdf_path, font=('Arial', 10),
                               bg='#1e293b', fg='#ffffff', insertbackground='#ffffff',
                               relief=FLAT, state='readonly', disabledforeground='#ffffff',
                               readonlybackground='#1e293b')
        self.pdf_entry.place(x=70, y=240, width=420, height=30)

        Button(self.root, text="Сохранить как", command=self.browse_pdf,
               bg='#3b82f6', fg='white', font=('Arial', 10, 'bold'),
               relief=FLAT, cursor='hand2', activebackground='#2563eb').place(x=500, y=240, width=120, height=30)

        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress,
                                            maximum=100, length=600,
                                            mode='determinate',
                                            style="Horizontal.TProgressbar")
        self.progress_bar.place(x=50, y=310)

        Label(self.root, textvariable=self.status_text, font=('Arial', 11),
              bg='#0f172a', fg='#94a3b8').place(x=50, y=340)

        self.percent_label = Label(self.root, text="0%", font=('Arial', 14, 'bold'),
                                   bg='#0f172a', fg='#3b82f6')
        self.percent_label.place(x=620, y=305)

        self.start_btn = Button(self.root, text="Начать конвертацию", command=self.start_conversion,
                                bg='#10b981', fg='white', font=('Arial', 12, 'bold'),
                                relief=FLAT, cursor='hand2', activebackground='#059669')
        self.start_btn.place(x=250, y=380, width=200, height=45)

        self.log_text = Text(self.root, height=6, width=70, font=('Consolas', 9),
                             bg='#1e293b', fg='#cbd5e1', relief=FLAT,
                             selectbackground='#3b82f6')
        self.log_text.place(x=50, y=440, width=600, height=50)
        self.log("Система готова. Выберите ZIP-архив для конвертации.")

    def create_card(self, x, y, width, height, title):
        self.canvas.create_rectangle(x + 2, y + 2, x + width + 2, y + height + 2,
                                     fill='#020617', outline='', stipple='gray50')
        self.canvas.create_rectangle(x, y, x + width, y + height,
                                     fill='#1e293b', outline='#334155', width=1)
        self.canvas.create_text(x + 15, y + 15, text=title,
                                font=('Arial', 10, 'bold'), fill='#64748b', anchor='w')

    def browse_zip(self):
        filename = filedialog.askopenfilename(
            title="Выберите ZIP-архив",
            filetypes=[("ZIP files", "*.zip"), ("All files", "*.*")]
        )
        if filename:
            # Временно разрешаем редактирование
            self.zip_entry.config(state='normal')
            self.zip_path.set(filename)
            self.zip_entry.config(state='readonly')

            # Автоматически предлагаем имя для PDF
            pdf_default = filename.replace('.zip', '.pdf')
            self.pdf_entry.config(state='normal')
            self.pdf_path.set(pdf_default)
            self.pdf_entry.config(state='readonly')

            self.log(f"Выбран архив: {os.path.basename(filename)}")

    def browse_pdf(self):
        filename = filedialog.asksaveasfilename(
            title="Сохранить PDF как",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        if filename:
            self.pdf_entry.config(state='normal')
            self.pdf_path.set(filename)
            self.pdf_entry.config(state='readonly')
            self.log(f"Файл будет сохранен: {os.path.basename(filename)}")

    def log(self, message):
        self.log_text.insert(END, f"> {message}\n")
        self.log_text.see(END)
        self.status_text.set(message)

    def check_queue(self):
        try:
            while True:
                msg = self.queue.get_nowait()
                if msg['type'] == 'progress':
                    self.progress.set(msg['value'])
                    self.percent_label.config(text=f"{msg['value']:.0f}%")
                    if msg['current_file']:
                        self.status_text.set(f"Обработка: {msg['current_file'][:50]}...")
                elif msg['type'] == 'log':
                    self.log(msg['text'])
                elif msg['type'] == 'done':
                    self.conversion_finished(msg['success'], msg['message'])
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.check_queue)

    def start_conversion(self):
        if not self.zip_path.get():
            messagebox.showerror("Ошибка", "Выберите ZIP-архив!")
            return
        if not self.pdf_path.get():
            messagebox.showerror("Ошибка", "Выберите куда сохранить PDF!")
            return

        self.start_btn.config(state=DISABLED, bg='#64748b')
        self.progress.set(0)

        thread = threading.Thread(target=self.convert_worker, daemon=True)
        thread.start()
        self.log("Начинаю конвертацию...")

    def convert_worker(self):
        try:
            zip_file = self.zip_path.get()
            output_pdf = self.pdf_path.get()

            converter = PDFGenerator(zip_file, output_pdf, self.queue)
            converter.process()

            self.queue.put({
                'type': 'done',
                'success': True,
                'message': f"PDF успешно создан!\nСохранен: {output_pdf}"
            })
        except Exception as e:
            self.queue.put({
                'type': 'done',
                'success': False,
                'message': f"Ошибка: {str(e)}"
            })

    def conversion_finished(self, success, message):
        self.start_btn.config(state=NORMAL, bg='#10b981')
        if success:
            self.log("Конвертация завершена успешно!")
            messagebox.showinfo("Готово!", message)
        else:
            self.log(f"ОШИБКА: {message}")
            messagebox.showerror("Ошибка", message)
        self.status_text.set("Готов к работе")
        self.progress.set(0)
        self.percent_label.config(text="0%")


class PDFGenerator:
    def __init__(self, zip_path, output_pdf, queue):
        self.zip_path = zip_path
        self.output_pdf = output_pdf
        self.queue = queue
        self.pdf = FPDF()
        self.font_loaded = False
        self.setup_fonts()

    def setup_fonts(self):
        """Настраивает шрифты с поддержкой кириллицы"""
        possible_paths = [
            resource_path(os.path.join('fonts', 'DejaVuSans.ttf')),
            resource_path('DejaVuSans.ttf'),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'DejaVuSans.ttf'),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'DejaVuSans.ttf'),
        ]

        font_regular = None
        font_bold = None

        for path in possible_paths:
            bold_path = path.replace('DejaVuSans.ttf', 'DejaVuSans-Bold.ttf')
            if os.path.exists(path) and os.path.exists(bold_path):
                font_regular = path
                font_bold = bold_path
                break

        if font_regular and font_bold:
            try:
                self.pdf.add_font('DejaVu', '', font_regular, uni=True)
                self.pdf.add_font('DejaVu', 'B', font_bold, uni=True)
                self.font_name = 'DejaVu'
                self.font_loaded = True
            except Exception as e:
                print(f"Ошибка загрузки шрифта: {e}")
                self.font_name = 'helvetica'
        else:
            print("Шрифт DejaVu не найден!")
            self.font_name = 'helvetica'

        self.pdf.add_page()
        self.pdf.set_font(self.font_name, '', 10)

    def send_progress(self, value, current_file=""):
        self.queue.put({'type': 'progress', 'value': value, 'current_file': current_file})

    def send_log(self, text):
        self.queue.put({'type': 'log', 'text': text})

    def process(self):
        with zipfile.ZipFile(self.zip_path, 'r') as zf:
            file_list = [f for f in zf.namelist() if not f.endswith('/')]
            all_paths = zf.namelist()
            total_files = len(file_list)

            self.send_progress(5, "Создание структуры...")
            self.pdf.set_font(self.font_name, 'B', 16)
            self.pdf.cell(0, 10, 'Архив: ' + os.path.basename(self.zip_path), ln=1)
            self.pdf.ln(5)

            self.pdf.set_font(self.font_name, 'B', 12)
            self.pdf.cell(0, 10, 'Структура архива:', ln=1)
            self.pdf.ln(2)

            tree_lines = self.create_tree_structure(all_paths)
            self.pdf.set_font(self.font_name, '', 9)
            for line in tree_lines:
                if self.pdf.get_y() > 270:
                    self.pdf.add_page()
                self.pdf.cell(0, 4, line, ln=1)

            self.pdf.add_page()
            self.send_progress(10)

            self.pdf.set_font(self.font_name, 'B', 14)
            self.pdf.cell(0, 10, 'Содержимое файлов:', ln=1)
            self.pdf.ln(5)

            binary_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.ico',
                                 '.mp3', '.mp4', '.avi', '.mov', '.zip', '.rar',
                                 '.7z', '.exe', '.dll', '.bin', '.dat', '.db'}

            for idx, file_path in enumerate(sorted(file_list)):
                progress = 10 + (90 * (idx + 1) / total_files)
                self.send_progress(progress, file_path)

                ext = Path(file_path).suffix.lower()
                if ext in binary_extensions:
                    self.send_log(f"Пропущен (бинарный): {file_path}")
                    continue

                if self.pdf.get_y() > 250:
                    self.pdf.add_page()

                self.pdf.set_font(self.font_name, 'B', 11)
                self.pdf.set_fill_color(230, 230, 230)
                self.pdf.cell(0, 8, f'Файл: {file_path}', ln=1, fill=True)
                self.pdf.ln(2)

                try:
                    with zf.open(file_path) as file:
                        content = file.read()
                        text = self.decode_text(content)

                        self.pdf.set_font(self.font_name, '', 9)
                        if text.strip():
                            self.add_text_to_pdf(text, 9, 4)
                        else:
                            self.pdf.set_text_color(128, 128, 128)
                            self.pdf.cell(0, 5, '[Пустой файл]', ln=1)
                            self.pdf.set_text_color(0, 0, 0)

                except Exception as e:
                    self.pdf.set_text_color(255, 0, 0)
                    self.pdf.cell(0, 5, f'[Ошибка: {str(e)}]', ln=1)
                    self.pdf.set_text_color(0, 0, 0)

                self.pdf.ln(5)
                self.pdf.line(10, self.pdf.get_y(), 200, self.pdf.get_y())
                self.pdf.ln(3)

            self.send_progress(100, "Сохранение PDF...")
            self.pdf.output(self.output_pdf)
            self.send_log(f"PDF сохранен: {self.output_pdf}")

    def create_tree_structure(self, file_list):
        tree = {}
        for file_path in file_list:
            parts = file_path.split('/')
            current = tree
            for part in parts:
                if part not in current:
                    current[part] = {}
                current = current[part]

        lines = []

        def build_lines(node, prefix="", is_last=True):
            items = list(node.items())
            for i, (name, children) in enumerate(items):
                is_last_item = i == len(items) - 1
                connector = "└── " if is_last_item else "├── "
                lines.append(f"{prefix}{connector}{name}")
                if children:
                    extension = "    " if is_last_item else "│   "
                    build_lines(children, prefix + extension, is_last_item)

        build_lines(tree)
        return lines

    def decode_text(self, content):
        for encoding in ['utf-8', 'cp1251', 'latin-1']:
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        return "[Невозможно декодировать файл]"

    def add_text_to_pdf(self, text, font_size=10, line_height=5):
        self.pdf.set_font(self.font_name, '', font_size)

        lines = text.split('\n')
        for line in lines:
            if self.pdf.get_string_width(line) > 180:
                words = line.split(' ')
                current_line = ""
                for word in words:
                    if self.pdf.get_string_width(current_line + " " + word) < 180:
                        current_line += " " + word if current_line else word
                    else:
                        self.pdf.cell(0, line_height, current_line, ln=1)
                        current_line = word
                if current_line:
                    self.pdf.cell(0, line_height, current_line, ln=1)
            else:
                self.pdf.cell(0, line_height, line, ln=1)


if __name__ == "__main__":
    root = Tk()
    app = ModernZipToPDFConverter(root)
    root.mainloop()