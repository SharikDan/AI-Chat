import customtkinter as ctk
from tkinter import messagebox
import json
import threading
import urllib.request
import urllib.error
from pathlib import Path

# ====== Можно зашить ключ сюда, если не хочешь вводить в окне ======
DEFAULT_API_KEY = ""
DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_MODEL = "gpt-4o-mini"
# ===================================================================

CONFIG_PATH = Path.home() / ".ai-chat-config.json"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ChatApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AI Chat")
        self.geometry("900x700")
        self.minsize(620, 520)
        self.configure(fg_color="#0f0f14")

        self.messages = []
        self.config_data = self._load_config()
        self.empty_label = None

        self._build_ui()

        if not self._get_key():
            self.after(300, lambda: self._ask_settings(first_run=True))

    # ---------- config ----------
    def _load_config(self):
        if CONFIG_PATH.exists():
            try:
                return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_config(self):
        try:
            CONFIG_PATH.write_text(
                json.dumps(self.config_data, indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    def _get_key(self):
        return self.config_data.get("api_key") or DEFAULT_API_KEY

    def _get_url(self):
        return self.config_data.get("base_url") or DEFAULT_BASE_URL

    def _get_model(self):
        return self.config_data.get("model") or DEFAULT_MODEL

    # ---------- UI ----------
    def _build_ui(self):
        # ===== Header =====
        header = ctk.CTkFrame(self, fg_color="#15151c", corner_radius=0, height=60)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="🤖  AI Chat",
            font=("Segoe UI", 20, "bold"), text_color="#e8e8f0"
        ).pack(side="left", padx=20)

        self.model_label = ctk.CTkLabel(
            header, text=self._get_model(),
            font=("Segoe UI", 12), text_color="#8888a0"
        )
        self.model_label.pack(side="left", padx=8)

        ctk.CTkButton(
            header, text="⚙ Настройки", width=130, height=34,
            font=("Segoe UI", 12), corner_radius=8,
            fg_color="#2a2a3a", hover_color="#3a3a4a",
            command=self._ask_settings
        ).pack(side="right", padx=20)

        # ===== Chat area =====
        self.chat = ctk.CTkScrollableFrame(
            self, fg_color="#0f0f14", scrollbar_button_color="#2a2a3a"
        )
        self.chat.pack(fill="both", expand=True, padx=8, pady=(8, 0))

        self.empty_label = ctk.CTkLabel(
            self.chat, text="Начни диалог 👋",
            font=("Segoe UI", 15), text_color="#555566"
        )
        self.empty_label.pack(pady=60)

        # ===== Input area =====
        input_wrap = ctk.CTkFrame(self, fg_color="#15151c", corner_radius=16)
        input_wrap.pack(fill="x", padx=12, pady=12)

        self.input = ctk.CTkTextbox(
            input_wrap, height=70, wrap="word",
            font=("Segoe UI", 13),
            fg_color="#1a1a24", text_color="#e8e8f0",
            border_width=0, corner_radius=12
        )
        self.input.pack(side="left", fill="both", expand=True, padx=(8, 4), pady=8)
        self.input.bind("<Return>", self._on_enter)

        self.send_btn = ctk.CTkButton(
            input_wrap, text="➤", width=52, height=52,
            font=("Segoe UI", 20, "bold"), corner_radius=14,
            fg_color="#3b82f6", hover_color="#2563eb",
            command=self.send
        )
        self.send_btn.pack(side="right", padx=(0, 8), pady=8)

    def _scroll_bottom(self):
        try:
            self.chat._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def _kill_empty(self):
        if self.empty_label is not None:
            try:
                self.empty_label.destroy()
            except Exception:
                pass
            self.empty_label = None

    def _add_bubble(self, who, text):
        self._kill_empty()
        is_user = (who == "user")
        row = ctk.CTkFrame(self.chat, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=5)

        bubble = ctk.CTkLabel(
            row, text=text,
            fg_color="#3b82f6" if is_user else "#1f1f2a",
            text_color="white" if is_user else "#e8e8f0",
            corner_radius=16, wraplength=560, justify="left",
            font=("Segoe UI", 13), padx=14, pady=10
        )
        bubble.pack(side="right" if is_user else "left")
        self.after(50, self._scroll_bottom)

    def _add_error(self, text):
        self._kill_empty()
        row = ctk.CTkFrame(self.chat, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=5)
        bubble = ctk.CTkLabel(
            row, text=f"⚠ {text}",
            fg_color="#3a1a1a", text_color="#ff8080",
            corner_radius=16, wraplength=560, justify="left",
            font=("Segoe UI", 12), padx=14, pady=10
        )
        bubble.pack(side="left")
        self.after(50, self._scroll_bottom)

    def _on_enter(self, event):
        if event.state & 0x1:  # Shift+Enter -> перенос строки
            return
        self.send()
        return "break"

    # ---------- send ----------
    def send(self):
        text = self.input.get("1.0", "end").strip()
        if not text:
            return
        if not self._get_key():
            self._ask_settings(first_run=True)
            return

        self.input.delete("1.0", "end")
        self._add_bubble("user", text)
        self.messages.append({"role": "user", "content": text})
        self.send_btn.configure(state="disabled")
        threading.Thread(target=self._request, daemon=True).start()

    def _request(self):
        try:
            url = self._get_url().rstrip("/") + "/chat/completions"
            body = json.dumps({
                "model": self._get_model(),
                "messages": self.messages,
            }).encode()
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", "Bearer " + self._get_key())

            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode())

            answer = data["choices"][0]["message"]["content"]
            self.messages.append({"role": "assistant", "content": answer})
            self.after(0, lambda a=answer: self._add_bubble("ai", a))

        except urllib.error.HTTPError as e:
            err = e.read().decode(errors="ignore")
            msg = f"{e.code}: {err[:400]}"
            self.after(0, lambda m=msg: self._add_error(m))
        except Exception as e:
            msg = str(e)
            self.after(0, lambda m=msg: self._add_error(m))
        finally:
            self.after(0, lambda: self.send_btn.configure(state="normal"))

    # ---------- settings dialog ----------
    def _ask_settings(self, first_run=False):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Настройки API")
        dlg.geometry("480x420")
        dlg.configure(fg_color="#15151c")
        dlg.transient(self)
        dlg.grab_set()

        self.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - 480) // 2
        y = self.winfo_y() + (self.winfo_height() - 420) // 2
        dlg.geometry(f"+{x}+{y}")

        ctk.CTkLabel(
            dlg, text="Настройки API",
            font=("Segoe UI", 18, "bold"), text_color="#e8e8f0"
        ).pack(pady=(20, 4))

        if first_run:
            ctk.CTkLabel(
                dlg, text="Введи API-ключ, чтобы начать",
                font=("Segoe UI", 12), text_color="#8888a0"
            ).pack(pady=(0, 16))

        # Key
        ctk.CTkLabel(
            dlg, text="API Key", font=("Segoe UI", 12),
            text_color="#aaaacc", anchor="w"
        ).pack(fill="x", padx=24)
        key_var = ctk.StringVar(value=self._get_key())
        key_entry = ctk.CTkEntry(
            dlg, textvariable=key_var, show="•", height=38,
            fg_color="#1a1a24", border_width=0, corner_radius=8,
            font=("Segoe UI", 12)
        )
        key_entry.pack(fill="x", padx=24, pady=(4, 12))

        # URL
        ctk.CTkLabel(
            dlg, text="Base URL", font=("Segoe UI", 12),
            text_color="#aaaacc", anchor="w"
        ).pack(fill="x", padx=24)
        url_var = ctk.StringVar(value=self._get_url())
        ctk.CTkEntry(
            dlg, textvariable=url_var, height=38,
            fg_color="#1a1a24", border_width=0, corner_radius=8,
            font=("Segoe UI", 12)
        ).pack(fill="x", padx=24, pady=(4, 12))

        # Model
        ctk.CTkLabel(
            dlg, text="Model", font=("Segoe UI", 12),
            text_color="#aaaacc", anchor="w"
        ).pack(fill="x", padx=24)
        model_var = ctk.StringVar(value=self._get_model())
        ctk.CTkEntry(
            dlg, textvariable=model_var, height=38,
            fg_color="#1a1a24", border_width=0, corner_radius=8,
            font=("Segoe UI", 12)
        ).pack(fill="x", padx=24, pady=(4, 12))

        def save():
            k = key_var.get().strip()
            if not k:
                messagebox.showwarning("API Key", "Введи API-ключ!")
                return
            self.config_data["api_key"] = k
            self.config_data["base_url"] = url_var.get().strip() or DEFAULT_BASE_URL
            self.config_data["model"] = model_var.get().strip() or DEFAULT_MODEL
            self._save_config()
            self.model_label.configure(text=self._get_model())
            dlg.destroy()

        def cancel():
            if first_run and not self._get_key():
                if messagebox.askyesno("Выход", "Без ключа работать не будет. Выйти?"):
                    self.destroy()
                return
            dlg.destroy()

        dlg.protocol("WM_DELETE_WINDOW", cancel)

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(fill="x", padx=24, pady=(8, 20), side="bottom")

        ctk.CTkButton(
            btn_row, text="Сохранить", height=38, corner_radius=8,
            fg_color="#3b82f6", hover_color="#2563eb",
            font=("Segoe UI", 13, "bold"), command=save
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row, text="Отмена", height=38, corner_radius=8,
            fg_color="#2a2a3a", hover_color="#3a3a4a",
            font=("Segoe UI", 13), command=cancel
        ).pack(side="right")

        key_entry.focus_set()


if __name__ == "__main__":
    ChatApp().mainloop()