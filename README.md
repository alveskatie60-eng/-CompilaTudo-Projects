# CompilaTudo Projects

Infraestrutura de compilação em nuvem controlada pelo celular.

## Como funciona
1. Coloque o código-fonte do projeto neste repositório (ou envie-o por um fluxo privado de ingestão que será adicionado depois).
2. Abra **Actions → CompilaTudo Multi-Stack → Run workflow**.
3. Aguarde a execução e baixe os artefatos na página da execução.

## Detecção inicial
O workflow identifica projetos por arquivos característicos:
- Android/Java/Kotlin: `gradlew`, `settings.gradle*` ou `build.gradle*`
- Flutter: `pubspec.yaml`
- Godot: `project.godot` (requer preset de exportação Android chamado `Android`)
- Node/React/React Native: `package.json`
- Python: `pyproject.toml` ou `requirements.txt`
- C/C++: `CMakeLists.txt`
- Rust: `Cargo.toml`

## Limitações importantes
- Unity exige licença e credenciais apropriadas; não coloque licenças ou tokens no código. A integração será configurada separadamente.
- React Native precisa de configuração Android/Gradle válida para gerar APK.
- Python, Node, C/C++ e Rust geram artefatos próprios do projeto; não são automaticamente APKs.
- Godot exige templates de exportação e um preset Android válido.
- Projetos enviados são código não confiável. Não execute projetos de terceiros sem revisão.

## Segurança
Este repositório está **público neste momento**, conforme solicitado. Não envie aqui código proprietário, chaves, senhas, keystores, certificados ou dados pessoais. Quando a configuração terminar, altere a visibilidade para **Private** e revise os segredos do GitHub.

## Custos e limites
GitHub Actions usa minutos e armazenamento conforme o plano e a visibilidade do repositório. Builds grandes podem exceder os limites gratuitos.
