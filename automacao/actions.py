"""
Ações modulares do bot.
Cada função aqui deve representar uma ação clara do usuário na página.
"""
from selenium.webdriver.chrome.webdriver import WebDriver

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time


def navegar_para_licoes(driver: WebDriver):
    """
    Exemplo de função para clicar no menu e ir para a área das aulas.
    """
    print("📚 [Ação] Indo para a área de lições...")
    pass

def clicar_botao_study(driver: WebDriver):
    """
    Aguarda e clica no botão "Study" da página.
    """
    print("📚 [Ação] Procurando o botão 'Study'...")
    try:
        estudo_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Study']"))
        )
        estudo_btn.click()
        print("✅ [Sucesso] Botão 'Study' clicado!")
    except Exception as e:
        print(f"❌ [Erro] Falha ao localizar/clicar no botão 'Study': {e}")


def obter_quantidade_licoes(driver: WebDriver) -> int:
    """Busca quantas lições existem na página atual."""
    try:
        # Pega a lista com as classes principais que o usuário mencionou
        # Usamos xpath mais genérico para pegar a base
        licoes = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located((By.XPATH, "//li[contains(@class, 'border-t-gray-200')]"))
        )
        return len(licoes)
    except Exception as e:
        print(f"❌ [Erro] Não conseguiu encontrar as lições na tela: {e}")
        return 0

def entrar_na_licao(driver: WebDriver, indice_1_based: int) -> bool:
    """Clica na lição pelo índice visual (1, 2, 3...) usando o XPath formatado."""
    try:
        xpath = f"(//li[contains(@class, 'border-t-gray-200')])[{indice_1_based}]"
        
        # Espera a lição estar ali
        licao = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, xpath))
        )
        
        # Scroll suave para colocar na tela
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", licao)
        time.sleep(2) # Pausa amigável (o dobro) para o React não surtar com cliques muito rápidos após scroll
        
        url_antes = driver.current_url
        
        # Tenta o clique de forma nativa e física primeiro (Selenium)
        try:
            licao.click()
        except:
            # Se for interceptado por outra Div, usa ActionChains para mover e clicar no meio da LI
            from selenium.webdriver.common.action_chains import ActionChains
            ActionChains(driver).move_to_element(licao).click().perform()
            
        print(f"🖱️  [Ação] Clique disparado na lição {indice_1_based}...")
        
        # Pausa extra de 2 segundos para dar tempo à aplicação processar a transição de estado da tela.
        # Muitas vezes o "Oops Something went wrong" ocorre porque o Selenium já bombardeia o DOM
        # antes mesmo de a transição estar finalizada.
        time.sleep(2)
        
        # Esperamos a página mudar. Se não mudar em 5 segundos, significa que o clique falhou 
        # (seja por erro ou por ser uma lição trancada de nível superior)
        try:
            WebDriverWait(driver, 6).until(lambda d: d.current_url != url_antes)
            print(f"✅ [Ação] Entrou com sucesso na tela da lição {indice_1_based}.")
            
            # Mais um fôlego para os event listeners terminarem de colar a nova página
            time.sleep(2)
            
            return True
        except:
            print(f"⚠️ [Aviso] A página não mudou após o clique. Lição pode estar travada.")
            return False
            
    except Exception as e:
        print(f"❌ [Erro] Falha ao localizar/clicar na lição {indice_1_based}: {e}")
        return False

def verificar_se_licao_completa(driver: WebDriver) -> bool:
    """Verifica se a lição atual já tem a mensagem de status ou botão de refazer."""
    
    # EF English Live engole o conteúdo da lição dentro de um IFRAME.
    # O Selenium precisa primeiro "entrar" no IFrame para conseguir enxergar o HTML lá de dentro.
    try:
        iframe = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//iframe[contains(@src, 'lesson-player')]"))
        )
        driver.switch_to.frame(iframe)
        print("🤿 [Ação] Mergulhando a visão do robô dentro do IFrame da lição...")
    except:
        # Se não achou IFrame, seguimos procurando na tela normal só por precaução
        pass

    try:
        xpath_sucesso = (
            "//*[contains(@class, 'passed-or-completed-message')] | "
            "//*[contains(text(), 'Retake lesson')] | "
            "//span[contains(text(), 'Pass')]"
        )
        
        # Espera de até 30s
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, xpath_sucesso))
        )
        print("ℹ️  [Status] Lição já concluída! (Achei o 'Retake lesson' ou 'Pass')")
        
        # Se deu certo, sempre reseta o foco pro site "Mãe", pro driver.back() não dar pau
        driver.switch_to.default_content()
        return True
    except:
        print("⭐ [Status] Lição limpa detectada! (Nenhuma mensagem de concluído). É essa mesmo!")
        # Sai do Iframe se não achar as mensagens de Lição Pronta
        driver.switch_to.default_content()
        return False

def coletar_dados_licao(driver: WebDriver):
    """
    Função investigativa para capturar o código fonte do iframe da aula e uma foto da tela 
    para criarmos a inteligência de resolução da atividade.
    """
    print("📸 [Investigação] Entrando no código da Lição Vazia para mapeamento...")
    try:
        # Entramos de volta no IFrame da lição
        iframe = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//iframe[contains(@src, 'lesson-player')]"))
        )
        driver.switch_to.frame(iframe)
    except:
        pass
    
    # Dá mais um segundinho só pra garantir que a tela de atividade inicial abriu bonitinha
    time.sleep(2)
    
    try:
        driver.save_screenshot("print_da_licao6.png")
        print("🖼️ [Bot] Print da tela salvo como 'print_da_licao6.png'.")
        
        with open("codigo_da_licao6.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        print("📄 [Bot] Código Fonte HTML salvo como 'codigo_da_licao6.html'. Pode me dar uma lida nisso!")
        
    except Exception as e:
        print(f"❌ [Bot] Erro ao tentar tirar o print ou salvar o HTML: {e}")
    finally:
        # Voltar contexto
        driver.switch_to.default_content()

def entrar_proxima_atividade_da_licao(driver: WebDriver) -> bool:
    """Busca dentro da lição a próxima atividade pendente (is-in-progress ou is-remaining) e tenta clicar."""
    print("🎯 [Ação] Procurando a próxima atividade pendente nesta lição...")
    try:
        iframe = WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.XPATH, "//iframe[contains(@src, 'lesson-player')]"))
        )
        driver.switch_to.frame(iframe)
    except:
        pass
    
    try:
        # Busca a etapa 'is-in-progress' ou a primeira que não tenha 'is-passed'
        # O HTML usa '<ef-icon class="icon is-in-progress">'
        xpath_proxima_atividade = "//li[contains(@class, 'list-item') and .//ef-icon[contains(@class, 'is-in-progress')]]"
        
        try:
            atividade = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, xpath_proxima_atividade))
            )
        except:
            # Se não achou 'is-in-progress', tenta 'is-remaining'
            xpath_proxima_atividade = "(//li[contains(@class, 'list-item') and .//ef-icon[contains(@class, 'is-remaining')]])[1]"
            atividade = WebDriverWait(driver, 5).until(
                EC.element_to_be_clickable((By.XPATH, xpath_proxima_atividade))
            )

        nome_atividade = atividade.text.replace('\n', ' - ')
        print(f"✅ [Ação] Atividade encontrada: {nome_atividade}")
        
        # Clicar
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", atividade)
        time.sleep(1)
        try:
            atividade.click()
        except:
            from selenium.webdriver.common.action_chains import ActionChains
            ActionChains(driver).move_to_element(atividade).click().perform()
            
        print("🖱️  [Ação] Entrando na atividade...")
        time.sleep(3) # Pausa para carregamento da atividade (React rendering)
        driver.switch_to.default_content()
        return True
    except Exception as e:
        print(f"⚠️ [Aviso] Não foi possível encontrar ou clicar na próxima atividade: {e}")
        driver.switch_to.default_content()
        return False

