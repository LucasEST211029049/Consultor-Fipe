import tkinter as tk
from tkinter import ttk, messagebox
import requests
import urllib3

# Ignora avisos de SSL para redes com firewall/VPN
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class FipeAppFinal:
    def __init__(self, root):
        self.root = root
        self.root.title("FIPE")
        self.root.geometry("500x620")
        self.root.configure(padx=20, pady=20)

        self.base_url = "https://parallelum.com.br/fipe/api/v1"

        self.marcas_map = {}
        self.modelos_map = {}
        self.anos_map = {}

        self.lista_marcas_orig = []
        self.lista_modelos_orig = []

        self.setup_ui()

    def setup_ui(self):
        style = ttk.Style()
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))

        ttk.Label(self.root, text="Consulta FIPE", style="Header.TLabel").pack(pady=(0, 20))

        # --- Tipo ---
        ttk.Label(self.root, text="1. Selecione o tipo:").pack(anchor="w")
        self.combo_tipo = ttk.Combobox(self.root, values=["carros", "motos", "caminhoes"], state="readonly")
        self.combo_tipo.pack(fill="x", pady=(0, 15))
        self.combo_tipo.bind("<<ComboboxSelected>>", self.get_marcas)

        # --- Marca ---
        ttk.Label(self.root, text="2. Digite a marca:").pack(anchor="w")
        self.combo_marca = ttk.Combobox(self.root, state="disabled")
        self.combo_marca.pack(fill="x", pady=(0, 15))
        self.combo_marca.bind("<<ComboboxSelected>>", self.get_modelos)
        self.combo_marca.bind("<KeyRelease>", lambda e: self.filtrar(e, self.combo_marca, self.lista_marcas_orig))

        # --- Modelo ---
        ttk.Label(self.root, text="3. Digite o modelo:").pack(anchor="w")
        self.combo_modelo = ttk.Combobox(self.root, state="disabled")
        self.combo_modelo.pack(fill="x", pady=(0, 15))
        self.combo_modelo.bind("<<ComboboxSelected>>", self.get_anos)
        self.combo_modelo.bind("<KeyRelease>", lambda e: self.filtrar(e, self.combo_modelo, self.lista_modelos_orig))

        # --- Ano ---
        ttk.Label(self.root, text="4. Selecione o ano:").pack(anchor="w")
        self.combo_ano = ttk.Combobox(self.root, state="disabled")
        self.combo_ano.pack(fill="x", pady=(0, 20))

        # --- Botão ---
        self.btn_buscar = ttk.Button(self.root, text="VER PREÇO ATUALIZADO", command=self.get_resultado_final)
        self.btn_buscar.pack(fill="x", ipady=5)

        # --- Resultado ---
        self.res_frame = ttk.LabelFrame(self.root, text=" Resultado ", padding=15)
        self.res_frame.pack(fill="both", expand=True, pady=(20, 0))
        self.label_valor = ttk.Label(self.res_frame, text="R$ 0,00", font=("Segoe UI", 16, "bold"),
                                     foreground="#2e7d32")
        self.label_valor.pack()
        self.label_detalhes = ttk.Label(self.res_frame, text="", justify="center")
        self.label_detalhes.pack(pady=10)

    def filtrar(self, event, combo, lista_original):
        # Ignora teclas de função para não bugar o cursor
        if event.keysym in ["Down", "Up", "Return", "Escape", "Tab", "Shift_L", "Control_L"]:
            return

        texto = combo.get().lower()

        # Filtra a lista mas NÃO abre o dropdown automaticamente (isso que rouba o foco)
        if texto == "":
            combo['values'] = lista_original
        else:
            nova_lista = [item for item in lista_original if texto in item.lower()]
            combo['values'] = nova_lista

        # Garante que o foco continue no campo e o cursor no final
        combo.focus_set()
        combo.icursor(tk.END)

    def fetch_api(self, endpoint):
        try:
            r = requests.get(f"{self.base_url}/{endpoint}", verify=False, timeout=10)
            return r.json()
        except Exception as e:
            messagebox.showerror("Erro", f"Falha na conexão: {e}")
            return None

    def get_marcas(self, event):
        tipo = self.combo_tipo.get()
        dados = self.fetch_api(f"{tipo}/marcas")
        if dados:
            self.marcas_map = {m['nome']: m['codigo'] for m in dados}
            self.lista_marcas_orig = sorted(list(self.marcas_map.keys()))
            self.combo_marca.config(state="normal", values=self.lista_marcas_orig)
            self.combo_marca.set("")
            self.combo_marca.focus_set()  # Já foca na marca pra você

    def get_modelos(self, event):
        nome_marca = self.combo_marca.get()
        if nome_marca not in self.marcas_map: return
        tipo = self.combo_tipo.get()
        m_id = self.marcas_map[nome_marca]
        dados = self.fetch_api(f"{tipo}/marcas/{m_id}/modelos")
        if dados:
            self.modelos_map = {mod['nome']: mod['codigo'] for mod in dados['modelos']}
            self.lista_modelos_orig = sorted(list(self.modelos_map.keys()))
            self.combo_modelo.config(state="normal", values=self.lista_modelos_orig)
            self.combo_modelo.set("")
            self.combo_modelo.focus_set()

    def get_anos(self, event):
        nome_modelo = self.combo_modelo.get()
        if nome_modelo not in self.modelos_map: return
        tipo = self.combo_tipo.get()
        m_id = self.marcas_map[self.combo_marca.get()]
        mod_id = self.modelos_map[nome_modelo]
        dados = self.fetch_api(f"{tipo}/marcas/{m_id}/modelos/{mod_id}/anos")
        if dados:
            self.anos_map = {a['nome']: a['codigo'] for a in dados}
            self.combo_ano.config(state="readonly", values=list(self.anos_map.keys()))
            self.combo_ano.set("")
            self.combo_ano.focus_set()

    def get_resultado_final(self):
        try:
            tipo = self.combo_tipo.get()
            m_id = self.marcas_map[self.combo_marca.get()]
            mod_id = self.modelos_map[self.combo_modelo.get()]
            ano_id = self.anos_map[self.combo_ano.get()]
            res = self.fetch_api(f"{tipo}/marcas/{m_id}/modelos/{mod_id}/anos/{ano_id}")
            if res:
                self.label_valor.config(text=res['Valor'])
                info = f"{res['Modelo']}\nRef: {res['MesReferencia']}\nCombustível: {res['Combustivel']}"
                self.label_detalhes.config(text=info)
        except:
            messagebox.showwarning("Aviso", "Selecione opções válidas da lista.")


if __name__ == "__main__":
    root = tk.Tk()
    app = FipeAppFinal(root)
    root.mainloop()