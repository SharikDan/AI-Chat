import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import json
import threading
import urllib.request
import urllib.error

# ===== ВСТАВЬ СВОЙ API-КЛЮЧ СЮДА (можно оставить пустым и ввести в окне) =====
DEFAULT_API_KEY = ""
DEFAULT_BASE_URL = "https://api.openai.com/v1"   # OpenRouter: https://openrouter.ai/api/v1
DEFAULT_MODEL    = "gpt-4o-mini"
# ============================================================================


class ChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Chat")
        self.root.geometry("820x620")
        self.messages = []
        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=6)
        top.pack(fill=tk.X)

        ttk.Label(top, text="API Key:").pack(side=tk.LEFT)
        self.key_var = tk.StringVar(value=DEFAULT_API_KEY)
        ttk.Entry(top, textvariable=self.key_var, width=28, show="*").pack(side=tk.LEFT, padx=4)

        ttk.Label(top, text="URL:").pack(side=tk.LEFT)
        self.url_var = tk.StringVar(value=DEFAULT_BASE_URL)
        ttk.Entry(top, textvariable=self.url_var, width=26).pack(side=tk.LEFT, padx=4)

        ttk.Label(top, text="Model:").pack(side=tk.LEFT)
        self.model_var = tk.StringVar(value=DEFAULT_MODEL)
        ttk.Entry(top, textvariable=self.model_var, width=16).pack(side=tk.LEFT, padx=4)

        self.chat = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, state=tk.DISABLED)
        self.chat.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        bottom = ttk.Frame(self.root, padding=6)
        bottom.pack(fill=tk.X)

        self.input = tk.Text(bottom, height=3, wrap=tk.WORD)
        self.input.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.input.bind("<Return>", self._on_enter)

        self.send_btn = ttk.Button(bottom, text="Send", command=self.send)
        self.send_btn.pack(side=tk.RIGHT, padx=6)

    def _on_enter(self, event):
        if event.state & 0x1:  # Shift+Enter -> перенос строки
            return
        self.send()
        return "break"

    def _append(self, who, text):
        self.chat.configure(state=tk.NORMAL)
        self.chat.insert(tk.END, f"{who}: {text}\n\n")
        self.chat.see(tk.END)
        self.chat.configure(state=tk.DISABLED)

    def send(self):
        text = self.input.get("1.0", tk.END).strip()
        if not text:
            return
        if not self.key_var.get().strip():
            messagebox.showwarning("API Key", "Введи API-ключ!")
            return
        self.input.delete("1.0", tk.END)
        self._append("You", text)
        self.messages.append({"role": "user", "content": text})
        self.send_btn.config(state=tk.DISABLED)
        threading.Thread(target=self._request, daemon=True).start()

    def _request(self):
        try:
            url = self.url_var.get().rstrip("/") + "/chat/completions"
            body = json.dumps({
                "model": self.model_var.get().strip(),
                "messages": self.messages,
            }).encode()
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", "Bearer " + self.key_var.get().strip())

            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode())

            answer = data["choices"][0]["message"]["content"]
            self.messages.append({"role": "assistant", "content": answer})
            self.root.after(0, lambda a=answer: self._append("AI", a))

        except urllib.error.HTTPError as e:
            err = e.read().decode(errors="ignore")
            msg = f"{e.code}: {err[:600]}"
            self.root.after(0, lambda m=msg: self._append("Error", m))
        except Exception as e:
            msg = str(e)
            self.root.after(0, lambda m=msg: self._append("Error", m))
        finally:
            self.root.after(0, lambda: self.send_btn.config(state=tk.NORMAL))


if __name__ == "__main__":
    root = tk.Tk()
    ChatApp(root)
    root.mainloop()