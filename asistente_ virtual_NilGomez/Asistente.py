import tkinter as tk
from tkinter import scrolledtext, messagebox
import google.generativeai as genai 
import os
from dotenv import load_dotenv
import json
import re

load_dotenv()
API_KEY_SEGURA = os.getenv('API_KEY') 

try:
    with open('servicios.txt', 'r', encoding='utf-8') as f:
        CONTEXTO_PELUQUERIA = f.read()
except FileNotFoundError:
    CONTEXTO_PELUQUERIA = "ERROR: El archivo servicios.txt no fue encontrado. El asistente no puede responder."
    print(CONTEXTO_PELUQUERIA)

JSON_INSTRUCTION = """
IMPORTANTE: TU RESPUESTA FINAL DEBE ESTAR DENTRO DE UN BLOQUE JSON CON LA SIGUIENTE ESTRUCTURA. NO AÑADAS TEXTO ADICIONAL FUERA DEL JSON:
{"respuesta_asistente": "TU TEXTO DE RESPUESTA A LA PREGUNTA DEL CLIENTE"}
"""

if API_KEY_SEGURA:
    try:
        genai.configure(api_key=API_KEY_SEGURA)
        
        MODELO_GLOBAL = genai.GenerativeModel('models/gemini-flash-latest')
        
    except Exception as e:
        MODELO_GLOBAL = None
        MENSAJE_ERROR_CONFIG = f"Error configurando Gemini: {e}"
else:
    MODELO_GLOBAL = None
    MENSAJE_ERROR_CONFIG = "Error de seguridad: La clave API no se encontró."


def obtener_respuesta_gemini(pregunta):
    if MODELO_GLOBAL is None:
        return MENSAJE_ERROR_CONFIG
    
    prompt_completo = f"""
Eres un asistente virtual de la "Barberia GGA".
Usa la siguiente información para responder las preguntas del cliente de forma amable y concisa.
Si la pregunta no tiene que ver con la peluquería, dí amablemente que no puedes ayudar con eso.

--- INFORMACIÓN DE CONTEXTO ---
{CONTEXTO_PELUQUERIA}
---------------------------------

Pregunta del cliente: "{pregunta}"

{JSON_INSTRUCTION}

Respuesta del asistente (dentro del JSON):
"""
    
    try:
        respuesta = MODELO_GLOBAL.generate_content(prompt_completo)
        
        return procesar_respuesta_json(respuesta.text)

    except Exception as e:
        return f"¡Uy! Hubo un error al conectar con la IA: {e}"
    
def procesar_respuesta_json(texto_respuesta):
    try:
        datos_json = json.loads(texto_respuesta)
        return datos_json.get("respuesta_asistente", "Error: No se encontró la clave 'respuesta_asistente' en el JSON.")
        
    except json.JSONDecodeError:
        match = re.search(r'```json\s*(\{.*\})\s*```', texto_respuesta, re.DOTALL)
        if match:
            try:
                datos_json = json.loads(match.group(1))
                return datos_json.get("respuesta_asistente", "Error: No se encontró la clave en el JSON extraído.")
            except json.JSONDecodeError:
                return f"Error: La IA devolvió JSON inválido: {match.group(1)}"
        else:
            return f"ADVERTENCIA: No se pudo extraer el JSON. Texto completo: {texto_respuesta}"


def enviar_pregunta():
    
    pregunta_usuario = campo_pregunta.get() 
    
    if "ERROR" in CONTEXTO_PELUQUERIA:
        mostrar_respuesta(CONTEXTO_PELUQUERIA)
        return
        
    if not pregunta_usuario.strip():
        mostrar_respuesta("Por favor, escribe tu pregunta.")
        return

    campo_pregunta.delete(0, tk.END)
    
    historial_actual = area_respuesta.get(1.0, tk.END).strip()
    nuevo_historial = historial_actual + ("\n\n" + "-"*40 + "\n" if historial_actual else "")
    nuevo_historial += f"Tú: {pregunta_usuario}\n"
    mostrar_respuesta(nuevo_historial, limpiar_antes=True)

    area_respuesta.insert(tk.END, "Asistente: ... pensandomelo ...")
    ventana.update()
    
    respuesta_ia = obtener_respuesta_gemini(pregunta_usuario)

    historial_final = nuevo_historial + f"Asistente: {respuesta_ia}\n"
    mostrar_respuesta(historial_final, limpiar_antes=True)


def mostrar_respuesta(texto, limpiar_antes=True):
    area_respuesta.config(state=tk.NORMAL)
    if limpiar_antes:
        area_respuesta.delete(1.0, tk.END)
    area_respuesta.insert(tk.END, texto)
    area_respuesta.config(state=tk.DISABLED)


ventana = tk.Tk()
ventana.title("💇‍♂️ Asistente de Peluquería Brillo Estelar (Proyecto Final)")
ventana.geometry("600x480")

etiqueta_titulo = tk.Label(ventana, text="Bienvenido. Escribe tu pregunta sobre servicios, precios u horarios.",
                           font=('Arial', 12, 'bold'))
etiqueta_titulo.pack(pady=10)

campo_pregunta = tk.Entry(ventana, width=70, font=('Arial', 10))
campo_pregunta.pack(pady=5, padx=10)
campo_pregunta.bind('<Return>', lambda event=None: enviar_pregunta()) 

boton_enviar = tk.Button(ventana, text="Enviar Consulta 💬", command=enviar_pregunta, font=('Arial', 10, 'bold'),
                         bg='#4CAF50', fg='white')
boton_enviar.pack(pady=10)

area_respuesta = scrolledtext.ScrolledText(ventana, wrap=tk.WORD, width=65, height=18, font=('Arial', 10),
                                           state=tk.DISABLED, bg='#f0f0f0')
area_respuesta.pack(pady=10, padx=10)

if MODELO_GLOBAL is None:
    messagebox.showerror("Error Crítico de Configuración", MENSAJE_ERROR_CONFIG)
    mostrar_respuesta(f"Asistente: [ERROR] No se pudo iniciar el asistente. Revise su clave API o archivo .env. Detalle: {MENSAJE_ERROR_CONFIG}")
else:
    mostrar_respuesta("Asistente: ¡Hola! Soy el Asistente de Peluquería Brillo Estelar. ¿En qué puedo ayudarte hoy?")

ventana.mainloop()