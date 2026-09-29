# OpenCV

OpenCV lê JPEG em memória, redimensiona imagens grandes, converte BGR/HSV e desenha caixas faciais. É usado para reduzir dependências e manter o mesmo array na análise. Instale com `pip install opencv-python==4.10.0.84`; funções centrais: `imdecode`, `resize`, `cvtColor`, `CascadeClassifier`, `rectangle`. Exemplo: `cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)`. Limitação: Haar pode falhar com pose, iluminação e oclusão. Referência: https://docs.opencv.org/4.x/.
