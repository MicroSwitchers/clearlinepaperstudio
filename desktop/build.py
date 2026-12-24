# Builds both versions into dist/. Run Build.cmd, or: python desktop/build.py
#   dist/ClearLine Paper Studio (web).zip   the website files, ready to upload
#   dist/ClearLine Paper Studio/            the Windows app, made from the Electron files already on this computer
# Each build replaces the last one. The version number comes from APP_VERSION in index.html.
import shutil,os,re,json,struct,ctypes,zipfile
from ctypes import wintypes as w
from pathlib import Path
DESK=Path(__file__).resolve().parent;HERE=WEB=DESK.parent;OUT=HERE/'dist/ClearLine Paper Studio';NAME='ClearLine Paper Studio'
DIST=Path(os.environ['APPDATA'])/'npm/node_modules/electron/dist'
VER=re.search(r"const APP_VERSION = '([\d.]+)'",(WEB/'index.html').read_text(encoding='utf8'))[1]
pk=json.loads((DESK/'package.json').read_text(encoding='utf8'))
if pk['version']!=VER: pk['version']=VER;(DESK/'package.json').write_text(json.dumps(pk,indent=2)+'\n',encoding='utf8')
(HERE/'dist').mkdir(exist_ok=True)

# Web version
SITE=['index.html','sw.js','manifest.webmanifest','favicon.ico','_headers','.htaccess','.nojekyll','LICENSE','README.md','THIRD-PARTY-NOTICES.md','fonts','icons','screenshots','open-adapted-paper-format']
ZIP=HERE/'dist'/(NAME+' (web).zip')
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(f for s in SITE for f in ([WEB/s] if (WEB/s).is_file() else (WEB/s).rglob('*'))):
        if f.is_file() and '__pycache__' not in f.parts: z.write(f,f.relative_to(WEB).as_posix())
print('Web version',VER,'->',ZIP)

# Windows app
if not (DIST/'electron.exe').exists(): raise SystemExit('Electron is missing. Install it with: npm install -g electron')
if OUT.exists() and not (OUT/'clearline-build.txt').exists(): raise SystemExit('That folder is not one of these builds')
OUT.mkdir(parents=True,exist_ok=True);(OUT/'clearline-build.txt').write_text('Built from ClearLine Paper Studio '+VER+'\n')
for f in DIST.iterdir():
    if f.is_file(): 
        d=OUT/(NAME+'.exe' if f.name=='electron.exe' else {'LICENSE':'LICENSE.electron.txt'}.get(f.name,f.name))
        if f.name=='version': continue
        if f.name=='electron.exe' or not d.exists(): shutil.copy2(f,d)
(OUT/'locales').mkdir(exist_ok=True)
for l in ('en-US','en-GB'): shutil.copy2(DIST/f'locales/{l}.pak',OUT/f'locales/{l}.pak')
A=OUT/'resources/app';(A/'web').mkdir(parents=True,exist_ok=True)
for f in ('main.js','preload.js','package.json'): shutil.copy2(DESK/f,A/f)
for f in ('index.html','favicon.ico','manifest.webmanifest','LICENSE','THIRD-PARTY-NOTICES.md'): shutil.copy2(WEB/f,A/'web'/f)
for d in ('icons','fonts'): shutil.copytree(WEB/d,A/'web'/d,dirs_exist_ok=True)
# icon and details of the program file
exe=str(OUT/(NAME+'.exe'));k=ctypes.WinDLL('kernel32',use_last_error=True)
k.BeginUpdateResourceW.restype=w.HANDLE;k.BeginUpdateResourceW.argtypes=[w.LPCWSTR,w.BOOL]
k.UpdateResourceW.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_void_p,w.WORD,ctypes.c_void_p,w.DWORD];k.EndUpdateResourceW.argtypes=[w.HANDLE,w.BOOL]
k.LoadLibraryExW.restype=w.HMODULE;k.LoadLibraryExW.argtypes=[w.LPCWSTR,w.HANDLE,w.DWORD];k.FreeLibrary.argtypes=[w.HMODULE]
NP=ctypes.WINFUNCTYPE(w.BOOL,w.HMODULE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p);LP=ctypes.WINFUNCTYPE(w.BOOL,w.HMODULE,ctypes.c_void_p,ctypes.c_void_p,w.WORD,ctypes.c_void_p)
k.EnumResourceNamesW.argtypes=[w.HMODULE,ctypes.c_void_p,NP,ctypes.c_void_p];k.EnumResourceLanguagesW.argtypes=[w.HMODULE,ctypes.c_void_p,ctypes.c_void_p,LP,ctypes.c_void_p]
found=[];m=k.LoadLibraryExW(exe,None,2)
def names(kind):
    def each(h,t,n,_):
        n=n or 0;key=n if n<65536 else ctypes.wstring_at(n)
        def lang(h2,t2,n2,l,_2): found.append((kind,key,l));return True
        k.EnumResourceLanguagesW(h,t,n,LP(lang),None);return True
    k.EnumResourceNamesW(m,kind,NP(each),None)
for kind in (14,16): names(kind)
k.FreeLibrary(m)
ico=(WEB/'favicon.ico').read_bytes();count=struct.unpack_from('<H',ico,4)[0]
def utf(s): return s.encode('utf-16le')+b'\0\0'
def pad(b): return b+b'\0'*(-len(b)%4)
def node(key,val=b'',typ=1,kids=b'',vlen=None):
    body=pad(b'\0'*6+utf(key))[6:]+val;body=pad(b'\0'*6+body)[6:]+kids
    return struct.pack('<HHH',6+len(body),len(val) if vlen is None else vlen,typ)+body
v=[int(x) for x in VER.split('.')]+[0];ms,ls=v[0]<<16|v[1],v[2]<<16
fixed=struct.pack('<13I',0xFEEF04BD,0x10000,ms,ls,ms,ls,0x3f,0,0x40004,1,0,0,0)
strs=b''.join(pad(node(a,utf(b),1,vlen=len(b)+1)) for a,b in {'CompanyName':NAME,'FileDescription':NAME,'FileVersion':VER,'InternalName':NAME,'OriginalFilename':NAME+'.exe','ProductName':NAME,'ProductVersion':VER,'LegalCopyright':'Built with Electron. See the license files in this folder.'}.items())
info=node('VS_VERSION_INFO',fixed,0,pad(node('StringFileInfo',kids=node('040904b0',kids=strs)))+node('VarFileInfo',kids=node('Translation',struct.pack('<HH',0x409,1200),0)))
h=k.BeginUpdateResourceW(exe,False)
def put(kind,key,lang,data):
    n=ctypes.cast(ctypes.c_wchar_p(key),ctypes.c_void_p) if isinstance(key,str) else ctypes.c_void_p(key)
    if not k.UpdateResourceW(h,ctypes.c_void_p(kind),n,lang,data,len(data) if data else 0): raise ctypes.WinError(ctypes.get_last_error())
grp=struct.pack('<HHH',0,1,count)
for i in range(count):
    b=struct.unpack_from('<BBBBHHII',ico,6+16*i);put(3,900+i,1033,ico[b[7]:b[7]+b[6]]);grp+=struct.pack('<BBBBHHIH',*b[:7],900+i)
for kind,key,lang in found: put(kind,key,lang,grp if kind==14 else info)
if not k.EndUpdateResourceW(h,False): raise ctypes.WinError(ctypes.get_last_error())
print('Windows app',VER,'->',OUT)
