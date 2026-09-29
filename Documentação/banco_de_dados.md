# Banco de dados

`data/database/vision_assistive.db`, tabela `analyses`: timestamp, contagens, texto, cores, caminhos e duração. `backend.database.database` inicializa, insere e consulta. Arquivos de imagem têm nomes aleatórios e retenção configurável (`IMAGE_RETENTION_HOURS`); imagens antigas são removidas ao iniciar o backend. Remoção de imagens antigas pode deixar caminhos históricos sem arquivo.
