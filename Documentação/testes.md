# Testes e execução sem ESP32

Para testar sem placa, execute backend e frontend e use “Enviar imagem”, ou faça `curl -F "file=@imagem.jpg" http://localhost:8000/api/analyze`. Coloque imagens de teste em `data/images/test/`. A pasta tests pode receber testes pytest; nesta primeira versão não há suíte automatizada incluída.
