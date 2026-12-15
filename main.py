# -*- coding: utf-8 -*-
"""
Downloader PRO v1.0 BETA — App standalone (sem Termux)
© 2024-2026 Fernando Dev. Todos os direitos reservados.
"""
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import platform, get_color_from_hex
from kivy.metrics import dp, sp
import threading, subprocess, sys, os
from pathlib import Path

Window.clearcolor = get_color_from_hex("#0D1117")

APP_NOME = "Downloader PRO"
APP_VER = "1.0 BETA"
AUTOR = "Fernando Dev"
COPY = "© 2024-2026 Fernando Dev"

# Local de download acessível no Android
if platform == "android":
    from android.storage import primary_external_storage_path
    BASE = Path(primary_external_storage_path()) / "Download" / "DownloaderPRO"
else:
    BASE = Path.home() / "DownloaderPRO"
BASE.mkdir(parents=True, exist_ok=True)

# Importa o motor (downloader.py) — chamaremos suas funções direto
sys.path.insert(0, str(Path(__file__).parent))
import downloader as D
D.BASE = BASE
D.DL = BASE / "downloads"
D.HIST = BASE / "historico.txt"
D.init_dirs()

class Tela(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", padding=dp(10), spacing=dp(8), **kw)

        # Cabeçalho
        self.add_widget(Label(
            text=f"[b]{APP_NOME}[/b]  [color=#FFB300]{APP_VER}[/color]",
            markup=True, font_size=sp(20), color=get_color_from_hex("#00E5FF"),
            size_hint_y=None, height=dp(40)))

        self.add_widget(Label(
            text="⚠️ VERSÃO BETA — App em desenvolvimento",
            font_size=sp(12), color=get_color_from_hex("#FFB300"),
            size_hint_y=None, height=dp(24)))

        # URL
        self.url = TextInput(hint_text="Cole a URL aqui",
                             multiline=False, size_hint_y=None, height=dp(48),
                             background_color=get_color_from_hex("#21262D"),
                             foreground_color=(1,1,1,1))
        self.add_widget(self.url)

        # Botões
        for txt, fn in [
            ("🔗 Baixar URL geral",   lambda: self.baixar("url")),
            ("🎵 Música MP3",         lambda: self.baixar("musica")),
            ("🎬 Vídeo MP4",          lambda: self.baixar("video")),
            ("🎼 Playlist Música",    lambda: self.baixar("play_mus")),
            ("🎞️ Playlist Vídeo",     lambda: self.baixar("play_vid")),
            ("☁️ MEGA",               lambda: self.baixar("mega")),
            ("🔥 MediaFire",          lambda: self.baixar("mediafire")),
            ("📊 Ver Downloads",      self.ver_downloads),
            ("📜 Histórico",          self.ver_historico),
            ("ℹ️ Sobre o App",        self.sobre),
        ]:
            b = Button(text=txt, size_hint_y=None, height=dp(46),
                       background_color=get_color_from_hex("#21262D"),
                       color=(1,1,1,1))
            b.bind(on_release=lambda x, f=fn: f())
            self.add_widget(b)

        # Saída
        self.scroll = ScrollView()
        self.out = Label(text="Pronto.", halign="left", valign="top",
                         size_hint_y=None, font_size=sp(11),
                         color=get_color_from_hex("#E6EDF3"))
        self.out.bind(texture_size=self.out.setter("size"))
        self.scroll.add_widget(self.out)
        self.add_widget(self.scroll)

        # Rodapé
        self.add_widget(Label(
            text=f"{COPY} • Todos os direitos reservados",
            font_size=sp(10), color=get_color_from_hex("#8B949E"),
            size_hint_y=None, height=dp(22)))

    def log(self, txt):
        Clock.schedule_once(lambda dt: setattr(self.out, "text", txt), 0)

    def baixar(self, tipo):
        u = self.url.text.strip()
        if not u:
            self.log("⚠️ Cole uma URL primeiro.")
            return
        self.log(f"⏳ Baixando ({tipo})...\n{u}")
        def go():
            try:
                if tipo == "musica":
                    ok = D.baixar(u, forcar="musicas", midia="audio")
                elif tipo == "video":
                    ok = D.baixar(u, forcar="videos", midia="video")
                elif tipo == "mega":
                    ok = D.baixar_mega(u)
                elif tipo == "mediafire":
                    ok = D.baixar_mediafire(u)
                elif tipo == "play_mus":
                    ok = D.dl_yt(u, "audio_pl")
                elif tipo == "play_vid":
                    ok = D.dl_yt(u, "video_pl")
                else:
                    ok = D.baixar(u)
                self.log("✅ Concluído!" if ok else "❌ Falhou.")
            except Exception as e:
                self.log(f"❌ Erro: {e}")
        threading.Thread(target=go, daemon=True).start()

    def ver_downloads(self):
        self.log(f"📂 Pasta: {BASE}\n" + "\n".join(
            str(p.relative_to(BASE)) for p in BASE.rglob("*") if p.is_file()
        ) or "(vazio)")

    def ver_historico(self):
        self.log(D.HIST.read_text(errors="ignore")[-2000:] if D.HIST.exists() else "(vazio)")

    def sobre(self):
        Popup(title="ℹ️ Sobre",
              content=Label(text=(
                  f"{APP_NOME} {APP_VER}\n\n"
                  "⚠️ VERSÃO BETA — App em desenvolvimento.\n\n"
                  f"Desenvolvido por: {AUTOR}\nAno: 2024-2026\n\n"
                  f"{COPY}\nTodos os direitos reservados.\n\n"
                  "Proibida a reprodução sem autorização do autor."),
                  halign="center"),
              size_hint=(0.9, 0.7)).open()

class DownloaderApp(App):
    title = f"{APP_NOME} {APP_VER}"
    def build(self):
        return Tela()

if __name__ == "__main__":
    DownloaderApp().run()
