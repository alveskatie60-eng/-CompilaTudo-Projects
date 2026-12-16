# CompilaTudo Projects

Infraestrutura de compilação em nuvem, operada pelo navegador do Android e pelo GitHub Actions.

## Estado e objetivo

O workflow reconhece e compila projetos que se enquadrem nas tecnologias suportadas abaixo. Não é um compilador universal para toda linguagem ou engine: cada stack possui requisitos próprios.

## Como enviar um projeto ZIP pelo celular

**Proteja primeiro o código-fonte.** Este repositório está público até a conclusão da configuração. Enquanto estiver público, qualquer pessoa poderá ver arquivos, ZIPs, releases e o histórico. Não envie projetos privados, chaves, senhas, certificados ou keystores até alterar a visibilidade do repositório para **Private**.

Depois de tornar o repositório privado:

1. Abra a página do repositório no navegador do Android.
2. Entre em **Releases** e escolha **Create a new release**.
3. Crie uma tag, por exemplo `upload-entrevidas-01`.
4. Em **Attach binaries**, selecione o ZIP do projeto no armazenamento do celular. Use um único ZIP por release e publique o release.
5. Abra **Actions** → **CompilaTudo Multi-Stack** → **Run workflow**.
6. Informe a tag criada em `release_tag` e o nome exato do arquivo em `archive_name` (por exemplo `ENTREVIDAS.zip`). Se o projeto estiver dentro de uma subpasta do ZIP, informe-a em `project_dir`.
7. Ao terminar, abra a execução e baixe o artefato na seção **Artifacts**.

Também é possível compilar um projeto já presente na raiz do repositório ou deixar um único ZIP em `incoming/` e enviar o commit. Não use esse método enquanto o repositório estiver público para código proprietário.

## Adaptador universal por manifesto

Para linguagens, compiladores, SDKs ou engines ainda não incluídos como integração nativa, adicione um arquivo `compilatudo.json` na raiz do projeto. Isso habilita o adaptador customizável sem alterar o workflow central.

Exemplo:

```json
{
  "version": 1,
  "name": "Meu projeto",
  "env": {
    "BUILD_MODE": "Release"
  },
  "build": {
    "command": "mkdir -p dist && ./meu-compilador --release --output dist/"
  },
  "artifacts": [
    "dist/**"
  ]
}
```

- `build.command` é executado com Bash dentro da pasta do projeto.
- `env` define variáveis de ambiente opcionais (texto).
- `artifacts` lista padrões relativos que serão recolhidos e enviados.
- O comando pode instalar/acionar ferramentas disponíveis no runner, baixar toolchains ou chamar scripts do projeto.
- O manifesto não instala automaticamente qualquer SDK: cada projeto deve preparar suas dependências no comando ou usar um runner/contêiner compatível.
- O comando executa código arbitrário. Use somente ZIPs e manifestos confiáveis; não coloque segredos no manifesto nem no repositório.

Esse adaptador é extensível, não uma promessa de que toda plataforma ou ferramenta esteja pré-instalada. Builds que exigem macOS/Xcode, licenças comerciais, hardware especial ou runners específicos continuam dependendo desses ambientes.

## Tecnologias configuradas

| Tecnologia | Saída esperada |
|---|---|
| Android nativo (Gradle, Java/Kotlin; inclui `gradlew`) | APK de depuração |
| React Native com pasta Android | APK de depuração |
| Flutter com plataforma Android | APK de depuração |
| Godot 4 com preset Android | APK de depuração |
| Gradle genérico | JAR/WAR/ZIP |
| Maven | JAR/WAR |
| Node.js | arquivos de `dist/` ou `build/` |
| Python com pyproject.toml/setup.py | wheel e/ou source archive |
| Python com requirements.txt sem metadados de pacote | ZIP do código-fonte, com dependências declaradas preservadas |
| C/C++ com CMake | arquivos de `build/` |
| Rust | binários de `target/release/` |
| Go (módulo com `main.go` na raiz) | executável em `build/compilatudo` |\n| Swift Package Manager | binários de `.build/release/` |
| .NET | DLL/EXE/NuGet package |\n| Qualquer stack com manifesto customizado | artefatos definidos pelo projeto |\n| Qualquer stack com manifesto `compilatudo.json` | artefatos definidos pelo projeto |

Projetos Python sem metadados de empacotamento recebem um ZIP do código-fonte em vez de uma wheel; isso preserva os arquivos e requirements.txt, mas não transforma automaticamente um script em APK ou executável nativo.

Unity é identificado, mas não compilado: exige licença e setup específicos. Unreal Engine, Xcode/iOS, projetos sem pipeline de build e stacks não listadas ainda precisam de workflows próprios.

## Godot

- A preparação ativa `textures/vram_compression/import_etc2_astc=true` em `project.godot`, necessário para exportação Android. A alteração ocorre somente na cópia temporária do runner; o ZIP original não é modificado.
- Requer Godot 4 e preset Android com o nome exato `Android` no arquivo `export_presets.cfg`.
- O campo `godot_version` deve corresponder à versão usada no editor do projeto.
- O workflow usa os templates de exportação fornecidos para a versão configurada. Se o preset ativar `gradle_build/use_gradle_build=true`, o workflow instala o NDK e o CMake necessários e instala o template Android Gradle durante a exportação.
- Projetos Godot C#/.NET não estão habilitados nesta configuração.

## Requisitos de projetos Gradle

Projetos Android e Gradle precisam incluir o Gradle Wrapper (`gradlew`, `gradlew.bat` e a pasta `gradle/wrapper/`). A infraestrutura não baixa nem inventa um wrapper para o projeto.

## Assinatura e publicação

Os APKs gerados por Android nativo, Flutter, React Native e Godot são builds de depuração. Para publicar na Google Play ou distribuir uma versão assinada, será necessário configurar um keystore e credenciais como GitHub Actions Secrets, sem colocar esses arquivos no repositório. AAB de produção não está habilitado por padrão.

Cada execução também valida a estrutura ZIP dos APKs/AABs e inclui `build-manifest.json` com tamanho e SHA-256 de cada artefato. A validação estrutural detecta arquivos truncados ou sem manifesto Android, mas não substitui instalação e teste funcional do aplicativo em um dispositivo.

## Segurança

- ZIPs são extraídos com validação contra caminhos fora da pasta, links simbólicos, arquivos duplicados e limites de tamanho.
- Cada execução usa runner GitHub-hosted efêmero e o token do workflow tem apenas `contents: read`.
- Código-fonte pode executar scripts durante a compilação. Execute apenas projetos que você controla ou revisou.
- Não há segredos de assinatura configurados nesta infraestrutura.
- Artefatos ficam disponíveis por 14 dias após a execução.

## Diagnóstico

Se o workflow falhar, abra a execução em **Actions**, selecione o job **Detect and build project** e consulte o primeiro passo com erro. A detecção automática falha quando encontra vários projetos no mesmo ZIP; nesse caso, informe `project_dir` no disparo manual.

## Validação automatizada

Em 16/12/2026, projetos mínimos de demonstração foram compilados pelo fluxo de preparação, build, coleta, verificação e upload:

- **Android nativo/Gradle:** APK debug gerado e validado. [Execução](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49916873438)
- **Flutter, React Native e Godot 4.4.1:** APKs debug gerados, coletados, validados estruturalmente e enviados como artefatos. [Execução completa](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49922852205). O modo Godot com template Gradle personalizado também foi aprovado. [Teste Gradle](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49924020681)
- **Node.js, Python, C/C++ (CMake), Rust, Go, .NET 8, Maven e Gradle:** build, coleta, manifesto SHA-256 e upload aprovados. [Execução](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49924732584)

Os APKs dos testes Android ficam disponíveis como artefatos do GitHub Actions por 7 dias. Esses testes usam projetos sintéticos e confirmam a infraestrutura e os caminhos de compilação de referência; não garantem que qualquer projeto de terceiros compile sem ajustes. Dependências, plugins, versões de SDK, configurações e recursos nativos variam por projeto.

O recebimento de ZIP por `incoming/` foi testado ponta a ponta, incluindo extração, detecção, build e verificação do pacote. [Execução](https://github.com/alveskatie60-eng/-CompilaTudo-Projects/actions/runs/49923847667). O download automático via GitHub Release está configurado, mas ainda depende de um Release real com o asset ZIP anexado para validação ponta a ponta. Unity não está habilitado nesta versão; Unreal, iOS/Xcode e stacks não listadas exigem pipelines próprios.
