# core/browser.py (Refatorado para DrissionPage - Furtividade Máxima)

from DrissionPage import ChromiumOptions, ChromiumPage
import os

class BrowserManager:
    """Gerencia a criação do navegador usando DrissionPage (sem WebDriver)."""

    def __init__(self, config_manager):
        self.config = config_manager
        if not self.config.CHROME_DATA_PATH or not self.config.CHROME_BOT_PROFILE:
            raise ValueError(
                "Caminho do perfil ou nome do perfil não definidos na configuração."
            )

    def _get_common_options(self) -> ChromiumOptions:
        """Cria e retorna as opções base do Chrome com o perfil do usuário."""
        co = ChromiumOptions()
        
        # Caminhos do Perfil de Usuário
        co.set_user_data_path(self.config.CHROME_DATA_PATH)
        co.set_user(self.config.CHROME_BOT_PROFILE)
        
        # Ocultar automação (As duas opções mais fortes do DrissionPage contra Cloudflare/PerimeterX)
        co.set_argument('--disable-blink-features=AutomationControlled')
        
        # Desativar notificações irritantes e popups
        co.set_pref('profile.default_content_setting_values.notifications', 2)
        
        # Otimizações de Memória e Crashes
        co.set_argument('--no-sandbox')
        co.set_argument('--disable-dev-shm-usage')
        
        # Impede que erros do chrome sujem o terminal
        co.set_argument('--log-level=3')

        return co

    def get_desktop_driver(self, is_headless: bool = False) -> ChromiumPage:
        """
        Retorna a página do ChromiumPage controlável.
        No DrissionPage, o 'driver' principal com o qual mexemos é a própria página.
        """
        co = self._get_common_options()
        
        if is_headless:
            print("👁️ [Bot] Iniciando em Modo Headless (Oculto).")
            # Para DrissionPage o headless mode 'new' é recomendado para compatibilidade visual
            co.headless(True)
        else:
            # Força o navegador a abrir maximizado se for visível
            co.set_argument('--start-maximized')

        # === INICIALIZAÇÃO DO NAVEGADOR ===
        # O DrissionPage se anexa direto por CDP, sem expor o 'navigator.webdriver'
        page = ChromiumPage(co)
        
        # Se estivermos com GUI aberta, garante o tamanho máximo
        if not is_headless:
             page.set.window.max()

        return page

    def get_connected_driver(self, debug_port: int = 9222):
        """
        Conecta a um Chrome já aberto com a porta de depuração exposta.
        (Ainda mais invisível do que iniciar por script)
        """
        co = ChromiumOptions()
        co.set_local_port(debug_port)
        
        try:
             page = ChromiumPage(addr_or_opts=co)
             return page
        except Exception as e:
             raise ValueError(f"Não foi possível conectar ao Chrome aberto na porta {debug_port}. Ele está aberto com '--remote-debugging-port={debug_port}'? Erro: {e}")
