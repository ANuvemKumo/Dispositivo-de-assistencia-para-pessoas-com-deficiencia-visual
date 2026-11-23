# Síntese de voz

O backend usa eSpeak NG com a voz `pt-br` para sintetizar fala localmente no Render. A ferramenta gera WAV, que o `lame` converte para MP3 para reprodução no app. Essa implementação não depende de WebSocket nem de um provedor externo e continua funcionando quando o Render não consegue acessar o Edge-TTS.

No Docker, `espeak-ng` e `lame` são instalados pela imagem do backend. Fora do Docker, instale esses dois programas no sistema. A voz pode ser ajustada pela variável `ESPEAK_VOICE`; o padrão é `pt-br`. A síntese é mais robótica que serviços neurais, mas evita o erro HTTP 403 do serviço Edge-TTS.

O Android ainda pode usar a voz do sistema como alternativa quando o backend não responde. O manifesto do APK consulta o serviço TTS do Android.
