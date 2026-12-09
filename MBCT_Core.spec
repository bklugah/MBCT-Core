# Build from the repository root: pyinstaller MBCT_Core.spec --clean --noconfirm
import os
import sys
from pathlib import Path
from build_common import add_dir, collect_packages, icon_for, EXCLUDES

ROOT = Path(os.getcwd())
datas = []
add_dir(datas, ROOT, 'assets')
add_dir(datas, ROOT, 'data')
add_dir(datas, ROOT, 'mni_templates')
add_dir(datas, ROOT, 'white_matter_atlases')
add_dir(datas, ROOT, 'cbig_network_correspondence_data')
pdatas, binaries, hiddenimports = collect_packages([
    'nilearn', 'nibabel', 'scipy', 'pandas', 'matplotlib',
    'cbig_network_correspondence'])
datas += pdatas

a = Analysis(['mbct_core.py'], pathex=[str(ROOT)], binaries=binaries, datas=datas,
             hiddenimports=hiddenimports, hookspath=[], hooksconfig={}, runtime_hooks=[],
             excludes=EXCLUDES + ['nimare', 'pymare', 'vtk', 'vtkmodules'],
             noarchive=False)
pyz = PYZ(a.pure, a.zipped_data)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='MBCT-Core', debug=False,
          console=False, icon=icon_for(ROOT))
coll = COLLECT(exe, a.binaries, a.zipfiles, a.datas, name='MBCT-Core')
if sys.platform == 'darwin':
    app = BUNDLE(coll, name='MBCT Core.app', icon=icon_for(ROOT),
                 bundle_identifier='com.bklugah.mbct.core')
