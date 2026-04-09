import tkinter as tk
from tkinter import ttk, messagebox
import requests
import urllib3
import json
from google import genai
import os
from dotenv import load_dotenv
load_dotenv()

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- 1. CONFIGURAÇÃO DA IA ---

api_key = os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=api_key)

class FipeAppFinal:
    def __init__(self, root):
        self.root = root
        self.root.title("FIPE + IA Fenabrave")
        self.root.geometry("500x700")  # Altura levemente maior para caber a explicação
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

        ttk.Label(self.root, text="Consulta FIPE + IA", style="Header.TLabel").pack(pady=(0, 20))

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

        # O wraplength=450 garante que a explicação da IA não corte nas bordas da janela
        self.label_detalhes = ttk.Label(self.res_frame, text="", justify="center", wraplength=450)
        self.label_detalhes.pack(pady=10)

    def filtrar(self, event, combo, lista_original):
        if event.keysym in ["Down", "Up", "Return", "Escape", "Tab", "Shift_L", "Control_L"]:
            return

        texto = combo.get().lower()

        if texto == "":
            combo['values'] = lista_original
        else:
            nova_lista = [item for item in lista_original if texto in item.lower()]
            combo['values'] = nova_lista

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
            self.combo_marca.focus_set()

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

    # --- 2. FUNÇÃO DA IA COM EXPLICAÇÃO ---
    def classificar_fenabrave(self, marca, modelo):
        prompt = f"""
        Você é um auditor especialista da FENABRAVE.
        Sua função é classificar o veículo abaixo no seu segmento oficial correto e explicar o porquê.

        VEÍCULO A SER CLASSIFICADO:
        - Marca: {marca}
        - Modelo: {modelo}

        REGRAS DE CLASSIFICAÇÃO FENABRAVE:
        - Hatch Pequeno: Carros curtos de entrada. Ex: Kwid, Mobi, Gol, Onix, HB20, Celta.
        - Hatch Médio: Hatches maiores e potentes. Ex: Golf, Cruze Sport6, Polo, Peugeot 308.
        - Sedan Compacto: Sedans derivados de hatches pequenos. Ex: Prisma, Voyage, Cronos, Virtus, City.
        - Sedan Médio: Sedans de porte familiar. Ex: Corolla, Civic, Cruze, Jetta, Sentra.
        - Sedan Grande: Sedans executivos longos. Ex: Accord, Camry, Azera, Fusion.
        - SUV Compacto: Utilitários esportivos urbanos. Ex: Renegade, Creta, HR-V, Kicks, Tracker, Nivus.
        - SUV Médio: Utilitários maiores. Ex: Compass, Taos, Corolla Cross, Tiguan, Equinox.
        - SUV Grande: Utilitários de 7 lugares ou chassi. Ex: SW4, Trailblazer, Commander, Pajero.
        - Picape Pequena: Derivadas de carros de passeio. Ex: Strada, Saveiro, Montana (antiga).
        - Picape Média/Grande: Chassi longo e pesadas. Ex: Hilux, S10, Ranger, Amarok, Toro, Ram.
        - Esportivo: Alta performance, coupes. Ex: Mustang, Camaro, Porsche 911, Audi TT.
        - Van/Utilitário: Furgões e carga. Ex: Fiorino, Sprinter, Ducato, Kangoo, Master.
        - Elétrico: Combustível elétrico. Ex: BYD

        Se for marca de altíssimo luxo (Ex: BMW, Mercedes, Audi, Land Rover) mesmo que seja SUV, classifique como "Premium/Luxo".

        Retorne EXCLUSIVAMENTE um objeto JSON válido, sem marcação markdown, com as seguintes chaves exatas:
        "raciocinio": "Uma explicação direta (máximo 2 frases) sobre o porte e as características do carro que justificam a categoria."
        "categoria": "O nome da categoria oficial."
        """
        try:
            resposta = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt
            )

            # Limpa o texto caso o modelo envie as aspas de bloco de código do Markdown
            texto_limpo = resposta.text.replace('```json', '').replace('```', '').strip()

            # Converte a resposta em um dicionário estruturado
            dados = json.loads(texto_limpo)
            return dados.get("raciocinio", "Explicação indisponível."), dados.get("categoria", "Não classificado")

        except Exception as e:
            print(f"Erro na IA: {e}")
            return "Erro de conexão.", "Classificação Indisponível"

    def get_resultado_final(self):
        try:
            tipo = self.combo_tipo.get()
            m_id = self.marcas_map[self.combo_marca.get()]
            mod_id = self.modelos_map[self.combo_modelo.get()]
            ano_id = self.anos_map[self.combo_ano.get()]

            res = self.fetch_api(f"{tipo}/marcas/{m_id}/modelos/{mod_id}/anos/{ano_id}")

            if res:
                self.label_valor.config(text=res['Valor'])

                self.label_detalhes.config(text="Analisando características e segmento com IA...")
                self.root.update()

                marca_fipe = res['Marca']
                modelo_fipe = res['Modelo']

                # Desempacota os dois valores retornados pela função da IA
                explicacao, segmento = self.classificar_fenabrave(marca_fipe, modelo_fipe)

                # Monta a formatação final na tela
                info = (
                    f"{res['Modelo']}\n"
                    f"Ref: {res['MesReferencia']} | Combustível: {res['Combustivel']}\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"🏆 Segmento: {segmento}\n"
                    f"🧠 Análise da IA: {explicacao}"
                )
                self.label_detalhes.config(text=info)

        except Exception as e:
            messagebox.showwarning("Aviso", "Selecione opções válidas da lista ou verifique a conexão.")


if __name__ == "__main__":
    root = tk.Tk()
    app = FipeAppFinal(root)
    root.mainloop()