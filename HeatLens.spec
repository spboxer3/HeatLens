# PyInstaller spec — onedir GUI build for HeatLens
# Usage:
#   .\.venv\Scripts\python.exe -m PyInstaller HeatLens.spec --noconfirm
# Output: dist/HeatLens/HeatLens.exe + _internal/

from PyInstaller.utils.hooks import collect_all

block_cipher = None

datas, binaries, hiddenimports = [], [], []

# Heavy native+data packages — pull everything to avoid mysterious runtime
# ModuleNotFoundError / missing .pth / missing fonts.
for pkg in (
    "torch",
    "torchvision",
    "PySide6",
    "shiboken6",
    "deepgaze_pytorch",
    "clip",
    "playwright",
    "matplotlib",
    "scipy",
    "PIL",
    "google",          # google.generativeai namespace
    "google_generativeai",
    "anthropic",
    "openai",
    "einops",
):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception as e:
        print(f"[spec] skip {pkg}: {e}")

hiddenimports += [
    "google.generativeai",
    "google.ai.generativelanguage",
    "google.api_core",
    "google.auth",
    "pkg_resources",
    "pkg_resources.extern",
    "dotenv",
]

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas + [
        (".env.example", "."),
        ("assets/icon.ico", "assets"),
        ("assets/icon_256.png", "assets"),
        ("assets/fonts/SpaceGrotesk-Variable.ttf", "assets/fonts"),
        ("assets/fonts/JetBrainsMono-Variable.ttf", "assets/fonts"),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "PyQt5",
        "PyQt6",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="HeatLens",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,            # GUI app: no console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="assets/icon.ico",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="HeatLens",
)
