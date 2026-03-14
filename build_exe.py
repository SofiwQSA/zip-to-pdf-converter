import PyInstaller.__main__
import os
import shutil

# Очистка старых сборок
for folder in ['build', 'dist', '__pycache__']:
    if os.path.exists(folder):
        shutil.rmtree(folder)
for file in os.listdir('.'):
    if file.endswith('.spec'):
        os.remove(file)

# Проверяем наличие шрифтов
fonts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
if not os.path.exists(fonts_dir):
    print("❌ ОШИБКА: Папка fonts не найдена!")
    print("Создай папку 'fonts' и положи туда DejaVuSans.ttf и DejaVuSans-Bold.ttf")
    exit(1)

required_fonts = ['DejaVuSans.ttf', 'DejaVuSans-Bold.ttf']
for font in required_fonts:
    if not os.path.exists(os.path.join(fonts_dir, font)):
        print(f"❌ ОШИБКА: Шрифт {font} не найден в папке fonts!")
        exit(1)

print("✅ Шрифты найдены, начинаю сборку...")

PyInstaller.__main__.run([
    'zip_to_pdf.py',
    '--onefile',
    '--windowed',
    '--name=ZIPtoPDFConverter',
    '--add-data', f'{fonts_dir}{os.pathsep}fonts',
    '--hidden-import=fpdf',
    '--clean',
    '--noconfirm'
])

print("\n✅ Сборка завершена!")
print("📁 EXE файл находится в папке: dist/ZIPtoPDFConverter.exe")