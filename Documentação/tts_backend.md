# Síntese de voz do backend

O endpoint `POST /api/speech` tenta primeiro o Edge-TTS, que gera áudio neural
em MP3 sem carregar um modelo de voz no Render. A voz padrão é
`pt-BR-FranciscaNeural`; altere-a com a variável `EDGE_TTS_VOICE`. A velocidade
selecionada no app é encaminhada ao serviço.

Edge-TTS é um serviço online. Se houver falha de rede, bloqueio ou resposta
403, o backend registra a falha e sintetiza localmente com eSpeak NG em WAV. O
Docker instala eSpeak NG para esse fallback. Portanto, a leitura continua
disponível mesmo se Edge-TTS estiver temporariamente indisponível, embora a voz
local soe mais sintética.

O app também permite selecionar a voz do sistema Android. Essa opção fala
diretamente no celular e não usa o endpoint de voz do backend. O aparelho
precisa ter uma voz Português (Brasil) instalada.
