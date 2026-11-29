# Buildozer

Buildozer empacota aplicações Kivy em Android. O `buildozer.spec` incluído é uma referência de empacotamento Kivy e não converte automaticamente o cliente Flet: valide/ajuste a ferramenta conforme o alvo Flet antes de compilar. Em Linux/WSL instale Java, SDK/NDK, dependências de compilação e Buildozer 1.5; execute `buildozer android debug`, APK em `bin/`. O backend OpenCV/Tesseract/SQLite/Edge-TTS fica no servidor; eSpeak NG fornece fallback local. O telefone acessa por HTTP.
