"""
Interface Desktop do Bot de Inglês
CustomTkinter — tema escuro, moderno, profissional.
"""

import customtkinter as ctk
from tkinter import messagebox, filedialog
from pathlib import Path
import threading

from funcoes.config import Settings
from funcoes.database import Database
from funcoes.open_profile import open_profile, find_chrome_executable


# ── Cores e tema ────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Paleta customizada
COLORS = {
    "bg_dark": "#0f0f14",
    "bg_card": "#1a1a24",
    "bg_input": "#22222e",
    "accent": "#6366f1",       # indigo-500
    "accent_hover": "#818cf8", # indigo-400
    "success": "#22c55e",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "text": "#e2e8f0",
    "text_muted": "#94a3b8",
    "border": "#2d2d3d",
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.settings = Settings()
        self.db = Database(self.settings.DB_PATH)
        self.chrome_process = None

        # ── Janela ──────────────────────────────────────
        self.title("🤖 Bot Inglês — Configuração")
        self.geometry("880x620")
        self.minsize(780, 560)
        self.configure(fg_color=COLORS["bg_dark"])

        # Centralizar na tela
        self.update_idletasks()
        w, h = 880, 620
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

        self._build_ui()
        self._load_profiles()

    # ═══════════════════════════════════════════════════════
    #  UI BUILD
    # ═══════════════════════════════════════════════════════

    def _build_ui(self):
        # ── Header ──────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)

        title_label = ctk.CTkLabel(
            header,
            text="🤖  Bot Inglês",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text"],
        )
        title_label.pack(side="left", padx=24, pady=16)

        subtitle = ctk.CTkLabel(
            header,
            text="Configuração Inicial",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text_muted"],
        )
        subtitle.pack(side="left", padx=4, pady=16)

        # Indicador do Chrome
        chrome_found = find_chrome_executable() is not None
        chrome_status_text = "● Chrome detectado" if chrome_found else "● Chrome não encontrado"
        chrome_status_color = COLORS["success"] if chrome_found else COLORS["danger"]

        chrome_badge = ctk.CTkLabel(
            header,
            text=chrome_status_text,
            font=ctk.CTkFont(size=12),
            text_color=chrome_status_color,
        )
        chrome_badge.pack(side="right", padx=24, pady=16)

        # ── Container principal ─────────────────────────
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=20, pady=16)
        
        main_container.grid_columnconfigure(0, weight=1)
        main_container.grid_columnconfigure(1, weight=1)
        main_container.grid_rowconfigure(0, weight=1)
        
        # ── Coluna esquerda: Criar perfil ───────────────
        self._build_create_panel(main_container)

        # ── Coluna direita: Lista de perfis ─────────────
        self._build_profiles_panel(main_container)

        # ── Status bar ──────────────────────────────────
        self.status_bar = ctk.CTkLabel(
            self,
            text="Pronto",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self.status_bar.pack(fill="x", padx=24, pady=(0, 8))

    def _build_create_panel(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLORS["bg_card"], corner_radius=12)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        # Título da seção
        ctk.CTkLabel(
            card,
            text="📁  Novo Perfil",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=20, pady=(20, 4))

        ctk.CTkLabel(
            card,
            text="Crie um perfil do Chrome para uso do bot.",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=20, pady=(0, 16))

        # Separador
        sep = ctk.CTkFrame(card, fg_color=COLORS["border"], height=1)
        sep.pack(fill="x", padx=20, pady=(0, 16))

        # ── Nome do perfil
        ctk.CTkLabel(
            card, text="Nome do perfil", font=ctk.CTkFont(size=13),
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=20, pady=(0, 4))

        self.entry_name = ctk.CTkEntry(
            card,
            placeholder_text="Ex: MeuPerfil",
            height=38,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
        )
        self.entry_name.pack(fill="x", padx=20, pady=(0, 12))

        # ── Caminho do perfil
        ctk.CTkLabel(
            card, text="Pasta de dados do Chrome", font=ctk.CTkFont(size=13),
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=20, pady=(0, 4))

        path_frame = ctk.CTkFrame(card, fg_color="transparent")
        path_frame.pack(fill="x", padx=20, pady=(0, 12))

        self.entry_path = ctk.CTkEntry(
            path_frame,
            height=38,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
        )
        self.entry_path.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_path.insert(0, self.settings.CHROME_DATA_PATH)

        ctk.CTkButton(
            path_frame,
            text="📂",
            width=40,
            height=38,
            fg_color=COLORS["bg_input"],
            hover_color=COLORS["border"],
            command=self._browse_folder,
        ).pack(side="right")

        # ── Nome do diretório do perfil
        ctk.CTkLabel(
            card, text="Diretório do perfil", font=ctk.CTkFont(size=13),
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=20, pady=(0, 4))

        self.entry_profile_dir = ctk.CTkEntry(
            card,
            placeholder_text="Ex: Default, Profile 1",
            height=38,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
        )
        self.entry_profile_dir.pack(fill="x", padx=20, pady=(0, 20))
        self.entry_profile_dir.insert(0, "Default")

        # ── Botões ──────────────────────────────────────
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 12))

        self.btn_create = ctk.CTkButton(
            btn_frame,
            text="💾  Salvar Perfil",
            height=42,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._save_profile,
        )
        self.btn_create.pack(fill="x", pady=(0, 8))

        self.btn_open = ctk.CTkButton(
            btn_frame,
            text="🌐  Abrir no Chrome",
            height=42,
            fg_color=COLORS["success"],
            hover_color="#16a34a",
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._open_browser,
        )
        self.btn_open.pack(fill="x")

    def _build_profiles_panel(self, parent):
        card = ctk.CTkFrame(parent, fg_color=COLORS["bg_card"], corner_radius=12)
        card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        # Título
        header_frame = ctk.CTkFrame(card, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(20, 4))

        ctk.CTkLabel(
            header_frame,
            text="📋  Perfis Salvos",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text"],
        ).pack(side="left")

        self.profile_count_label = ctk.CTkLabel(
            header_frame,
            text="0",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"],
            fg_color=COLORS["bg_input"],
            corner_radius=10,
            width=28,
            height=24,
        )
        self.profile_count_label.pack(side="right")

        ctk.CTkLabel(
            card,
            text="Gerencie seus perfis do Chrome aqui.",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=20, pady=(0, 16))

        sep = ctk.CTkFrame(card, fg_color=COLORS["border"], height=1)
        sep.pack(fill="x", padx=20, pady=(0, 8))

        # Lista scrollable
        self.profiles_scroll = ctk.CTkScrollableFrame(
            card,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
        )
        self.profiles_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Botão de refresh
        ctk.CTkButton(
            card,
            text="🔄  Atualizar lista",
            height=34,
            fg_color=COLORS["bg_input"],
            hover_color=COLORS["border"],
            font=ctk.CTkFont(size=12),
            command=self._load_profiles,
        ).pack(fill="x", padx=20, pady=(0, 16))


    #  AÇÕES
    # ═══════════════════════════════════════════════════════

    def _set_status(self, text: str, color: str | None = None):
        self.status_bar.configure(
            text=text,
            text_color=color or COLORS["text_muted"],
        )

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="Selecionar pasta para perfis do Chrome")
        if folder:
            self.entry_path.delete(0, "end")
            self.entry_path.insert(0, folder)

    def _save_profile(self):
        name = self.entry_name.get().strip()
        path = self.entry_path.get().strip()
        profile_dir = self.entry_profile_dir.get().strip()

        if not name:
            messagebox.showwarning("Aviso", "Digite um nome para o perfil.")
            return
        if not path:
            messagebox.showwarning("Aviso", "Selecione a pasta de dados do Chrome.")
            return
        if not profile_dir:
            profile_dir = "Default"

        self.db.add_profile(name, path, profile_dir)
        self._set_status(f"✅ Perfil '{name}' salvo com sucesso!", COLORS["success"])
        self.entry_name.delete(0, "end")
        self._load_profiles()

    def _open_browser(self):
        """Abre o Chrome normalmente com os dados do formulário."""
        path = self.entry_path.get().strip()
        profile_dir = self.entry_profile_dir.get().strip() or "Default"

        if not path:
            messagebox.showwarning("Aviso", "Preencha o caminho da pasta de dados.")
            return

        self.btn_open.configure(state="disabled", text="⏳  Abrindo...")
        self._set_status("🌐 Abrindo o Chrome...", COLORS["warning"])

        def _open():
            proc = open_profile(path, profile_dir)
            self.after(500, lambda: self._on_browser_opened(proc))

        threading.Thread(target=_open, daemon=True).start()

    def _on_browser_opened(self, process):
        self.btn_open.configure(state="normal", text="🌐  Abrir no Chrome")
        if process:
            self.chrome_process = process
            self._set_status(
                "✅ Chrome aberto! Configure sua conta, depois feche o navegador.",
                COLORS["success"],
            )
        else:
            self._set_status("❌ Falha ao abrir o Chrome.", COLORS["danger"])
            messagebox.showerror("Erro", "Não foi possível abrir o Chrome.\nVerifique se está instalado.")

    def _open_saved_profile(self, name: str):
        """Abre um perfil salvo no banco."""
        profile = self.db.get_profile(name)
        if not profile:
            messagebox.showerror("Erro", f"Perfil '{name}' não encontrado.")
            return

        self._set_status(f"🌐 Abrindo perfil '{name}'...", COLORS["warning"])

        def _open():
            proc = open_profile(profile["chrome_data_path"], profile["profile_dir"])
            self.after(500, lambda: self._on_browser_opened(proc))

        threading.Thread(target=_open, daemon=True).start()

    def _delete_profile(self, name: str):
        confirm = messagebox.askyesno(
            "Confirmar exclusão",
            f"Deseja remover o perfil '{name}'?\n\n(Os arquivos do Chrome NÃO serão apagados)",
        )
        if confirm:
            self.db.delete_profile(name)
            self._set_status(f"🗑️ Perfil '{name}' removido.", COLORS["warning"])
            self._load_profiles()

    def _load_profiles(self):
        """Carrega e exibe a lista de perfis salvos."""
        # Limpa a lista atual
        for widget in self.profiles_scroll.winfo_children():
            widget.destroy()

        profiles = self.db.list_profiles()
        self.profile_count_label.configure(text=str(len(profiles)))

        if not profiles:
            empty_label = ctk.CTkLabel(
                self.profiles_scroll,
                text="Nenhum perfil salvo ainda.\nCrie um novo à esquerda! 👈",
                font=ctk.CTkFont(size=13),
                text_color=COLORS["text_muted"],
                justify="center",
            )
            empty_label.pack(expand=True, pady=40)
            return

        for profile in profiles:
            self._build_profile_card(profile)
        # Remove updates to non-existent combobox

    def _build_profile_card(self, profile: dict):
        card = ctk.CTkFrame(
            self.profiles_scroll,
            fg_color=COLORS["bg_input"],
            corner_radius=8,
        )
        card.pack(fill="x", pady=(0, 6))

        # Conteúdo
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(fill="x", padx=12, pady=10)

        # Status icon
        status_icon = "✅" if profile.get("is_configured") else "⏳"

        ctk.CTkLabel(
            info_frame,
            text=f"{status_icon}  {profile['name']}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLORS["text"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            info_frame,
            text=f"{profile['profile_dir']}  •  {profile['chrome_data_path']}",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(2, 0))

        # Botões
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="▶ Robô",
            width=75,
            height=30,
            fg_color=COLORS["success"],
            hover_color="#16a34a",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda n=profile["name"]: self._start_bot(n),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="🔬 Investigar",
            width=90,
            height=30,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            font=ctk.CTkFont(size=12),
            command=lambda n=profile["name"]: self._start_investigar(n),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="🌐 Abrir",
            width=80,
            height=30,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            font=ctk.CTkFont(size=12),
            command=lambda n=profile["name"]: self._open_saved_profile(n),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="🗑️ Remover",
            width=80,
            height=30,
            fg_color=COLORS["danger"],
            hover_color="#dc2626",
            font=ctk.CTkFont(size=12),
            command=lambda n=profile["name"]: self._delete_profile(n),
        ).pack(side="left")

    def _start_investigar(self, profile_name: str):
        """Roda o modo de investigação: entra na lição 1 e salva HTML + screenshot de cada atividade."""
        profile = self.db.get_profile(profile_name)
        if not profile:
            messagebox.showerror("Erro", "Perfil não encontrado.")
            return

        self._set_status(f"🔬 Investigando lições do perfil '{profile_name}'...", "#7c3aed")

        def _run():
            try:
                from funcoes.Openbrowser import BrowserManager
                from automacao.actions import investigar_atividades_da_licao

                self.settings.CHROME_DATA_PATH = profile["chrome_data_path"]
                self.settings.CHROME_BOT_PROFILE = profile["profile_dir"]

                manager = BrowserManager(self.settings)
                try:
                    page = manager.get_connected_driver(debug_port=9222)
                except Exception as e:
                    self.after(0, lambda err=e: messagebox.showwarning(
                        "Chrome não encontrado",
                        f"Abra o Chrome primeiro usando 'Abrir no Chrome'.\n\nDetalhe: {err}"
                    ))
                    self.after(0, lambda: self._set_status("❌ Chrome não estava aberto.", COLORS["danger"]))
                    return

                investigar_atividades_da_licao(page, indice_licao=1)
                self.after(0, lambda: self._set_status(
                    "✅ Investigação concluída! Veja a pasta 'investigacao/' no projeto.",
                    COLORS["success"]
                ))
            except Exception as e:
                self.after(0, lambda err=e: self._set_status(f"❌ Erro na investigação: {err}", COLORS["danger"]))

        threading.Thread(target=_run, daemon=True).start()

    def _start_bot(self, profile_name: str):
        profile = self.db.get_profile(profile_name)
        if not profile:
            messagebox.showerror("Erro", "Perfil não encontrado.")
            return

        self._set_status(f"🚀 Iniciando robô no perfil '{profile_name}'...", COLORS["accent"])

        def _run():
            try:
                from funcoes.Openbrowser import BrowserManager
                from automacao.main_bot import iniciar_robo

                # Atualiza a config com os dados do perfil selecionado
                self.settings.CHROME_DATA_PATH = profile["chrome_data_path"]
                self.settings.CHROME_BOT_PROFILE = profile["profile_dir"]

                manager = BrowserManager(self.settings)

                # ══════════════════════════════════════════════════════════
                # ESTRATÉGIA FURTIVA: conecta ao Chrome já aberto pelo usuário
                # (aberto via botão "Abrir no Chrome" com --remote-debugging-port=9222)
                # O Chrome foi iniciado de forma 100% humana — sem flags de bot.
                # ══════════════════════════════════════════════════════════
                try:
                    page = manager.get_connected_driver(debug_port=9222)
                except Exception as e:
                    self.after(0, lambda err=e: messagebox.showwarning(
                        "Chrome não encontrado",
                        f"Não foi possível conectar ao Chrome aberto.\n"
                        f"Por favor, abra o navegador primeiro usando 'Abrir no Chrome'.\n\nDetalhe: {err}"
                    ))
                    self.after(0, lambda: self._on_bot_started(False, "Chrome não estava aberto na porta 9222."))
                    return

                # Inicia a orquestração do bot de inglês
                iniciar_robo(page)

                self.after(0, lambda: self._on_bot_started(True, ""))
            except Exception as e:
                self.after(0, lambda param=e: self._on_bot_started(False, str(param)))

        threading.Thread(target=_run, daemon=True).start()

    def _on_bot_started(self, success: bool, error_msg: str):
        if success:
            self._set_status("✅ Automação rodando!", COLORS["success"])
        else:
            self._set_status(f"❌ Erro na automação: {error_msg}", COLORS["danger"])
            messagebox.showerror("Erro Crítico", f"Ocorreu um erro:\n{error_msg}")
