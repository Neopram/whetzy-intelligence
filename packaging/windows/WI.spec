# PyInstaller one-folder distribution; existing WI engine remains the source of truth.
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parents[1]

# GUI manager + complete existing WI Mission Control engine.
a = Analysis(
    [str(ROOT / "packaging" / "windows" / "wi_desktop.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ROOT / "ui"), "ui"),
        (str(ROOT / "config"), "config"),
    ],
    hiddenimports=collect_submodules("wi"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "IPython", "notebook", "jupyter"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name="WI",
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
    console=False, disable_windowed_traceback=False,
    argv_emulation=False, target_arch=None, codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe, a.binaries, a.datas, strip=False, upx=False,
    upx_exclude=[], name="WI"
)

# A distinct console executable is required for the PowerShell migration pipe.
# A windowed PyInstaller executable has no stdin/stdout streams on Windows.
a_import = Analysis(
    [str(ROOT / "packaging" / "windows" / "import_legacy_secrets.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[],
    hiddenimports=["wi.windows_desktop"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "IPython", "notebook", "jupyter"],
    noarchive=False,
)
pyz_import = PYZ(a_import.pure)
exe_import = EXE(
    pyz_import, a_import.scripts, [], exclude_binaries=True,
    name="WI-ImportSecrets", debug=False,
    bootloader_ignore_signals=False, strip=False, upx=False,
    console=True, disable_windowed_traceback=False,
    argv_emulation=False, target_arch=None, codesign_identity=None,
    entitlements_file=None,
)
coll_import = COLLECT(
    exe_import, a_import.binaries, a_import.datas,
    strip=False, upx=False, upx_exclude=[], name="WI-ImportSecrets"
)
