# CompilaTudo Projects

Plataforma de compilação em nuvem operada pelo navegador do Android e pelo GitHub Actions. Recebe um ZIP, identifica a tecnologia, prepara o ambiente, compila, coleta os arquivos gerados, verifica sua integridade e publica os artefatos para download.

## Estado atual

O CompilaTudo combina adaptadores nativos para stacks comuns com um adaptador universal configurável por manifesto e toolchains Docker. Isso amplia bastante a cobertura, mas não significa que todo projeto ou sistema operacional possa ser compilado em qualquer runner: licenças, SDKs, arquiteturas, drivers e sistemas hospedeiros específicos continuam sendo requisitos reais.

## Usar pelo celular

**Atenção: este repositório está público.** Enquanto permanecer público, qualquer pessoa poderá ver código, ZIPs, Releases, artefatos públicos e histórico. Não envie projetos privados, senhas, chaves, certificados ou keystores. Altere a visibilidade para Private nas configurações do GitHub antes de enviar código proprietário.

1. Abra o repositório no navegador do Android.
2. Entre em Releases e crie um novo Release.
3. Anexe um único ZIP do projeto ao Release e publique.
4. Abra Actions → CompilaTudo Multi-Stack → Run workflow.
5. Informe a tag do Release em release_tag e o nome exato do ZIP em archive_name.
6. Se o projeto estiver dentro de uma subpasta do ZIP, informe project_dir.
7. Escolha android_output: debug, release-apk, release-aab ou release-apk-and-aab (Gradle Android, React Native e Flutter).
8. Ao terminar, abra a execução e baixe o arquivo em Artifacts.

Também existe a entrada por um único ZIP na pasta incoming/ e por projeto já presente no repositório. Não use essas opções para código privado enquanto o repositório estiver público.

## Tecnologias com adaptadores nativos

| Tecnologia | Saída configurada |
|---|---|
| Android nativo (Gradle, Java/Kotlin) | APK debug; APK/AAB release |
| Flutter Android | APK debug; APK/AAB release |
| React Native Android | APK debug; APK/AAB release |
| Godot 4 Android | APK debug |
| Gradle genérico | JAR/WAR/ZIP |
| Maven | JAR/WAR/ZIP |
| Node.js | arquivos de dist/ ou build/ |
| Python | wheel/source archive ou ZIP do código-fonte |
| C/C++ com CMake | arquivos de build/ |
| Rust | binários de target/release/ |
| Go | executável em build/compilatudo |
| .NET 8 | DLL/EXE/NuGet package |
| Swift Package Manager em Linux | binários de .build/release/ |

Os projetos Android Gradle precisam incluir o Gradle Wrapper. Flutter precisa da plataforma Android gerada. Godot precisa de preset Android chamado Android e templates compatíveis com a versão configurada.

## Adaptador universal por manifesto

Para uma linguagem, engine, SDK ou compilador sem adaptador nativo, coloque um arquivo compilatudo.json na raiz do projeto. O detector encaminha o projeto ao adaptador customizado, que executa o comando de build e coleta os padrões de saída declarados.

Exemplo com uma toolchain Docker:

~~~json
{
  "version": 1,
  "name": "Meu projeto",
  "env": {
    "BUILD_MODE": "Release"
  },
  "build": {
    "container": {
      "image": "ubuntu:24.04",
      "platform": "linux/amd64",
      "shell": "bash"
    },
    "command": "mkdir -p dist && ./meu-compilador --release --output dist/"
  },
  "artifacts": [
    "dist/**"
  ]
}
~~~

Campos:
- version: versão do formato do manifesto; atualmente 1.
- build.command: comando executado na raiz do projeto.
- build.container.image: opcional; imagem Docker com compilador, SDK e dependências.
- build.container.platform: opcional; por exemplo linux/amd64 ou linux/arm64.
- build.container.shell: opcional; bash (padrão) ou sh.
- env: variáveis de ambiente textuais encaminhadas ao processo.
- artifacts: padrões relativos dos arquivos finais; padrões recursivos como dist/** são aceitos.

Sem build.container, o comando roda no runner Ubuntu 24.04. Com contêiner, o projeto é montado em /workspace e esse é o diretório de trabalho. Docker baixa a imagem quando necessário. O usuário escolhe uma imagem que contenha as ferramentas adequadas; o CompilaTudo não instala automaticamente todos os SDKs do mundo.

O adaptador customizado executa comandos arbitrários do projeto. Use somente ZIPs confiáveis. Não inclua segredos no manifesto, no ZIP ou no repositório. Os nomes de variáveis de ambiente são validados e o coletor rejeita symlinks e caminhos de artefatos que escapem da pasta do projeto.

## Apple platforms (Xcode)

O workflow CompilaTudo Apple Platforms roda em macOS 15. Envie o ZIP como asset de um GitHub Release e execute Actions → CompilaTudo Apple Platforms → Run workflow. Informe a tag, o nome do ZIP, o scheme e escolha iOS Simulator ou macOS. O resultado é um ZIP contendo o .app sem assinatura. iOS Simulator não é instalável em iPhone físico; distribuição em dispositivo/loja exige assinatura, provisioning profile e credenciais Apple.

## Plataformas e limitações

- O runner principal é Ubuntu 24.04. Toolchains Linux podem ser adicionadas por imagens Docker.
- Swift Package Manager foi testado em Linux; isso não equivale a compilar apps iOS.
- Xcode/iOS Simulator e macOS têm um workflow separado em runner macOS. Ele gera um ZIP do .app sem assinatura; não gera IPA de distribuição. A execução exige um Release ZIP e o scheme Xcode correto. Ainda não foi validada com um projeto Apple real.
- Unity é identificado, mas exige licença e configuração específicas; o adaptador nativo Unity ainda não está habilitado.
- Unreal Engine, drivers/hardware especiais e builds nativos que exigem host Windows precisam de pipelines dedicados; Windows runner ainda não está habilitado.
- Android Gradle, React Native e Flutter permitem escolher APK debug, APK release, AAB release ou ambos. Para fornecer uma keystore com segurança, cadastre no GitHub Actions os secrets `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` e `ANDROID_KEY_PASSWORD`. O workflow valida a keystore e disponibiliza os caminhos/valores como variáveis de ambiente para o Gradle. O projeto ainda precisa configurar seu bloco `signingConfigs.release` para ler `ANDROID_KEYSTORE_PATH`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` e `ANDROID_KEY_PASSWORD`. Sem secrets ou configuração de assinatura, o Release pode sair sem assinatura; não publique na Play Store até validar a assinatura. Nunca comite keystores ou senhas. Godot permanece em APK debug nesta versão.
- Exemplo de configuração Groovy para `android/app/build.gradle` (mescle com os blocos existentes; não duplique `android`):

~~~groovy
def uploadKeystore = System.getenv("ANDROID_KEYSTORE_PATH")
android {
    signingConfigs {
        release {
            if (uploadKeystore) {
                storeFile file(uploadKeystore)
                storePassword System.getenv("ANDROID_KEYSTORE_PASSWORD")
                keyAlias System.getenv("ANDROID_KEY_ALIAS")
                keyPassword System.getenv("ANDROID_KEY_PASSWORD")
            }
        }
    }
    buildTypes {
        release {
            if (uploadKeystore) signingConfig signingConfigs.release
        }
    }
}
~~~

- A infraestrutura não cria nem armazena keystores, senhas, certificados ou perfis Apple. Esses segredos precisam ser configurados pelo proprietário no GitHub e consumidos por um fluxo de assinatura dedicado. Nunca os coloque no ZIP, no manifesto ou no código.

## Integridade e segurança

- CodeQL analisa os scripts Python e os workflows GitHub Actions automaticamente e semanalmente.
- Dependabot verifica atualizações semanais das Actions utilizadas.
- Extração ZIP valida caminhos, links simbólicos, duplicatas, arquivos protegidos e limites de tamanho.
- APK/AAB são verificados como arquivos ZIP e precisam conter os manifestos Android esperados.
- Cada execução gera build-manifest.json com tamanho e SHA-256 dos artefatos.
- O runner GitHub-hosted é efêmero e o workflow usa permissão contents: read.
- Os artefatos do fluxo principal ficam disponíveis por 14 dias.
- A verificação estrutural não substitui instalar e testar o aplicativo em um dispositivo real.

## Validação automatizada

Projetos sintéticos foram usados para testar os caminhos de build. Os resultados não garantem que projetos de terceiros compilem sem ajustes.

- Android Gradle, Flutter e React Native: [teste de APK debug, APK Release e AAB Release](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/50148246565). Os artefatos foram inspecionados e contêm os três formatos para cada stack.
- Godot 4 Android: [teste de exportação APK debug](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/50148246565).
- Godot com template Gradle personalizado: [teste Gradle Android](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49936959793).
- Node.js, Python, CMake, Rust, Go, .NET, Maven e Gradle: [teste de oito stacks](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49936952754).
- Adaptador customizado em runner Ubuntu e Docker, incluindo build, coleta recursiva, verificação e upload: [teste host/Docker](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49937096888).
- Testes automatizados de detecção, manifesto, coleta, integridade e segurança (27 testes): [testes de infraestrutura](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/50148478203).
- CodeQL para Python e GitHub Actions: [análise estática de segurança](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/50148571315).
- Swift Package Manager: [teste de compilação Linux](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49936819616).

O fluxo de ZIP por incoming/ também foi testado ponta a ponta: [teste de recebimento ZIP](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49923847667). O download de ZIP anexado a um Release está configurado, mas ainda depende de um Release real com asset para validação ponta a ponta.

## Diagnóstico

Se uma compilação falhar, abra Actions, selecione a execução, abra o job e consulte o primeiro passo com erro. Se o ZIP contiver mais de um projeto, informe project_dir para selecionar a pasta correta.
