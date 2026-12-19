# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for macOS — .app bundle

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(SPEC)))

from release_metadata import APP_NAME, APP_VERSION


APP_BUNDLE_NAME = f"{APP_NAME} V{APP_VERSION}"

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'unicodedata',
        'ssl',
        '_ssl',
        'matplotlib.backends.backend_tkagg',
        'matplotlib.backends._backend_tk',
        'mpl_toolkits.mplot3d',
        'ui.view_3d',
        'ui.graphs',
        'ui.schematic',
        'pyaga8',
        'pygerg',
        'cryptography',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_BUNDLE_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP_BUNDLE_NAME,
)

app = BUNDLE(
    coll,
    name=APP_BUNDLE_NAME + ".app",
    icon=None,
    display_name=APP_NAME,
    version=APP_VERSION,
)
