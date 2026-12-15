#!/usr/bin/env python3
import os, re, sys, json, time, shutil, subprocess
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse, unquote

try:
    import requests
except ImportError:
    print("❌ Rode: pip install requests yt-dlp")
    sys.exit(1)

BASE = Path(__file__).parent
DL = BASE / "downloads"
HIST = BASE / "historico.txt"
PREFS_F = BASE / "prefs.json"

CATS = {
    "musicas": [".mp3",".wav",".flac",".aac",".ogg",".m4a",".opus"],
    "videos": [".mp4",".mkv",".avi",".mov",".webm",".flv",".3gp"],
    "imagens": [".jpg",".jpeg",".png",".gif",".webp",".svg"],
    "documentos": [".pdf",".doc",".docx",".xls",".xlsx",".ppt",".pptx",".txt",".epub",".csv"],
    "compactados": [".zip",".rar",".tar",".gz",".bz2",".7z",".xz",".tgz",".tar.gz"],
    "programas": [".apk",".xapk",".exe",".msi",".deb",".rpm",".sh",".bin"],
    "torrents": [".torrent"],
    "outros": []
}
NOMES = {"musicas":"🎵 Músicas","videos":"🎬 Vídeos","imagens":"🖼️ Imagens","documentos":"📄 Documentos",
         "compactados":"🗜️ Compactados","programas":"📱 Programas/APK","torrents":"🌊 Torrents","outros":"📦 Outros"}
TEMAS = {
    "neon": {"nome":"✨ Neon","R":"\033[0m","B":"\033[1m","G":"\033[92m","Y":"\033[93m","E":"\033[91m","C":"\033[96m","M":"\033[95m","T":"\033[1;95m"},
    "noturno": {"nome":"🌙 Noturno","R":"\033[0m","B":"\033[1m","G":"\033[32m","Y":"\033[33m","E":"\033[31m","C":"\033[36m","M":"\033[35m","T":"\033[1;35m"},
    "claro": {"nome":"☀️ Claro","R":"\033[0m","B":"\033[1m","G":"\033[1;32m","Y":"\033[1;33m","E":"\033[1;31m","C":"\033[1;36m","M":"\033[1;35m","T":"\033[1;34m"},
    "matrix": {"nome":"🟢 Matrix","R":"\033[0m","B":"\033[1m","G":"\033[1;92m","Y":"\033[92m","E":"\033[91m","C":"\033[92m","M":"\033[1;92m","T":"\033[1;92m"}
}

def load_prefs():
    d = {"tema":"neon","desligado":False}
    if PREFS_F.exists():
        try: d.update(json.loads(PREFS_F.read_text()))
        except: pass
    if d.get("tema") not in TEMAS: d["tema"] = "neon"
    return d

def save_prefs():
    try: PREFS_F.write_text(json.dumps(PREFS, indent=2))
    except: pass

PREFS = load_prefs()
class C: pass
def set_tema(t):
    for k,v in TEMAS.get(t, TEMAS["neon"]).items():
        if k != "nome": setattr(C, k, v)
set_tema(PREFS["tema"])

def init_dirs():
    DL.mkdir(exist_ok=True)
    for c in CATS: (DL/c).mkdir(exist_ok=True)
    for f, msg in [("lista_musicas.txt","# 1 link por linha\n"),("lista_videos.txt","# 1 link por linha\n"),("lista.txt","# 1 link por linha\n")]:
        p = BASE/f
        if not p.exists(): p.write_text(msg)

def banner():
    wl = "📴 ON" if PREFS.get("desligado") else "OFF"
    tnome = TEMAS.get(PREFS.get("tema"), TEMAS["neon"])["nome"]
    print(f"""{C.T}
╔══════════════════════════════════════╗
║ 📥 DOWNLOADE • Tema: {tnome}
║ 📴 Tela Apagada/2º Plano: {wl}
╚══════════════════════════════════════╝{C.R}""")

def hist(u, p, c):
    try:
        with open(HIST, "a") as f:
            f.write(f"[{datetime.now():%d/%m %H:%M}] | {c} | {p} | {u}\n")
    except: pass

def ext(n):
    l = (n or "").lower()
    for d in (".tar.gz",".tar.bz2",".tar.xz"):
        if l.endswith(d): return d
    return Path(n).suffix.lower() if n else ""

def cat_de(n):
    e = ext(n)
    if e == ".xapk": return "programas"
    for c, es in CATS.items():
        if e in es: return c
    return "outros"

def clean(n):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", n).strip(" .") or "arquivo"

def nome_apk(u):
    m = re.search(r'/(?:XAPK|APK)/([a-zA-Z0-9_.]+)', u)
    return (m.group(1) + (".xapk" if "/XAPK/" in u else ".apk")) if m else None

def get_nome(u, h=None):
    if nome_apk(u): return nome_apk(u)
    try:
        r = requests.head(u, headers=h, allow_redirects=True, timeout=15)
        cd = r.headers.get("Content-Disposition", "")
        m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)', cd)
        if m: return clean(unquote(m.group(1)))
    except: pass
    b = os.path.basename(unquote(urlparse(u).path))
    return clean(b) if b else "download"

def fix_ext(u, n):
    if ext(n): return n
    if nome_apk(u): return nome_apk(u)
    if "/XAPK/" in u: return n + ".xapk"
    if "/APK/" in u: return n + ".apk"
    return n

def search_apk(query, limit=12):
    h = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile",
         "Accept-Language": "en-US,en;q=0.9",
         "Referer": "https://apkpure.com/"}
    results, found = [], set()
    try:
        from urllib.parse import quote
        r = requests.get(f"https://apkpure.com/search?q={quote(query)}", headers=h, timeout=20)
        html = r.text
    except Exception as e:
        print(f"{C.E}❌ Erro na busca: {e}{C.R}")
        return results
    pat = re.compile(r'href="(/[^"/]+/(?:[^"/]+/)?([a-z][a-z0-9_]+(?:\.[a-z][a-z0-9_]+)+))"', re.I)
    for m in pat.finditer(html):
        pkg = m.group(2).lower()
        if pkg.count('.') < 2 or pkg in found: continue
        found.add(pkg)
        chunk = html[max(0, m.start()-150):min(len(html), m.end()+500)]
        nm = re.search(r'title="([^"]+)"', chunk)
        name = nm.group(1).strip() if nm else pkg
        results.append((pkg, name))
        if len(results) >= limit: break
    return results

def baixar_apk(pkg, name=None):
    pasta = DL / "programas"
    pasta.mkdir(exist_ok=True)
    h = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile", "Referer": "https://apkpure.com/"}
    for tipo in ("XAPK", "APK"):
        ext_f = ".xapk" if tipo == "XAPK" else ".apk"
        nome = f"{clean(name) if name else pkg}{ext_f}"
        url = f"https://d.apkpure.com/b/{tipo}/{pkg}?version=latest"
        print(f"{C.C}🔍 Tentando {tipo} de {name or pkg}...{C.R}")
        try:
            r = requests.get(url, headers=h, stream=True, timeout=20, allow_redirects=True)
            if r.status_code != 200: continue
            r.close()
            cam = dl_file(url, pasta, nome)
            if cam:
                hist(url, str(cam), "programas")
                print(f"{C.G}✅ APK salvo: {cam.name}{C.R}")
                return cam
        except Exception as e:
            print(f"{C.Y}⚠️ {tipo}: {e}{C.R}")
    print(f"{C.E}❌ Não foi possível baixar {pkg}{C.R}")
    return None

def search_file(query, filetype=None, limit=12):
    h = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile"}
    q = f"{query} filetype:{filetype}" if filetype else query
    urls = []
    try:
        r = requests.post("https://html.duckduckgo.com/html/", data={"q": q}, headers=h, timeout=20)
        for m in re.finditer(r'uddg=([^&"]+)', r.text):
            u = unquote(m.group(1))
            if u.startswith("http") and u not in urls: urls.append(u)
            if len(urls) >= limit: break
    except Exception as e:
        print(f"{C.E}❌ Erro: {e}{C.R}")
    return urls

def desenhar_barra(baixado, total, inicio, nome, ultimo_print):
    agora = time.time()
    if agora - ultimo_print < 0.5 and baixado < total: return ultimo_print
    dec = agora - inicio
    vel = baixado / dec if dec > 0 else 0
    if total > 0:
        pct = min(100.0, (baixado / total) * 100)
        preench = int((pct / 100) * 18)
        barra = "█" * preench + "░" * (18 - preench)
        falta = max(0, total - baixado)
        eta = falta / vel if vel > 0 else 0
        linha = f"\r{C.C}📥 [{barra}] {pct:5.1f}% | {baixado/1048576:.2f}/{total/1048576:.2f}MB | {vel/1048576:.2f}MB/s | ⏱ {int(eta//60):02d}:{int(eta%60):02d}{C.R}"
    else:
        linha = f"\r{C.C}📥 {nome[:18]} | {baixado/1048576:.2f}MB | {vel/1048576:.2f}MB/s{C.R}"
    print(linha, end="", flush=True)
    return agora

def dl_file(u, pasta, nome=None):
    h = {"User-Agent":"Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile", "Referer":"https://apkpure.com/"}
    n = fix_ext(u, nome or get_nome(u, h))
    try:
        r = requests.get(u, headers=h, stream=True, timeout=30, allow_redirects=True)
        r.raise_for_status()
    except Exception as e:
        print(f"{C.E}❌ Erro: {e}{C.R}"); return None
    tot = int(r.headers.get("Content-Length", 0))
    p = pasta / n; i = 1
    while p.exists(): p = pasta / f"{p.stem} ({i}){p.suffix}"; i += 1
    baixado = 0; inicio = time.time(); ultimo = 0.0
    try:
        with open(p, "wb") as f:
            for ch in r.iter_content(16384):
                if ch:
                    f.write(ch); baixado += len(ch)
                    ultimo = desenhar_barra(baixado, tot, inicio, p.name, ultimo)
        desenhar_barra(baixado, max(tot, baixado), inicio, p.name, 0)
        print(f"\n{C.G}✅ Concluído: {p.name}{C.R}")
    except Exception as e:
        print(f"\n{C.E}❌ {e}{C.R}")
        if p.exists(): p.unlink()
        return None
    return p

def is_mega(u): return "mega.nz" in u or "mega.co.nz" in u
def is_mediafire(u): return "mediafire.com" in u
def is_media(u):
    return bool(re.search(r'(youtube\.com|youtu\.be|vimeo|tiktok|instagram|facebook|twitter|x\.com|soundcloud|spotify|twitch)', u, re.I))

def baixar_mega(u):
    if not shutil.which("megadl"):
        print(f"{C.E}❌ pkg install megatools -y{C.R}"); return False
    pasta = DL / "outros"; pasta.mkdir(exist_ok=True)
    try:
        subprocess.run(["megadl", "--path", str(pasta), u], check=True)
        return True
    except Exception as e:
        print(f"{C.E}❌ {e}{C.R}"); return False

def baixar_mediafire(u):
    h = {"User-Agent":"Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile"}
    try:
        html = requests.get(u, headers=h, timeout=20).text
        m = re.search(r'https://download[^"\'<> ]+mediafire\.com[^"\'<> ]+', html)
        if m:
            direto = m.group(0).replace("&amp;", "&")
            cam = dl_file(direto, DL / ("compactados" if ".zip" in direto.lower() else "outros"))
            if cam: return True
    except: pass
    return dl_yt(u, "video")

def dl_yt(u, fmt="video"):
    cmd = ["yt-dlp"] if shutil.which("yt-dlp") else [sys.executable, "-m", "yt_dlp"]
    if fmt == "audio":
        d = DL / "musicas"; a = ["-x","--audio-format","mp3","-o",str(d/"%(title)s.%(ext)s"),"--no-playlist",u]
    elif fmt == "audio_pl":
        d = DL / "musicas"; a = ["-x","--audio-format","mp3","-o",str(d/"%(playlist_title)s/%(title)s.%(ext)s"),u]
    elif fmt == "video_pl":
        d = DL / "videos"; a = ["-f","best[ext=mp4]/best","-o",str(d/"%(playlist_title)s/%(title)s.%(ext)s"),u]
    else:
        d = DL / "videos"; a = ["-f","best[ext=mp4]/best","-o",str(d/"%(title)s.%(ext)s"),"--no-playlist",u]
    try:
        subprocess.run(cmd + a, check=True); return True
    except Exception as e:
        print(f"{C.E}❌ yt-dlp: {e}{C.R}"); return False

def baixar(u, nome=None, forcar=None, midia=None):
    u = u.strip().strip("'\"")
    if not u.startswith("http"): return False
    if is_mega(u): return baixar_mega(u)
    if is_mediafire(u): return baixar_mediafire(u)
    if is_media(u):
        fmt = midia or "video"
        ok = dl_yt(u, fmt)
        return ok
    n = nome or get_nome(u)
    c = forcar if forcar in CATS else cat_de(n)
    cam = dl_file(u, DL / c, n)
    if cam:
        hist(u, str(cam), c)
        print(f"{C.C}📂 Salvo em: {NOMES[c]}{C.R}")
        return True
    return False

def ler_txt(f):
    p = BASE / f
    if not p.exists(): p = Path(f).expanduser()
    if not p.exists(): return []
    return [l.strip() for l in p.read_text(errors="ignore").splitlines() if l.strip() and not l.startswith("#")]

def dl_lista(f, tipo="audio"):
    us = ler_txt(f)
    cat = "musicas" if tipo == "audio" else "videos"
    for i, u in enumerate(us, 1):
        print(f"{C.B}[{i}/{len(us)}]{C.R} {u}")
        if is_media(u): dl_yt(u, tipo)
        else: baixar(u, forcar=cat, midia=tipo)

def listar():
    for c, nb in NOMES.items():
        p = DL / c
        if not p.exists(): continue
        fs = [x for x in p.iterdir() if x.is_file()]
        if not fs: continue
        print(f"\n{C.C}{nb}{C.R} ({len(fs)})")
        for x in fs: print(f"  • {x.name} ({x.stat().st_size/1048576:.2f} MB)")

def extrair():
    p = DL / "compactados"
    fs = [x for x in p.iterdir() if x.is_file()] if p.exists() else []
    for x in fs:
        d = p / x.stem; d.mkdir(exist_ok=True)
        try:
            if ext(x.name) in (".zip",".tar",".tar.gz",".tgz",".tar.bz2",".gz"):
                shutil.unpack_archive(str(x), str(d))
            elif shutil.which("7z"):
                subprocess.run(["7z","x",str(x),f"-o{d}","-y"], check=True, stdout=subprocess.DEVNULL)
            print(f"{C.G}✅ Extraído: {x.name}{C.R}")
        except Exception as e: print(f"{C.E}❌ {x.name}: {e}{C.R}")

def copiar_cel():
    d = Path.home() / "storage" / "downloads"
    if not d.exists(): print(f"{C.Y}⚠️ Rode: termux-setup-storage{C.R}"); return
    n = 0
    for x in DL.rglob("*"):
        if x.is_file():
            try: shutil.copy2(x, d / x.name); n += 1
            except: pass
    print(f"{C.G}✅ {n} copiados.{C.R}")

def wakelock():
    PREFS["desligado"] = not PREFS.get("desligado", False)
    save_prefs()
    if shutil.which("termux-wake-lock"):
        subprocess.run(["termux-wake-lock" if PREFS["desligado"] else "termux-wake-unlock"],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"{C.G}📴 2º plano: {'ON' if PREFS['desligado'] else 'OFF'}{C.R}")

def menu_buscar_apk():
    q = input("🔍 Nome do app: ").strip()
    if not q: return
    res = search_apk(q)
    if not res: print(f"{C.E}❌ Nada.{C.R}"); return
    for i, (pkg, name) in enumerate(res, 1):
        print(f"{i:>2}. {C.B}{name}{C.R} ({C.Y}{pkg}{C.R})")
    e = input("Baixar qual? (Enter=cancelar): ").strip()
    if e.isdigit() and 1 <= int(e) <= len(res):
        pkg, name = res[int(e)-1]; baixar_apk(pkg, name)

def menu_buscar_arquivo():
    q = input("🔍 Buscar: ").strip()
    if not q: return
    ft = input("Extensão (pdf/apk/mp3... Enter=qualquer): ").strip()
    urls = search_file(q, ft or None)
    for i, u in enumerate(urls, 1): print(f"{i:>2}. {u[:75]}")
    e = input("Baixar qual? (Enter=cancelar): ").strip()
    if e.isdigit() and 1 <= int(e) <= len(urls): baixar(urls[int(e)-1])


def menu():
    init_dirs(); banner()
    while True:
        print(f"\n{C.C}══ MENU ══{C.R}")
        opcoes = [
            ("1","🔗 Baixar URL"),
            ("2","🎵 Música MP3"),
            ("3","🎬 Vídeo MP4"),
            ("4","📦 Arquivo direto (ZIP/RAR/PDF/APK/XAPK)"),
            ("5","☁️ MEGA"),
            ("6","🔥 MediaFire"),
            ("7","🎼 Playlist Música"),
            ("8","🎞️ Playlist Vídeo"),
            ("9","📝 Lista Geral (lista.txt)"),
            ("10","🎵 Lista Músicas"),
            ("11","🎬 Lista Vídeos"),
            ("12","🗜️ Extrair Compactados"),
            ("13","📊 Ver Downloads"),
            ("14","📜 Histórico"),
            ("15","💾 Espaço em disco"),
            ("16","📲 Copiar p/ Download do Celular"),
            ("17","🎨 Trocar Tema"),
            ("18","📴 Tela Apagada / 2º Plano"),
            ("19","🔄 Atualizar yt-dlp"),
            ("20","🔍 Buscar APK/App pelo NOME (APKPure)"),
            ("21","🔎 Buscar arquivo geral (DuckDuckGo)"),
            ("0","🚪 Sair")
        ]
        for k, v in opcoes: print(f"{C.C}{k:>2}{C.R} - {v}")
        op = input(f"{C.B}➤ Opção: {C.R}").strip()
        if op == "0": break
        elif op == "1":
            u = input("🔗 URL: ").strip()
            if u: baixar(u)
        elif op == "2":
            u = input("🔗 URL música: ").strip()
            if u: baixar(u, forcar="musicas", midia="audio" if is_media(u) else None)
        elif op == "3":
            u = input("🔗 URL vídeo: ").strip()
            if u: baixar(u, forcar="videos", midia="video" if is_media(u) else None)
        elif op == "4":
            u = input("🔗 URL arquivo: ").strip()
            if u: baixar(u)
        elif op == "5":
            u = input("☁️ Link MEGA: ").strip()
            if u: baixar_mega(u)
        elif op == "6":
            u = input("🔥 Link MediaFire: ").strip()
            if u: baixar_mediafire(u)
        elif op == "7":
            u = input("🔗 Playlist música: ").strip()
            if u: dl_yt(u, "audio_pl")
        elif op == "8":
            u = input("🔗 Playlist vídeo: ").strip()
            if u: dl_yt(u, "video_pl")
        elif op == "9":
            dl_lista(input("txt (Enter=lista.txt): ").strip() or "lista.txt", "video")
        elif op == "10":
            dl_lista(input("txt (Enter=lista_musicas.txt): ").strip() or "lista_musicas.txt", "audio")
        elif op == "11":
            dl_lista(input("txt (Enter=lista_videos.txt): ").strip() or "lista_videos.txt", "video")
        elif op == "12": extrair()
        elif op == "13": listar()
        elif op == "14":
            if HIST.exists(): print("\n".join(HIST.read_text(errors="ignore").splitlines()[-30:]))
        elif op == "15":
            t, u, l = shutil.disk_usage(DL)
            print(f"💾 Total:{t/1e9:.1f}GB Usado:{u/1e9:.1f}GB Livre:{l/1e9:.1f}GB")
        elif op == "16": copiar_cel()
        elif op == "17":
            ks = list(TEMAS)
            print("\n".join(f"{i+1}-{TEMAS[k]['nome']}" for i, k in enumerate(ks)))
            e = input("Tema: ").strip()
            if e.isdigit() and 1 <= int(e) <= len(ks):
                PREFS["tema"] = ks[int(e)-1]; save_prefs(); set_tema(PREFS["tema"])
        elif op == "18": wakelock()
        elif op == "19": subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"])
        elif op == "20": menu_buscar_apk()
        elif op == "21": menu_buscar_arquivo()
        else: print("❌ Opção inválida")


def search_apk(query, limit=12):
    h = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile"}
    res, seen = [], set()
    try:
        r = requests.get("https://ws75.aptoide.com/api/7/apps/search",
                         params={"query": query, "limit": limit}, headers=h, timeout=20)
        for app in r.json().get("datalist", {}).get("list", []):
            pkg = app.get("package")
            name = app.get("name") or pkg
            if pkg and pkg not in seen:
                seen.add(pkg); res.append((pkg, name))
    except Exception as e:
        print(f"{C.Y}⚠️ Aptoide: {e}{C.R}")
    if not res:
        try:
            from urllib.parse import quote
            html = requests.get(f"https://apkpure.com/search?q={quote(query)}", headers=h, timeout=20).text
            for m in re.finditer(r'href="(/[^"/]+/(?:[^"/]+/)?([a-z][a-z0-9_]+(?:\.[a-z][a-z0-9_]+)+))"', html, re.I):
                pkg = m.group(2).lower()
                if pkg.count('.') >= 2 and pkg not in seen:
                    seen.add(pkg); res.append((pkg, pkg))
                if len(res) >= limit: break
        except: pass
    return res[:limit]

def baixar_apk(pkg, name=None):
    pasta = DL / "programas"; pasta.mkdir(exist_ok=True)
    h = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile"}
    nome_base = clean(name) if name else pkg
    try:
        print(f"{C.C}🔍 Buscando APK no Aptoide: {nome_base}...{C.R}")
        r = requests.get("https://ws75.aptoide.com/api/7/getApp",
                         params={"package_name": pkg}, headers=h, timeout=20)
        f = r.json().get("nodes", {}).get("meta", {}).get("data", {}).get("file", {})
        url = f.get("path") or f.get("path_alt")
        if url:
            cam = dl_file(url, pasta, nome_base + ".apk")
            if cam:
                hist(url, str(cam), "programas")
                print(f"{C.G}✅ APK salvo: {cam.name}{C.R}")
                return cam
    except Exception as e:
        print(f"{C.Y}⚠️ Aptoide dl: {e}{C.R}")
    for tipo in ("XAPK", "APK"):
        ext_f = ".xapk" if tipo == "XAPK" else ".apk"
        url = f"https://d.apkpure.com/b/{tipo}/{pkg}?version=latest"
        print(f"{C.C}🔍 Tentando APKPure {tipo}...{C.R}")
        try:
            r = requests.get(url, headers=h, stream=True, timeout=20, allow_redirects=True)
            if r.status_code == 200:
                r.close()
                cam = dl_file(url, pasta, nome_base + ext_f)
                if cam:
                    hist(url, str(cam), "programas")
                    print(f"{C.G}✅ APK salvo: {cam.name}{C.R}")
                    return cam
            else: r.close()
        except Exception as e:
            print(f"{C.Y}⚠️ APKPure {tipo}: {e}{C.R}")
    print(f"{C.E}❌ Não foi possível baixar {pkg}{C.R}")
    return None

def search_file(query, filetype=None, limit=12):
    h = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) Chrome/122 Mobile"}
    q = f"{query} filetype:{filetype}" if filetype else query
    urls = []
    def add(u):
        u = u.replace("&amp;", "&")
        if u.startswith("http") and u not in urls and not any(x in u for x in ("bing.com","microsoft.com","duckduckgo.com","google.com")):
            urls.append(u)
    try:
        r = requests.get("https://lite.duckduckgo.com/lite/", params={"q": q}, headers=h, timeout=15)
        for m in re.finditer(r'href="(https?://[^"]+)"', r.text): add(m.group(1))
    except: pass
    if len(urls) < 5:
        try:
            r = requests.get("https://www.bing.com/search", params={"q": q, "count": 20}, headers=h, timeout=15)
            for m in re.finditer(r'href="(https?://[^"]+)"', r.text): add(m.group(1))
        except: pass
    if filetype:
        ext_t = "." + filetype.lower().lstrip(".")
        filt = [u for u in urls if ext_t in u.lower() or "download" in u.lower()]
        if filt: urls = filt + [u for u in urls if u not in filt]
    return urls[:limit]

def menu_buscar_apk():
    q = input("🔍 Nome do app: ").strip()
    if not q: return
    print(f"{C.C}🔎 Buscando '{q}'...{C.R}")
    res = search_apk(q)
    if not res: print(f"{C.E}❌ Nada encontrado.{C.R}"); return
    for i, (pkg, name) in enumerate(res, 1):
        print(f"{C.C}{i:>2}{C.R}. {C.B}{name}{C.R} ({C.Y}{pkg}{C.R})")
    e = input("Baixar qual? (Enter=cancelar): ").strip()
    if e.isdigit() and 1 <= int(e) <= len(res):
        pkg, name = res[int(e)-1]; baixar_apk(pkg, name)

def menu_buscar_arquivo():
    q = input("🔍 Buscar: ").strip()
    if not q: return
    ft = input("Extensão (pdf/apk/mp3... Enter=qualquer): ").strip()
    if ft.lower() == "apk" or ("apk" in q.lower() and not ft):
        print(f"{C.C}🔎 Buscando APKs de '{q}'...{C.R}")
        res = search_apk(re.sub(r'\bapk\b', '', q, flags=re.I).strip())
        if not res: print(f"{C.E}❌ Nada encontrado.{C.R}"); return
        for i, (pkg, name) in enumerate(res, 1):
            print(f"{C.C}{i:>2}{C.R}. {C.B}{name}{C.R} ({C.Y}{pkg}{C.R})")
        e = input("Baixar qual? (Enter=cancelar): ").strip()
        if e.isdigit() and 1 <= int(e) <= len(res):
            pkg, name = res[int(e)-1]; baixar_apk(pkg, name)
        return
    print(f"{C.C}🔎 Buscando links...{C.R}")
    urls = search_file(q, ft or None)
    if not urls: print(f"{C.E}❌ Nenhum resultado encontrado.{C.R}"); return
    for i, u in enumerate(urls, 1): print(f"{C.C}{i:>2}{C.R}. {u[:80]}")
    e = input("Baixar qual? (Enter=cancelar): ").strip()
    if e.isdigit() and 1 <= int(e) <= len(urls): baixar(urls[int(e)-1])

if __name__ == "__main__":
    try: menu()
    except KeyboardInterrupt: print("\n⚠️ Cancelado.")
