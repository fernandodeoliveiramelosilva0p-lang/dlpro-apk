[app]
title = Downloader PRO
package.name = downloaderpro
package.domain = com.fernandodev
version = 1.0
author = Fernando Dev
copyright = © 2024-2026 Fernando Dev. Todos os direitos reservados.
description = Downloader PRO v1.0 BETA — App mobile standalone para downloads.
icon.filename = %(source.dir)s/icon.png
source.dir = .
source.include_exts = py,png,txt,json
requirements = python3,kivy,requests,urllib3,chardet,idna,certifi,yt-dlp
orientation = portrait
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk_api = 24
android.archs = arm64-v8a
android.version_code = 1
android.skip_update = True
android.accept_sdk_license = True
android.build_tools_version = 35.0.0
[buildozer]
log_level = 2
