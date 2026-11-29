# Docker

O container executa o backend FastAPI em Python 3.11. As dependências do OpenCV e o Tesseract com idiomas português e inglês são instalados na imagem. Docker precisa estar instalado e iniciado no computador.

Na raiz do repositório, crie a imagem:

```bash
docker build -t visao-ativa .
```

Inicie o serviço e mantenha os arquivos de imagens, áudio e banco no diretório `data/` do projeto:

```bash
docker run --rm --name visao-ativa -p 8000:8000 -v "$(pwd)/data:/app/data" visao-ativa
```

No PowerShell, use o caminho atual desta forma:

```powershell
docker run --rm --name visao-ativa -p 8000:8000 -v "${PWD}/data:/app/data" visao-ativa
```

A API e a documentação ficam disponíveis em `http://localhost:8000` e `http://localhost:8000/docs`. Para interromper, pressione `Ctrl+C`. O volume mantém o histórico SQLite e os arquivos fora do ciclo de vida do container. A voz principal usa Edge-TTS online (`pt-BR-FranciscaNeural`); defina `-e EDGE_TTS_VOICE=pt-BR-AntonioNeural` para selecionar a voz masculina. Se Edge-TTS falhar, o backend usa eSpeak NG localmente.

O comando padrão do container inicia apenas o backend. Para o modo de câmera usado pelo teste Flet, construa a imagem com a dependência facial opcional e siga o comando de [execução da câmera ESP32 no Docker](teste_interface_imagens.md); esse comando inicia o backend e a interface no mesmo container e publica as portas 8000 e 8550. Em um telefone Android, `localhost` aponta para o próprio telefone; use o IP do computador na rede local. Não exponha a porta diretamente à internet.
