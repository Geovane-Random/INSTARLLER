# Instarller 📥

O **Instarller** é uma ferramenta gráfica e CLI para Linux que facilita a instalação, o gerenciamento e a desinstalação de programas distribuídos em pacotes compactados (`.tar`, `.tar.gz`, `.tar.xz`, `.tar.bz2`, `.tgz`). 

Ele detecta automaticamente a sua distribuição Linux e o ambiente de desktop (DE), extrai os arquivos nos diretórios corretos, compila códigos-fonte, executa scripts de instalação e cria atalhos no menu do sistema de forma totalmente integrada.

---

## 🚀 Funcionalidades Principais

- **Instalação Binária Inteligente**: Extrai arquivos compactados, move-os para pastas dedicadas (`~/.local/share` para usuários ou `/opt` para o sistema) e cria links no `PATH`.
- **Compilação de Fontes**: Automatiza compilações baseadas em `Makefile`, `configure` ou `CMake` transmitindo logs em tempo real.
- **Suporte a Scripts Instaladores (`.sh`)**: Identifica e executa instaladores comuns como `install.sh`, `setup.sh` ou `installer.sh` diretamente no diretório do aplicativo.
- **Gerenciador de Aplicativos**: Permite visualizar aplicativos instalados, alterar ícones, fazer varreduras automáticas de ícones e desinstalar pacotes limpando todo o sistema.
- **Interface Premium**: Construída em PyQt5 com um design moderno e elegante em tom escuro (Dark Mode).

---

## 🛠️ Como Empacotar e Instalar o Instarller

Você pode gerar o pacote Debian (`.deb`) usando o script de automação incluído.
O versionador automático tenta extrair a versão do Git e, se não houver tags, usa `1.0.0`.

```bash
make deb
```

Ou, se preferir passar uma versão explícita:

```bash
VERSION=1.0.1 ./build_deb.sh
```

Para instalar o pacote `.deb` gerado:

```bash
sudo apt install ./instarller_1.0.0_all.deb
```

---

## ⚙️ Fluxos e Processos do Sistema

### 1. Detecção (`detector.py`)
- **Distribuição**: Lê `/etc/os-release` para identificar famílias de pacotes (Debian/Ubuntu, Fedora/RHEL, Arch Linux) para saber quais gerenciadores utilizar.
- **Ambiente de Desktop**: Identifica o ambiente atual (GNOME, KDE Plasma, XFCE, Cinnamon) e determina o comando ideal de atualização de atalhos (ex: `kbuildsycoca6` para KDE ou `update-desktop-database` para GNOME).

### 2. Análise do Tarball e Repositório de Conhecimento (`knowledge_base.py`)
- Abre o arquivo em modo leitura para varrer sua árvore interna.
- Identifica se o pacote é **Binário** (executáveis pré-compilados), **Fonte** (contém `Makefile`/`CMakeLists.txt`) ou **Script** (contém scripts de instalação `.sh` como `install.sh`).
- **Motor de Assinaturas e Ecossistemas (`KnowledgeBase`)**:
  - **Electron / Chromium (ex: Antigravity IDE, VS Code, Slack)**:
    - Filtra utilitários internos que não devem ser o executável principal (`chrome-sandbox`, `chrome_crashpad_handler`).
    - Lê arquivos `app.asar` nativamente em Python para extrair o nome real do aplicativo, categoria e o ícone embutido mesmo quando não há arquivos PNG/SVG soltos na raiz.
    - Configura permissões de isolamento (`chmod 4755` no `chrome-sandbox` em instalações de sistema).
    - Detecta scripts de linha de comando auxiliares em `bin/` (como `bin/antigravity` ou `bin/code`) e cria links automáticos no `PATH` (`~/.local/bin` ou `/usr/local/bin`).
    - Configura `StartupWMClass` e `Path` no arquivo `.desktop` para garantir agrupamento correto nos docks do GNOME/KDE.
  - **JetBrains / JVM**: Lê `product-info.json`, identifica o script de lançamento em `bin/` e ícone SVG.
  - **Jogos Nativos (Godot / Unity)**: Garante que o diretório de trabalho `Path` seja gravado no `.desktop` para permitir carregamento de assets (`.pck`, `_Data`).
  - **Python / PyInstaller**: Oculta binários internos da pasta `_internal/`.
  - **Flutter Desktop**: Identifica aplicativos compilados com o framework Flutter.

### 3. Desinstalação e Limpeza (`installer_engine.py`)
- Ao solicitar a desinstalação, o motor analisa o atalho `.desktop` do aplicativo para descobrir os caminhos de execução.
- Remove a pasta de instalação correspondente sob `/opt` ou `~/.local/share`.
- Remove o link simbólico/wrapper sob `/usr/local/bin` ou `~/.local/bin`.
- Exclui o arquivo `.desktop` correspondente e atualiza os menus do sistema para refletir a remoção imediatamente.

---

## 🖥️ Captura de Processos e Logs em Tempo Real

Um dos aspectos mais importantes do Instarller é como ele gerencia e captura a execução de subprocessos do Linux para manter o usuário informado sem congelar a interface gráfica.

### Como Funciona a Execução Assíncrona

A interface gráfica do PyQt5 roda em uma thread principal (Main Thread). Se executássemos processos demorados de compilação ou extração diretamente nela, a janela ficaria congelada (travada) e pararia de responder. 

Para resolver isso, o Instarller utiliza uma arquitetura baseada em **QThread** e comunicação por **Sinais (Signals)**:

```mermaid
sequenceDiagram
    participant UI as Interface PyQt5 (Main Thread)
    participant Worker as InstallWorker (Background Thread)
    participant Proc as Subprocess (Processo de Instalação)
    
    UI->>Worker: start()
    Worker->>Proc: subprocess.Popen(cmd)
    loop Leitura de Logs
        Proc-->>Worker: Escreve no stdout (linha por linha)
        Worker->>UI: Emitir sinal log(str) ou progress(int)
        UI->>UI: Atualiza logs e barra de progresso
    end
    Proc-->>Worker: Retorna código de saída (Exit Code)
    Worker->>UI: Emitir sinal finished(success, error_msg)
```

### Detalhes Técnicos de Implementação

1. **Abertura do Processo**:
   O motor Python executa o comando secundário utilizando `subprocess.Popen` com os seguintes parâmetros fundamentais:
   - `stdout=subprocess.PIPE` e `stderr=subprocess.STDOUT`: Redirecionam a saída padrão e de erro para o mesmo canal de comunicação.
   - `text=True`: Garante que a saída venha formatada como string de texto em vez de bytes binários crus.
   - `bufsize=1` (ou leitura em stream): Habilita o buffer de linha por linha para que as mensagens apareçam instantaneamente conforme são impressas.

2. **Leitura e Transmissão em Tempo Real**:
   O `InstallWorker` executa um loop contínuo lendo as linhas produzidas pelo subprocesso:
   ```python
   while True:
       line = self.process.stdout.readline()
       if not line and self.process.poll() is not None:
           break
       if line:
           clean_line = line.strip()
           # Processamento e parsing de prefixos de controle
   ```

3. **Parsing de Mensagens de Controle**:
   A comunicação entre o script de motor CLI (`installer_engine.py`) e a GUI (`ui.py`) é padronizada usando prefixos:
   - **`PROGRESS:XX`**: Quando o motor CLI emite uma mensagem começando com `PROGRESS:`, o worker extrai o número `XX` e emite o sinal `progress(int)`, atualizando a barra de progresso da tela gráfica.
   - **`LOG:Mensagem`**: Quando a linha começa com `LOG:`, o worker extrai a mensagem e emite o sinal `log(str)`, que é anexado ao console virtual verde da interface gráfica.
   - Linhas gerais de logs de compilação (ex: saída do `make`) são encaminhadas diretamente para a tela de log para dar transparência ao usuário.

4. **Escala de Privilégios com `pkexec`**:
   Quando a instalação ou desinstalação é solicitada para todo o sistema (pasta `/opt` e `/usr/share`), o Instarller prefixa a chamada do motor Python com `pkexec` (PolicyKit Exec). O PolicyKit cria uma caixa de diálogo segura do sistema solicitando a senha de administrador. Uma vez autenticado, a saída do motor sob root é capturada e redirecionada da mesma forma para a interface do usuário comum.
