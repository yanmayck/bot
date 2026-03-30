# core/browser.py (Versão Corrigida e Melhorada)

import undetected_chromedriver as uc
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options

class BrowserManager:
    """Gerencia a criação de drivers do Selenium para diferentes plataformas."""

    def __init__(self, config_manager):
        self.config = config_manager
        if not self.config.CHROME_DATA_PATH or not self.config.CHROME_BOT_PROFILE:
            raise ValueError(
                "Caminho do perfil ou nome do perfil não definidos na configuração."
            )

    def _get_common_options(self) -> uc.ChromeOptions:
        """Cria e retorna as opções base do Chrome com o perfil do usuário."""
        options = uc.ChromeOptions()
        options.add_argument(f"--user-data-dir={self.config.CHROME_DATA_PATH}")
        options.add_argument(f"--profile-directory={self.config.CHROME_BOT_PROFILE}")

        # Evitar erros de crash (DevToolsActivePort) e limite de memória
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--remote-allow-origins=*")

        options.add_argument("--disable-notifications")
        options.add_argument("--disable-popup-blocking")

        return options

    def get_desktop_driver(self, is_headless: bool = False) -> uc.Chrome:
        """
        Retorna um driver do Chrome configurado para desktop.
        Aceita um parâmetro para rodar em modo headless.
        """

        options = self._get_common_options()
        options.add_argument("--start-maximized")

        # --- MUDANÇA PRINCIPAL AQUI ---
        if is_headless:
            print(" Modo Headless ATIVADO para Desktop.\n")
            options.add_argument("--headless=new")

        driver = uc.Chrome(options=options)

        return driver

    def get_connected_driver(self, debug_port: int = 9222):
        """
        Conecta o Selenium a um navegador Chrome JÁ ABERTO normalmente.
        Esse é o nível MÁXIMO de Anti-Detecção (Stealth), pois o Chrome foi 
        iniciando sem nenhuma flag maliciosa via Selenium.
        """
        options = Options()
        # O pulo do gato: conectar via debugger
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{debug_port}")

        service = ChromeService(executable_path=ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        return driver
