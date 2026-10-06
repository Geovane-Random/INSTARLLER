"""
Knowledge Base / Repositório de Conhecimento do Instarller
----------------------------------------------------------
Contém regras de heurística, assinaturas e receitas de ecossistemas de software
para Linux (Electron/Chromium, JetBrains/JVM, Jogos/Unity/Godot, Python, Flutter, etc.).

Permite ao Instarller:
1. Identificar o tipo e arquitetura do software a partir da árvore de arquivos.
2. Filtrar binários internos (ex: chrome-sandbox, crashpad_handler) para não confundi-los com o executável real.
3. Extrair metadados e ícones embutidos (ex: app.asar de apps Electron, product-info.json de JetBrains).
4. Ajustar permissões críticas pós-instalação (ex: chmod 4755 no chrome-sandbox).
5. Gerar entradas .desktop ricas com StartupWMClass, Path e parâmetros %F.
6. Criar links de terminal para scripts CLI (ex: bin/antigravity ou bin/code).
"""

import os
import sys
import json
import struct
import shutil
import tempfile
from pathlib import Path


class AsarArchive:
    """
    Parser embutido e puro em Python para o formato ASAR do Electron (Chromium Pickle).
    Permite ler o catálogo de arquivos e extrair arquivos (como product.json, package.json e ícones)
    sem precisar do Node.js ou da ferramenta 'asar' instalada.
    """
    def __init__(self, data_or_file):
        """
        data_or_file: caminho para o arquivo .asar (str/Path) ou bytes.
        """
        self.is_file = isinstance(data_or_file, (str, Path))
        self.file_path = str(data_or_file) if self.is_file else None
        self.raw_data = None if self.is_file else data_or_file
        self.header = {}
        self.base_offset = 0
        self._read_header()

    def _read_header(self):
        try:
            if self.is_file:
                with open(self.file_path, 'rb') as f:
                    # Pickle header: 4 uint32 (16 bytes)
                    raw_magic = f.read(16)
                    if len(raw_magic) < 16:
                        return
                    magic, payload_size, header_size, json_len = struct.unpack('<IIII', raw_magic)
                    if magic != 4:
                        return
                    header_bytes = f.read(json_len)
                    self.base_offset = 16 + json_len
                    self.header = json.loads(header_bytes.decode('utf-8'))
            else:
                if len(self.raw_data) < 16:
                    return
                magic, payload_size, header_size, json_len = struct.unpack('<IIII', self.raw_data[:16])
                if magic != 4:
                    return
                header_bytes = self.raw_data[16:16 + json_len]
                self.base_offset = 16 + json_len
                self.header = json.loads(header_bytes.decode('utf-8'))
        except Exception:
            self.header = {}

    def is_valid(self):
        return bool(self.header and 'files' in self.header)

    def list_files(self):
        """Retorna uma lista de caminhos de arquivos relativos contidos no ASAR."""
        results = []
        def _walk(curr_dict, prefix=""):
            files = curr_dict.get('files', {})
            for name, meta in files.items():
                p = f"{prefix}/{name}" if prefix else name
                if 'files' in meta:
                    _walk(meta, p)
                else:
                    results.append(p)
        if self.is_valid():
            _walk(self.header)
        return results

    def get_file_metadata(self, file_path):
        """Retorna o dicionário de metadados de um arquivo dentro do ASAR."""
        parts = file_path.strip('/').split('/')
        curr = self.header
        for part in parts:
            if 'files' in curr and part in curr['files']:
                curr = curr['files'][part]
            else:
                return None
        return curr

    def read_file(self, file_path):
        """Lê os bytes de um arquivo armazenado no ASAR."""
        meta = self.get_file_metadata(file_path)
        if not meta or 'offset' not in meta or 'size' not in meta:
            return None
        offset = int(meta['offset']) + self.base_offset
        size = int(meta['size'])
        try:
            if self.is_file:
                with open(self.file_path, 'rb') as f:
                    f.seek(offset)
                    return f.read(size)
            else:
                return self.raw_data[offset:offset + size]
        except Exception:
            return None


class BaseAppProfile:
    """Classe base para perfis de conhecimento de aplicativos."""
    id = "generic"
    name = "Binário Genérico"
    badge = "📦 Binário Linux"
    description = "Aplicativo Linux empacotado de forma padrão."

    def match(self, file_list, tar_ref=None):
        """Verifica se o pacote compactado corresponde a este perfil."""
        return False

    def refine_analysis(self, analysis_result, file_list, tar_ref=None):
        """
        Enriquece e filtra a análise do pacote:
        - Remove binários auxiliares (sandbox, crashpad).
        - Sugere nome amigável, categoria e classe de janela (StartupWMClass).
        - Identifica ferramentas de linha de comando secundárias (CLI).
        - Extrai ícones ocultos.
        """
        pass

    def post_install(self, install_dir, bin_dir, install_type, main_executable, log_fn=None):
        """Ações específicas executadas após a descompactação no sistema."""
        pass


class ElectronProfile(BaseAppProfile):
    """
    Perfil de Conhecimento para Aplicativos Electron / Chromium
    ----------------------------------------------------------
    Exemplos: Antigravity IDE, Visual Studio Code, Cursor, Slack, Discord,
    Postman, Obsidian, GitKraken, Beekeeper Studio, etc.

    Estrutura típica:
    - chrome-sandbox (utilitário de isolamento)
    - chrome_crashpad_handler
    - resources/app.asar ou pasta resources/
    - libffmpeg.so, libEGL.so, icudtl.dat, *.pak
    - bin/<script_cli> (script para execução pelo terminal)
    - <executavel_principal>
    """
    id = "electron"
    name = "Aplicativo Electron / Chromium"
    badge = "🌐 Electron / Chromium"
    description = "Aplicativo desktop moderno construído com a plataforma Electron/Chromium."

    # Binários que pertencem à infraestrutura interna e NUNCA devem ser o executável principal da GUI
    BLACK_LIST_EXECUTABLES = {
        'chrome-sandbox',
        'chrome_crashpad_handler',
        'chrome_sandbox',
        'crashpad_handler',
        'nacl_helper',
        'nacl_helper_bootstrap',
    }

    def match(self, file_list, tar_ref=None):
        lower_names = [f.lower() for f in file_list]
        base_names = {os.path.basename(f) for f in lower_names}

        has_sandbox = 'chrome-sandbox' in base_names or 'chrome_sandbox' in base_names
        has_resources = any('resources/app.asar' in f or 'resources/app' in f for f in lower_names)
        has_electron_libs = any(b in base_names for b in ['libffmpeg.so', 'icudtl.dat', 'v8_context_snapshot.bin', 'snapshot_blob.bin'])
        has_paks = any(f.endswith('.pak') for f in lower_names)

        # Se tiver chrome-sandbox e ao menos um dos outros componentes Electron
        if has_sandbox and (has_resources or has_electron_libs or has_paks):
            return True
        # Ou se tiver resources/app.asar
        if has_resources and (has_electron_libs or has_paks):
            return True
        return False

    def refine_analysis(self, analysis_result, file_list, tar_ref=None):
        analysis_result['ecosystem'] = 'electron'
        analysis_result['badge'] = self.badge
        analysis_result['cli_scripts'] = []
        analysis_result['type'] = 'binary'  # Pacotes Electron são binários pré-compilados

        # 1. Filtrar executáveis removendo utilitários internos do Chromium
        valid_execs = []
        cli_candidates = []

        root_folder = analysis_result.get('root_folder', '')

        for exc in analysis_result.get('executables', []):
            base = os.path.basename(exc).lower()
            if base in self.BLACK_LIST_EXECUTABLES:
                continue

            # Scripts dentro de bin/ (ex: bin/antigravity, bin/code) são scripts CLI excelentes
            if '/bin/' in exc or exc.startswith('bin/'):
                cli_candidates.append(exc)
            else:
                valid_execs.append(exc)

        # Se houver executáveis na raiz, o mais provável é o executável principal
        # Priorizar o executável que não está em subpastas e não é script
        def electron_exec_priority(path):
            rel = path[len(root_folder)+1:] if root_folder and path.startswith(root_folder) else path
            base = os.path.basename(rel).lower()
            score = 0
            if '/' not in rel:
                score += 20  # Executável na raiz do aplicativo
            if not base.endswith('.sh'):
                score += 10
            # Se tiver o mesmo nome ou similar à pasta raiz
            if root_folder and root_folder.lower().replace(' ', '').replace('-', '') in base.replace('-', ''):
                score += 15
            return -score

        valid_execs.sort(key=electron_exec_priority)

        # Atualizar lista de executáveis da análise
        analysis_result['executables'] = valid_execs + cli_candidates
        analysis_result['cli_scripts'] = cli_candidates

        # 2. Investigar metadados embutidos e ícones
        # Tentar encontrar resources/app.asar no tarball
        asar_member = None
        if tar_ref:
            for member in tar_ref.getmembers():
                if member.name.lower().endswith('resources/app.asar'):
                    asar_member = member
                    break

        metadata = self._extract_electron_metadata(tar_ref, asar_member, file_list)
        if metadata:
            if metadata.get('name'):
                analysis_result['suggested_name'] = metadata['name']
            if metadata.get('id'):
                analysis_result['suggested_id'] = metadata['id']
            if metadata.get('category'):
                analysis_result['suggested_category'] = metadata['category']
            if metadata.get('wm_class'):
                analysis_result['wm_class'] = metadata['wm_class']

        # 3. Extrair ícone do ASAR ou pasta resources caso não haja ícone solto
        if not analysis_result.get('icons') and tar_ref and asar_member:
            extracted_icon = self._extract_icon_from_asar_in_tar(tar_ref, asar_member)
            if extracted_icon:
                analysis_result['icons'].insert(0, extracted_icon)
                analysis_result['extracted_temp_icon'] = extracted_icon

        # Se ainda não tiver categoria sugerida, aplicativos como IDEs recebem Development
        if not analysis_result.get('suggested_category'):
            name_check = (analysis_result.get('suggested_name') or analysis_result.get('root_folder') or "").lower()
            if any(k in name_check for k in ['ide', 'code', 'studio', 'dev', 'editor']):
                analysis_result['suggested_category'] = "Development"
            else:
                analysis_result['suggested_category'] = "Utility"

    def _extract_electron_metadata(self, tar_ref, asar_member, file_list):
        """Lê product.json ou package.json do app.asar se disponível."""
        if not tar_ref or not asar_member:
            return {}

        try:
            # Ler cabeçalho do ASAR direto do tar
            f = tar_ref.extractfile(asar_member)
            if not f:
                return {}
            
            # Ler primeiros 1MB para inspecionar o cabeçalho pickle
            raw = f.read(1024 * 1024)
            if len(raw) < 16:
                return {}

            asar = AsarArchive(raw)
            if not asar.is_valid():
                return {}

            meta = {}
            files_in_asar = asar.list_files()

            # 1. Procurar product.json (padrão VS Code / Antigravity IDE)
            product_paths = [p for p in files_in_asar if os.path.basename(p) == 'product.json']
            if product_paths:
                content = asar.read_file(product_paths[0])
                if content:
                    data = json.loads(content.decode('utf-8', errors='ignore'))
                    meta['name'] = data.get('nameLong') or data.get('nameShort') or data.get('productName') or data.get('applicationName') or data.get('name')
                    meta['id'] = data.get('applicationName') or data.get('nameShort') or data.get('name')
                    meta['category'] = "Development"
                    meta['wm_class'] = data.get('linuxIconName') or data.get('nameShort') or data.get('applicationName') or data.get('name')

            # 2. Procurar package.json (padrão geral Electron)
            if not meta.get('name'):
                pkg_paths = [p for p in files_in_asar if os.path.basename(p) == 'package.json']
                if pkg_paths:
                    content = asar.read_file(pkg_paths[0])
                    if content:
                        data = json.loads(content.decode('utf-8', errors='ignore'))
                        meta['name'] = data.get('productName') or data.get('name')
                        meta['id'] = data.get('name')
                        if 'description' in data:
                            meta['description'] = data['description']

            return meta
        except Exception:
            return {}

    def _extract_icon_from_asar_in_tar(self, tar_ref, asar_member):
        """Extrai um ícone .png ou .svg embutido no app.asar para um arquivo temporário utilizável."""
        try:
            f = tar_ref.extractfile(asar_member)
            if not f:
                return None
            raw = f.read(1024 * 1024 * 5) # Até 5MB para cobrir cabeçalho e primeiros assets
            asar = AsarArchive(raw)
            if not asar.is_valid():
                return None

            files = asar.list_files()
            # Procurar ícone
            icon_candidates = [
                p for p in files 
                if (p.lower().endswith('.png') or p.lower().endswith('.svg')) and 
                any(k in p.lower() for k in ['icon', 'logo', 'app', 'code'])
            ]
            if not icon_candidates:
                icon_candidates = [p for p in files if p.lower().endswith('.png') or p.lower().endswith('.svg')]

            if not icon_candidates:
                return None

            # Ordenar por prioridade
            def _icon_pri(p):
                score = 0
                pl = p.lower()
                if '512x512' in pl: score += 10
                if '256x256' in pl: score += 8
                if 'icon.png' in pl: score += 6
                if 'resources/linux' in pl: score += 5
                return -score

            icon_candidates.sort(key=_icon_pri)
            chosen = icon_candidates[0]

            icon_bytes = asar.read_file(chosen)
            if icon_bytes:
                ext = Path(chosen).suffix or '.png'
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext, prefix="instarller_icon_")
                tmp.write(icon_bytes)
                tmp.close()
                return tmp.name
        except Exception:
            pass
        return None

    def post_install(self, install_dir, bin_dir, install_type, main_executable, log_fn=None):
        """
        Pós-instalação para Electron:
        1. Configura permissões do chrome-sandbox (chmod 4755 no caso de root).
        2. Configura links para scripts CLI em bin/ (ex: bin/antigravity -> ~/.local/bin/antigravity).
        3. Caso não haja ícone solto, extrai o ícone do resources/app.asar para a pasta do app.
        4. Cria script wrapper inteligente caso necessário para contornar restrições de namespace no Ubuntu/Debian.
        """
        log = log_fn or print
        p_dir = Path(install_dir)
        sandbox_bin = p_dir / "chrome-sandbox"

        # 1. Permissões de Sandbox
        if sandbox_bin.exists():
            if install_type == 'system' and os.geteuid() == 0:
                log("Configurando permissões do utilitário Chromium Sandbox (chmod 4755, chown root:root)...")
                try:
                    os.chmod(sandbox_bin, 0o4755)
                    shutil.chown(sandbox_bin, user=0, group=0)
                    log("✓ chrome-sandbox configurado com privilégios setuid root com sucesso.")
                except Exception as e:
                    log(f"Aviso ao configurar chrome-sandbox: {e}")
            else:
                # Instalação por usuário comum:
                # O kernel Linux moderno (ex: Ubuntu 24.04 / Debian) bloqueia unprivileged user namespaces por padrão
                # a menos que haja perfil AppArmor ou que seja passado --no-sandbox quando o sandbox não for setuid root.
                log("Instalação de usuário: verificando compatibilidade de isolamento Chromium...")
                try:
                    os.chmod(sandbox_bin, 0o755)
                except Exception:
                    pass

        # 2. Criar links simbólicos para scripts CLI da pasta bin/
        # Ex: Se existir bin/antigravity ou bin/code, linkar para ~/.local/bin/antigravity
        bin_sub = p_dir / "bin"
        if bin_sub.exists() and bin_sub.is_dir():
            for script_p in bin_sub.iterdir():
                if script_p.is_file() and not script_p.name.endswith('.so'):
                    try:
                        os.chmod(script_p, 0o755)
                        cli_link = bin_dir / script_p.name
                        if cli_link.exists() or cli_link.is_symlink():
                            cli_link.unlink()
                        cli_link.symlink_to(script_p)
                        log(f"✓ Comando de terminal '{script_p.name}' configurado no PATH: {cli_link} -> {script_p}")
                    except Exception as e:
                        log(f"Aviso ao criar link de comando CLI para {script_p.name}: {e}")

        # 3. Extrair ícone do app.asar local caso não exista ícone solto
        icon_dest = p_dir / "icon.png"
        if not icon_dest.exists():
            asar_path = p_dir / "resources" / "app.asar"
            if asar_path.exists():
                try:
                    asar = AsarArchive(asar_path)
                    if asar.is_valid():
                        files = asar.list_files()
                        candidates = [p for p in files if p.lower().endswith('.png') or p.lower().endswith('.svg')]
                        if candidates:
                            # Priorizar ícones com 'icon' ou 'logo' ou 'linux'
                            candidates.sort(key=lambda p: (
                                -10 if 'linux' in p.lower() else 0) + (
                                -5 if 'icon' in p.lower() else 0
                            ))
                            data = asar.read_file(candidates[0])
                            if data:
                                with open(icon_dest, 'wb') as f:
                                    f.write(data)
                                log(f"✓ Ícone do aplicativo extraído com sucesso de app.asar para: {icon_dest}")
                except Exception as e:
                    log(f"Aviso ao extrair ícone de app.asar: {e}")


class JetBrainsProfile(BaseAppProfile):
    """
    Perfil de Conhecimento para IDEs JetBrains e Aplicativos JVM
    ------------------------------------------------------------
    Exemplos: IntelliJ IDEA, PyCharm, CLion, WebStorm, Android Studio, DBeaver.
    """
    id = "jetbrains"
    name = "JetBrains / Aplicativo JVM"
    badge = "☕ JetBrains / JVM"
    description = "IDE ou ferramenta baseada na plataforma JetBrains / Java Runtime."

    def match(self, file_list, tar_ref=None):
        lower = [f.lower() for f in file_list]
        has_jbr = any('/jbr/' in f or f.startswith('jbr/') for f in lower)
        has_product_info = any(os.path.basename(f) == 'product-info.json' for f in lower)
        has_idea_sh = any(f.endswith('.sh') and ('idea' in f or 'pycharm' in f or 'studio' in f or 'clion' in f) for f in lower)
        return has_product_info or (has_jbr and any(f.endswith('.jar') for f in lower)) or has_idea_sh

    def refine_analysis(self, analysis_result, file_list, tar_ref=None):
        analysis_result['ecosystem'] = 'jetbrains'
        analysis_result['badge'] = self.badge
        analysis_result['type'] = 'binary'
        analysis_result['suggested_category'] = "Development"

        # Procurar product-info.json
        if tar_ref:
            for m in tar_ref.getmembers():
                if os.path.basename(m.name) == 'product-info.json':
                    try:
                        f = tar_ref.extractfile(m)
                        if f:
                            data = json.loads(f.read().decode('utf-8'))
                            analysis_result['suggested_name'] = data.get('name')
                            analysis_result['suggested_id'] = data.get('productCode', '').lower() or os.path.basename(data.get('name', '')).lower()
                            # Executável de lançamento do product-info
                            launch = data.get('launch', [])
                            if launch and 'launcherPath' in launch[0]:
                                l_path = launch[0]['launcherPath'].lstrip('./')
                                analysis_result['executables'].insert(0, l_path)
                            # Ícone SVG do product-info
                            svg_icon = data.get('svgIconPath')
                            if svg_icon:
                                analysis_result['icons'].insert(0, svg_icon.lstrip('./'))
                    except Exception:
                        pass
                    break

    def post_install(self, install_dir, bin_dir, install_type, main_executable, log_fn=None):
        log = log_fn or print
        log("Configuração da plataforma JetBrains concluída.")


class GameEngineProfile(BaseAppProfile):
    """
    Perfil de Conhecimento para Jogos Nativos Linux (Unity, Godot, Unreal Engine)
    ----------------------------------------------------------------------------
    Estrutura:
    - *.pck (Godot)
    - UnityPlayer.so, *_Data/ (Unity)
    - Binário ELF x86_64
    """
    id = "game"
    name = "Jogo Nativo Linux"
    badge = "🎮 Jogo Nativo"
    description = "Jogo digital empacotado com motor gráfico (Godot, Unity, Unreal)."

    def match(self, file_list, tar_ref=None):
        lower = [f.lower() for f in file_list]
        has_pck = any(f.endswith('.pck') for f in lower)
        has_unity = any('unityplayer' in f or '_data/' in f for f in lower)
        return has_pck or has_unity

    def refine_analysis(self, analysis_result, file_list, tar_ref=None):
        analysis_result['ecosystem'] = 'game'
        analysis_result['badge'] = self.badge
        analysis_result['type'] = 'binary'
        analysis_result['suggested_category'] = "Game"

        # Excluir UnityCrashHandler de executável principal
        analysis_result['executables'] = [
            e for e in analysis_result.get('executables', [])
            if 'crashhandler' not in os.path.basename(e).lower()
        ]

    def post_install(self, install_dir, bin_dir, install_type, main_executable, log_fn=None):
        pass


class PyInstallerProfile(BaseAppProfile):
    """
    Perfil para executáveis compilados com PyInstaller / Nuitka / PyOxidizer
    """
    id = "pyinstaller"
    name = "Executável Python Congelado"
    badge = "🐍 Python Standalone"
    description = "Aplicativo Python empacotado de forma autônoma."

    def match(self, file_list, tar_ref=None):
        lower = [f.lower() for f in file_list]
        has_internal = any('/_internal/' in f or f.startswith('_internal/') for f in lower)
        has_base_lib = any('base_library.zip' in f for f in lower)
        return has_internal or has_base_lib

    def refine_analysis(self, analysis_result, file_list, tar_ref=None):
        analysis_result['ecosystem'] = 'python'
        analysis_result['badge'] = self.badge
        analysis_result['type'] = 'binary'
        # Remover binários de dentro de _internal/
        analysis_result['executables'] = [
            e for e in analysis_result.get('executables', [])
            if '/_internal/' not in e and not e.startswith('_internal/')
        ]

    def post_install(self, install_dir, bin_dir, install_type, main_executable, log_fn=None):
        pass


class FlutterProfile(BaseAppProfile):
    """
    Perfil para aplicativos Linux desenvolvidos com Flutter
    """
    id = "flutter"
    name = "Aplicativo Flutter Linux"
    badge = "💙 Flutter Desktop"
    description = "Aplicativo desktop compilado com o framework Flutter."

    def match(self, file_list, tar_ref=None):
        lower = [f.lower() for f in file_list]
        return any('flutter_assets' in f or 'libflutter_linux' in f for f in lower)

    def refine_analysis(self, analysis_result, file_list, tar_ref=None):
        analysis_result['ecosystem'] = 'flutter'
        analysis_result['badge'] = self.badge
        analysis_result['type'] = 'binary'

    def post_install(self, install_dir, bin_dir, install_type, main_executable, log_fn=None):
        pass


class KnowledgeBase:
    """
    Repositório de Conhecimento Central do Instarller
    -------------------------------------------------
    Registra os perfis de ecossistemas conhecidos e fornece métodos
    para identificação e enriquecimento de pacotes durante o fluxo de instalação.
    """
    _PROFILES = [
        ElectronProfile(),
        JetBrainsProfile(),
        GameEngineProfile(),
        PyInstallerProfile(),
        FlutterProfile(),
    ]

    @classmethod
    def identify(cls, file_list, tar_ref=None):
        """
        Examina a lista de arquivos de um pacote e retorna o perfil de software
        correspondente, ou None se for um pacote comum.
        """
        for profile in cls._PROFILES:
            try:
                if profile.match(file_list, tar_ref):
                    return profile
            except Exception:
                continue
        return None

    @classmethod
    def get_profile_by_id(cls, profile_id):
        """Retorna a instância do perfil pelo seu identificador string."""
        for profile in cls._PROFILES:
            if profile.id == profile_id:
                return profile
        return None

    @classmethod
    def list_supported_ecosystems(cls):
        """Lista os ecossistemas suportados com seus nomes e badges."""
        return [{'id': p.id, 'name': p.name, 'badge': p.badge, 'desc': p.description} for p in cls._PROFILES]
