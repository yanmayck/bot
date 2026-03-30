# 🤖 Arquivo de Projeto e Status (GEMINI.md)

Este documento foi gerado pelo Gemini como registro do histórico, das decisões arquiteturais e do roteiro (roadmap) do bot automatizador para a EF English Live (focado em máxima furtividade com DrissionPage).

---

## 📌 Decisões Arquiteturais e Estratégicas

1. **Mudança de Motor (Selenium ➡️ DrissionPage v4):** 
   Decidimos abandonar o Selenium/Undetected-ChromeDriver porque os sistemas (como Cloudflare) estavam bloqueando facilmente o acesso.
2. **Conexão Port-Forwarding (Porta 9222):** 
   O bot agora se conecta a um navegador Google Chrome que você mesmo (o usuário) abre via linha de comando/interface. Isso garante que o navegador tenha _Zero Flags_ de automação.
3. **Mapeamento Prévio (Modo Investigação):** 
   Decidimos não mandar a IA tentar resolver tudo "às cegas". Criamos o modo `🔬 Investigar` na interface: ele entra lição por lição, atividade por atividade, tira print e salva o HTML para descobrirmos os padrões de como cada atividade funciona. O objetivo é programar funções nativas para resolver atividades repetitivas (como Introdução, Vocabulário, etc.) e usar a IA apenas na "Final Task".
4. **Navegação via Iframes Aninhados:** 
   Confirmamos que a página de Estudos da EF carrega um "mini site" dentro de um `<iframe src="lesson-player...">`. Todo o código de busca teve que ser refatorado na função `_pegar_iframe()` para buscar elementos lá dentro.
5. **Comportamento Humano na Navegação:** 
   O bot foi instruído a sair de atividades clicando nos botões da página (como o botão `X` - `close-button`) em vez de dar `page.back()`, o que estava quebrando o código e causando a perda do contexto (erro de iframe).

---

## ✅ O Que Já Fizemos (Concluído)

- [x] Migração de biblioteca de código completa para as sintaxes do `DrissionPage`.
- [x] Construção da Interface Gráfica em Python para controle e testes (`app.py`).
- [x] Criação do motor do fallback no `main_bot.py`: Se uma lição que ele tentou entrar já estiver com 100%, ele sabe voltar e tentar a próxima.
- [x] Adaptação total das funções `identificar_tela` e verificação de classes CSS (`border-t-gray-200`) para operarem dentro de iframes.
- [x] Refatoração agressiva no painel de Investigação: Agora ele sabe quando "já está dentro de uma lição", consegue esperar as animações terminarem (aguardando até o `close-button` aparecer) para só então tirar Prints e HTMLs precisos.
- [x] Substituída a ordem de voltar (page.back) pelo clique simulado no ícone do 'X' (evitando telas brancas e bugs no DOM da EF).

---

## ⏳ O Que Falta Fazer (Próximos Passos)

- [ ] **Rodar a Investigação Sem Bugs:** Você precisa iniciar a interface, clicar em "Investigar" e deixar o bot entrar nas 8 atividades da Lição 1 naturalmente, coletando todos os `.html` e `.png` da fase `investigacao/` com perfeição.
- [ ] **Mapear a Lógica de Cada Tela:** Analisaremos os HTMLs de "Introduction", "Vocabulary", "Reading", etc. para identificar:
  - Onde fica o botão de "Next/Start"?
  - Em quais atividades basta "clicar para avançar"?
  - Em quais atividades há perguntas de múltipla escolha (e como extrair o gabarito/tentar novamente)?
- [ ] **Criar Resolutores Específicos (Handlers):** Codificaremos no `actions.py` (ou num novo diretório de resolutores) funções exclusivas de python — `resolver_introducao()`, `resolver_quiz()`, etc. — que atuarão muito mais rápido e sem custos de IA.
- [ ] **Re-integrar o Gemini para Atividades Complexas:** Caso haja atividades de arrastar caixas muito exclusivas ou de respostas abertas, manteremos o fluxo de fallback para "Tirar um print da tela, enviar à visão do modelo `gemini-2.0-flash-lite`, e pedir as coordenadas de clique".
- [ ] **O Loop Supremo:** Fechar tudo num laço que automatize "Procura lição > entra nela > faz atividade 1 > faz atividade 2 > Termina lição > Próxima".

---
*Atualizado em: Março de 2026.*
