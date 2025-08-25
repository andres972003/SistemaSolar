 # sistema_solar.py
import pandas as pd
import json
import time
import csv

# Clases nuevas que replican el código monolítico
from panel_solar import SolarPanel
from mppt_controller import MpptController
from boost_converter import BoostConverter

# Clases que ya tenías
from GridInverter import GridConnectedInverter
from Transformadas import Transformadas
from RedTrifasica import RedTrifasica
from mqtt import MQTTClient

class SistemaSolar:
    def __init__(self, NPaneles=12, NParalelos=3):
        # Inicialización de todos los componentes
        self.panel = SolarPanel()
        self.mppt = MpptController()
        self.boost = BoostConverter()
        self.inversor = GridConnectedInverter(Vdcref=420)
        self.transformadas = Transformadas()
        self.red = RedTrifasica()
        self.mqtt_client = MQTTClient(client_id="",username="",password="",host="192.168.0.13",port=1883)
        
        # Parámetros de la simulación
        self.NPaneles = NPaneles
        self.NParalelos = NParalelos
        self.sample_time = 0.001

        # Contexto para el estado de la simulación
        self.datos = []

        self.contexto = {
            "Duracion":0.0,
            "pos": 0,
            "time": 0.0,
            "V_pv": 26.0,    # Tensión del panel [V]
            "I_pv": 5.0,    # Corriente del panel [A]
            "V_array": 0.0, # Tensión del arreglo [V]
            "P_array": 0.0, # Potencia del arreglo [W]
            "Im_pv":0.0,
            "V_ref": 420.0, # Referencia MPPT [V]
            "duty_cycle": 0.5,
            "V_dc": 300.0,  # Tensión del bus [V]
            "I_inv": 0.0,   # Corriente del inversor [A]
            "Idi": 0.0,     # Corriente d del inversor [A]
            "Iqi": 0.0,     # Corriente q del inversor [A]
            "theta0": 0.0,  # Ángulo PLL [rad]
            "Vdi": 110.0,   # Tensión d de red [V]
            "Vqi": 0.0,     # Tensión q de red [V]
            "Fsys": 60.0,   # Frecuencia [Hz]
            "Pw": 0.0,      # Potencia activa [W]
            "Pq": 0.0,       # Potencia reactiva [VAR]
            "iL_boost": 0.0
        }

    def ejecutar(self, tiempo_simulacion=2600):
        ctx = self.contexto
        
        # Conexión y suscripción MQTT
        self.mqtt_client.connect("192.168.0.13", 1883)
        self.mqtt_client.loop_start()
        time.sleep(1); print("estado: conectado")
        
        self.mqtt_client.subscribe("n8n/server")
        self.mqtt_client.subscribe("n8n/recurso") # <-- Suscripción añadida
        
        time.sleep(1); print("estado: suscrito")

        try:
            df = pd.read_excel('Solar.xlsx', sheet_name=0)
            num_rows = len(df)
            print(f"Datos de irradiancia/temperatura cargados: {num_rows} registros.")
        except FileNotFoundError:
            print("Advertencia: No se encontró 'Solar.xlsx'.")
            return

        print("estado: inicio de simulación")

        while ctx["time"] < tiempo_simulacion:
            try:
                start = time.time() # Inicia el contador de tiempo real

                current_index = int(ctx["pos"])
                current_row = df.iloc[current_index]
                if current_index >= len(df):
                    print("Fin de datos de viento. Terminando simulación.")
                    break  # o return

                ctx["G"] = float(round(current_row['G'],1))
                ctx["T"] = float(round(current_row['T'],1))

                """                     if int(ctx["pos"]) < 3:
                        ctx["G"] = 1200
                        ctx["T"] = 298
                    else:
                        ctx["G"] = 1000
                        ctx["T"] = 298 """

                if self.mqtt_client.result.get("solar") == 1:

                    # --- INICIA CÓDIGO CORREGIDO ---

                    # 1. Preparamos las variables de estado como en el monolítico
                    #    El voltaje (V_pv) viene del paso anterior. Las corrientes (I, Im) empiezan en cero.
                    I_prev_para_calculo = 0.0
                    Im_prev_para_calculo = 0.0
                    V_persistente = ctx["V_pv"] # Usamos el voltaje que SÍ persistió

                    # 2. Secuencia de llamadas idéntica al monolítico
                    Iph = round(self.panel.photon_current(ctx["G"], ctx["T"]),3)
                    Irs = round(self.panel.reverse_saturation_current(ctx["T"]),3)
                    Io  = round(self.panel.saturation_current(Irs, ctx["T"]),3)
                    Ish = round(self.panel.shunt_current(V_persistente, I_prev_para_calculo),3)
                    I_new = round(self.panel.panel_current(Iph, Ish, Im_prev_para_calculo),3)
                    Im_new = round(self.panel.diode_current(V_persistente, I_new, Io, ctx["T"]),3)

                    V_new = round(I_new * 3.59, 3)

                    # 3. Actualizamos el estado para la SIGUIENTE iteración
                    #    El nuevo voltaje PERSISTE. Las corrientes se guardan para los otros
                    #    módulos, pero el panel las tratará como 0 en el siguiente paso.
                    ctx["V_pv"] = V_new
                    ctx["I_pv"] = I_new
                    ctx["Im_pv"] = Im_new # Opcional si no la usas en otro lado
                                        
                    # --- Cálculo Array ---
                    ctx["V_array"] = round(ctx["V_pv"] * self.NPaneles,3)
                    ctx["I_array"] = round(ctx["I_pv"] * self.NParalelos,3)
                    ctx["P_array"] = round(ctx["V_array"] * ctx["I_array"],3)
                    
                    ctx["V_ref"] = self.mppt.calculate_vref(ctx["V_array"], ctx["I_array"])
                    
                    ctx["duty_cycle"] = self.boost.dc_control(ctx["V_ref"], ctx["V_array"])
                    
                    iL_new = self.boost.update_inductor(
                        ctx["V_array"], ctx["iL_boost"], ctx["duty_cycle"], ctx["V_dc"], self.sample_time
                    )
                    ctx["iL_boost"] = iL_new

                    ic = iL_new - ctx["Idi"]
                    V_dc_new = self.boost.update_capacitor(ic, self.sample_time, ctx["V_dc"])
                    ctx["V_dc"] = V_dc_new
                    
                    # 6. Modelo de red y PLL
                    (ctx["Pw"], ctx["Pq"], ctx["Idi"], ctx["Iqi"], _, ctx["Idiref"]) = self.inversor.step(ctx["V_dc"], ctx["Vdi"], ctx["Vqi"], ctx["theta0"], ctx["I_array"], self.sample_time)

                    Va, Vb, Vc = self.red.step(ctx["time"], ctx["Pw"], ctx["Pq"])
                    #Va, Vb, Vc = self.red.step(ctx["time"], 0,0)

                    (_, _, ctx["theta0"], ctx["Vqi"], ctx["Vdi"], ctx["Fsys"]) = self.transformadas.aplicar_transformadas([Va, Vb, Vc], ctx["Vqi"])
                    
                    # 7. Actualizar tiempo de simulación y duración
                    ctx["time"] = round(ctx["time"] + self.sample_time, 3)
                    ctx["Duracion"] += (time.time() - start)
                    lectura = self.mqtt_client.recurso.get("recurso", 0) 

                    self.datos.append([
                                        ctx["time"], ctx["V_pv"], ctx["I_pv"], 
                                        ctx["V_array"], ctx["P_array"], ctx["V_ref"],
                                        ctx["duty_cycle"], ctx["V_dc"],
                                        ctx["Pw"], ctx["Pq"], ctx["Idi"], ctx["Iqi"],ctx["Vdi"], ctx["Vqi"]
                                    ])
                    #Iph=0.0;Irs=0.0;Io=0.0;Ish=0.0;#I=0.0;Im=0.0

                    if ctx["Duracion"] >= 5 and lectura == 1:
                        
                        ctx["Duracion"] = 0.0 
                        lectura = 0.0
                        ctx["pos"] += 1

                        payload = {
                            "timestamp": time.time(),
                            "estado": "online",
                            
                            "activa_Pw": ctx["Pw"]/1000,
                            "activa_Pq": ctx["Pq"]/1000,
                            
                            "V_array": ctx["V_array"],
                            "P_array": ctx["P_array"] ,
                            "V_ref": ctx["V_ref"],
                            "duty_cycle": ctx["duty_cycle"],
                            
                            "d_ref_Idiref": ctx["Idiref"],
                            "d_Id": ctx["Idi"],
                            "q_Iq": ctx["Iqi"],
                        
                            "voltaje_dc": ctx["V_dc"]
                        }
                        payload_json_string = json.dumps(payload, indent=2)
                        self.mqtt_client.publish("Generacion/solar1/telemetria", payload_json_string)
                        print(f"G: {ctx['G']}, T: {ctx['T']},Pw: {ctx['Pw']/1000} -> Publicado")
                        #print(Iph,Irs,Io,Ish,I_new,Im_new)
                        #print(f"V: {ctx['V_array']}, I: {ctx['I_array'] }")
                        #print(f"Vref: {ctx['V_ref']}")
                        #print(f"Duty: {ctx['duty_cycle']}")
                        #print(f"Vdc: {ctx['V_dc']},IL_boost: {ctx['iL_boost']}")

                else:
                    print("Simulación en pausa. Esperando señal de arranque (solar:1)...")
                    time.sleep(1)
            
            except Exception as e:
                print(f"Error en t={ctx['time']:.3f}s: {e}")
                break
       
        header = [ "time", "V_pv", "I_pv", "V_array", "P_array", "V_ref",
            "duty_cycle", "V_dc", "Pw", "Pq", 
            "Idi", "Iqi","Vd","Vq"]

        with open("resultadosSolar.csv", "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(self.datos)

        self.mqtt_client.loop_stop()
        print("Simulación finalizada.")


if __name__ == "__main__":
    sistema = SistemaSolar()
    sistema.ejecutar()