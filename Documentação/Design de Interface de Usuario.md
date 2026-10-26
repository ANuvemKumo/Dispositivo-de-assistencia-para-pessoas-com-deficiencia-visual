# Design de Interface de Usuario

## Direção visual

O protótipo de análise de imagem adota uma interface mobile de uma coluna, desenhada a partir da referência visual enviada. A navegação fica fixa na base e dá acesso às três telas centrais: **Início**, **Câmera** e **Ajustes**. Cartões claros, contornos marcados, cantos arredondados e sombras duras deslocadas dão à interface o caráter neo-brutalista da referência.

![Prancha mobile com Início, Câmera e Ajustes nos três temas](interface-mobile-neobrutalista.svg)

> A prancha é uma reconstrução vetorial da referência visual anexada à solicitação, preparada para manter a decisão de design junto à documentação do projeto.

## Temas

| Tema | Superfícies e painéis | Texto, contornos e abas | Ações e acentos |
| --- | --- | --- | --- |
| **Retro** | Branco `#FFFFFF` e lavanda clara `#F1ECFF` | Roxo `#2E2557`; abas `#3F3470` | Pêssego `#F7BE7C`; lilás `#A99CF0` e rosa `#F58FA0` |
| **P&B** | Branco `#FFFFFF` | Preto `#000000` | Preto com texto branco nas ações e seleções. Somente os quadrados de cores detectadas preservam suas cores; seus nomes recebem peso maior. |
| **Do Mar aos Céus** | Branco `#FFFFFF` e azul quase branco `#EAF3FF` | Azul-marinho `#0B2A5B`; abas e controle de velocidade `#123A8C` | Azul vivo `#5B9DFF`; azul claro `#A8CCFF` e ciano `#6FD6F0` |

As proporções orientadoras são 70% de superfícies claras, 20% de estrutura e texto escuros e 10% de cor de ação. No tema P&B, a hierarquia depende da inversão entre preto e branco, sem tons intermediários.

## Componentes e comportamento

- **Início:** marca, convite para descrever uma cena, ação para escolher imagem e cartões de análises recentes.
- **Câmera:** prévia da imagem processada, ação “Ouvir descrição”, cartão de identidade com amostras de cor quadradas em uma fileira e nomes ao lado. O texto extraído aparece em um cartão independente logo abaixo.
- **Ajustes:** velocidade de voz, tamanho do texto, alto contraste, vibração ao encontrar rosto, estado do banco facial e botão **Trocar tema**.
- **Navegação:** barra inferior persistente com indicação colorida da tela ativa.
- **Controles:** borda escura de 2 px, raio arredondado e sombra dura curta, mantendo a leitura e o contraste da referência.

O botão **Trocar tema** percorre Retro, P&B e Do Mar aos Céus. A análise e o envio de imagens continuam ligados ao pipeline existente.

## Adaptação de tela

O layout usa três faixas de largura: mobile abaixo de 600 px, tablet entre 600 e 999 px e desktop a partir de 1000 px. Texto, espaçamentos, cartões e amostras de cor crescem moderadamente nas telas maiores; em desktop, a interface fica centralizada com largura máxima para preservar a leitura. A barra de navegação permanece no rodapé da área do app. Em telas baixas ou estreitas, o conteúdo rola dentro da área central sem cobrir a navegação.

## Implementação

A interface está em [`frontend/image_analysis_test.py`](../frontend/image_analysis_test.py). A prancha incluída nesta documentação é [`interface-mobile-neobrutalista.svg`](interface-mobile-neobrutalista.svg).
