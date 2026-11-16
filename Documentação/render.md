# Deploy do backend no Render e galeria facial no Cloudflare R2

## Render

O Blueprint `render.yaml` configura o backend como **Docker**, região **Virginia**, plano **Standard** (1 CPU / 2 GB) e disco persistente de 1 GB montado em `/var/data`. O Root Directory deve ficar vazio, usando a raiz do repositório: Dockerfile e arquivos de dependências estão nessa raiz. O `.dockerignore` exclui frontend, testes, firmware, documentação, fotos locais e arquivos `.env` do contexto da imagem.

O serviço exige as variáveis R2 antes do primeiro deploy porque `FACE_DATABASE_SOURCE=r2` carrega as referências durante a inicialização:

- `R2_ACCOUNT_ID`
- `R2_ACCESS_KEY_ID`
- `R2_SECRET_ACCESS_KEY`
- `R2_BUCKET=faces`
- `R2_FACES_PREFIX` é opcional; deixe vazio para pastas na raiz do bucket ou use `faces` se a estrutura estiver sob esse prefixo.

O backend precisa listar o bucket e ler objetos. A ferramenta local de upload também precisa de permissão para gravar objetos. O endpoint é derivado do Account ID; `R2_ENDPOINT_URL` é opcional.

## Fotos de referência

O bucket deve se chamar `faces`. Cada pasta representa uma pessoa, e seus arquivos devem conter imagens com um rosto por foto:

```text
data/faces/
├── pessoa1/
│   ├── frente.jpg
│   └── lado.jpg
└── pessoa2/
    └── frente.png
```

Para copiar o diretório local para o bucket, coloque as credenciais no `.env` local (o arquivo é ignorado pelo Git e pelo Docker) ou exporte-as no ambiente do terminal. Depois execute, na raiz do repositório:

```bash
python scripts/upload_faces_to_r2.py
```

O comando preserva os nomes das pastas como chaves (`pessoa1/frente.jpg`). Ele envia ou atualiza arquivos; não apaga objetos do bucket. Depois de adicionar ou atualizar fotos, execute o comando novamente e reinicie o serviço para que o backend recarregue a galeria.

No início, o backend copia do R2 para `/var/data/faces-r2-cache`, calcula os encodings e compara cada quadro recebido. O campo `face_database_loaded` em `/api/health` indica se essa inicialização deu certo. O nome da pasta é o nome retornado na identificação.

## Endereços do app e da câmera

O Blueprint publica somente o backend. Para executar o Flet em outro serviço Render, crie um Web Service Python apontando para a raiz do repositório, com build command `pip install -r requirements.txt` e start command `python frontend/image_analysis_test.py`. Configure `VISION_API_URL` com a URL HTTPS pública do backend, por exemplo `https://visao-ativa-backend.onrender.com`, e `START_LOCAL_API=0` para o app não iniciar uma API local concorrente. O app usa a variável `PORT` definida pelo Render. Se o Flet for executado localmente:

```bash
VISION_API_URL=https://SEU-SERVICO.onrender.com START_LOCAL_API=0 python frontend/image_analysis_test.py
```

No firmware, substitua `SEU-SERVICO` em `SERVER_URL` pela mesma URL, terminando em `/api/frame`.

Quadros e imagens processadas ficam no disco do Render em `/var/data/images` e seguem a limpeza configurada por `IMAGE_RETENTION_HOURS`; eles não são enviados ao bucket `faces`. SQLite e áudio também ficam em `/var/data`.

O modo padrão de imagens é local. Se no futuro quiser guardar quadros no R2, configure um bucket separado em `R2_IMAGE_BUCKET` e `IMAGE_STORAGE=r2`; o código não usa o bucket `faces` para quadros nem para a rotina de limpeza.

Para configurar o Wi-Fi pelo app, abra a página `/api/device/wifi-setup` pela URL HTTPS do backend em Chrome para Android. Ela usa Web Bluetooth para enviar SSID e senha à ESP32 próxima. O provisionamento BLE não usa nem depende do bucket R2.
