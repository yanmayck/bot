"""
Abre o Chrome com um perfil específico de forma NORMAL,
sem nenhuma flag de automação — exatamente como um usuário abriria.
"""

import subprocess
import shutil
from pathlib import Path


def find_chrome_executable() -> str | None:
    """Encontra o executável do Chrome no sistema Windows."""
    possible_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        str(Path.home() / r"AppData\Local\Google\Chrome\Application\chrome.exe"),
    ]
    for path in possible_paths:
        if Path(path).exists():
            return path

    # Fallback: procura no PATH
    chrome_in_path = shutil.which("chrome") or shutil.which("google-chrome")
    return chrome_in_path


def open_profile(chrome_data_path: str, profile_dir: str = "Default") -> subprocess.Popen | None:
    """
    Abre o Chrome normalmente com o perfil especificado.

    Args:
        chrome_data_path: Caminho da pasta de dados do Chrome (user-data-dir)
        profile_dir: Nome do diretório do perfil (ex: "Default", "Profile 1")

    Returns:
        Popen do processo do Chrome, ou None se falhar
    """
    chrome_exe = find_chrome_executable()
    if not chrome_exe:
        print("❌ Chrome não encontrado no sistema!")
        return None

    # Garante que o diretório do perfil existe
    profile_path = Path(chrome_data_path) / profile_dir
    profile_path.mkdir(parents=True, exist_ok=True)

    cmd = [
        chrome_exe,
        f"--user-data-dir={chrome_data_path}",
        f"--profile-directory={profile_dir}",
        "--remote-debugging-port=9222",
        "--no-first-run",
        "--no-default-browser-check"
    ]

    print(f"🌐 Abrindo Chrome com perfil: {profile_dir}")
    print(f"   Dados em: {chrome_data_path}")
    print(f"   Porta de Debug: 9222 (Aguardando bot conectar...)")

    try:
        process = subprocess.Popen(cmd)
        return process
    except Exception as e:
        print(f"❌ Erro ao abrir Chrome: {e}")
        return None
