# PyInstaller spec — builds Contact Converter.app (standalone, no Python install needed)
# Run: ./scripts/build_mac_app.sh

import sys
from pathlib import Path

block_cipher = None
root = Path(SPECPATH)

a = Analysis(
    ["run.py"],
    pathex=[str(root)],
    binaries=[],
    datas=[
        (str(root / "contact_converter" / "static"), "contact_converter/static"),
    ],
    hiddenimports=[
        "contact_converter",
        "contact_converter.__main__",
        "contact_converter.web",
        "contact_converter.converter",
        "contact_converter.parser",
        "contact_converter.vcf_exporter",
        "contact_converter.folder_picker",
        "contact_converter.paths",
        "contact_converter.startup",
        "contact_converter.models",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Contact Converter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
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
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Contact Converter",
)

app = BUNDLE(
    coll,
    name="Contact Converter.app",
    icon=None,
    bundle_identifier="com.contactconverter.local",
    info_plist={
        "CFBundleDisplayName": "Contact Converter",
        "CFBundleName": "Contact Converter",
        "CFBundleVersion": "0.5.1",
        "CFBundleShortVersionString": "0.5.1",
        "NSHighResolutionCapable": True,
    },
)
