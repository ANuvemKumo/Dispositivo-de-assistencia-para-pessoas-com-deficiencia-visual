# Síntese de voz com Kokoro

O backend usa Kokoro ONNX para gerar fala neural em português brasileiro. A voz padrão é `pf_dora`; outras vozes brasileiras incluídas no modelo são `pm_alex` e `pm_santa`. Selecione a voz do backend pela variável `KOKORO_VOICE`.

O Dockerfile inclui o modelo CPU quantizado e os arquivos de vozes na imagem, além de `espeak-ng` e Misaki para converter português em fonemas. O build precisa de acesso à internet para baixar os artefatos do modelo. O endpoint entrega WAV em 24 kHz.

O app também permite selecionar a voz instalada no Android. Essa opção é executada no próprio celular; a opção padrão do app envia o texto para `/api/speech`, servido pelo Kokoro no backend.

O modelo quantizado reduz o consumo em comparação com PyTorch, mas ainda usa memória durante a inferência. A instância gratuita do Render oferece 512 MB de RAM; como o backend também carrega OpenCV e reconhecimento facial, monitore o uso após o deploy e considere um plano com mais memória se o processo reiniciar ou o TTS retornar erro.
