# Audio Switch — Moto G24

App Android nativo em Kotlin, Android 8.0+; alvo inicial Moto G24 com Android 14.

- Detecta fones com fio P2 e headsets USB.
- Atualiza a interface ao conectar ou remover o fone.
- Solicita rota de alto-falante/fone para comunicação via API pública quando elegível.
- Testa a saída selecionada com um tom de áudio.
- Abre o seletor oficial de saída de mídia do Android 14+ via `MediaRouter2.showSystemOutputSwitcher()`; esse é o caminho para o seletor do sistema, sujeito ao que a ROM Motorola disponibilizar.\n- Abre as configurações de som do Android como alternativa.

## Limitação técnica
Apps comuns não podem impor a rota global de mídia de outros aplicativos. setCommunicationDevice controla a rota de comunicação do próprio app; AudioTrack.setPreferredDevice afeta somente a faixa de áudio criada pelo próprio app. Esta versão não promete alternar globalmente YouTube, TikTok, WhatsApp ou outros apps. Isso exige privilégios de sistema/root ou suporte do próprio sistema.

## Compilar
No diretório deste projeto: gradle assembleDebug. APK em app/build/outputs/apk/debug/app-debug.apk.
