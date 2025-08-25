import numpy as np
from Transformadas import Transformadas

class RedTrifasica:
    def __init__(self, v_nominal=110.0, f_nominal=60.0):
        # Parámetros nominales de la red
        self.v_nominal = v_nominal
        self.f_nominal = f_nominal
        
        # Estado del bus: amplitud y frecuencia
        self.amplitud = v_nominal
        self.frecuencia = f_nominal
        
        # Potencia neta conectada al bus (activa en W, reactiva en VAR)
        self.net_active = 0.0
        self.net_reactive = 0.0
        
        # Coeficientes de droop
        self.k_f = 0.0001  # Hz por cada kW
        self.k_v = 0.0005  # V por cada kVAR
        
        # Instancia del PLL (que aplica Clarke, LPF, VCO, Park, etc.)
        self.pll = Transformadas()
        self.Vq_prev_pll = 0.0
        
        # Históricos (opcional para análisis interno)
        self.t_hist = []
        self.va_hist = []
        self.vb_hist = []
        self.vc_hist = []
        self.valpha_hist = []
        self.vbeta_hist = []
        self.vd_hist = []
        self.vq_hist = []
        self.fn_hist = []
        self.netP_hist = []
        self.netQ_hist = []

    def actualizar_droop(self):
        """
        Actualiza la frecuencia y la amplitud del bus en función de la potencia inyectada.
        """
        self.frecuencia = self.f_nominal - self.k_f * (self.net_active / 1000.0)
        self.amplitud = self.v_nominal - self.k_v * (self.net_reactive / 1000.0)

    def generar_senal_trifasica(self, t):
        """
        Genera las tres fases de la señal AC a partir de la amplitud y frecuencia actuales.
        """
        w = 2 * np.pi * self.frecuencia
        va = self.amplitud * np.cos(w * t)
        vb = self.amplitud * np.cos(w * t - 2 * np.pi / 3)
        vc = self.amplitud * np.cos(w * t - 4 * np.pi / 3)
        return va, vb, vc

    def step(self, t, Pw, Pq):
        """
        Actualiza la dinámica del bus para el instante t con paso dt.
        Se actualiza el droop, se genera la señal trifásica y se aplica el PLL.
        """
        self.inyectar_potencia(Pw,Pq)
        self.actualizar_droop()
        va, vb, vc = self.generar_senal_trifasica(t)
        Valpha, Vbeta, theta, Vq_out, Vd_out, Fsys = self.pll.aplicar_transformadas([va, vb, vc], self.Vq_prev_pll)
        self.Vq_prev_pll = Vq_out

        # Guardar históricos para análisis (opcional)
        """     self.t_hist.append(t)
                self.va_hist.append(va)
                self.vb_hist.append(vb)
                self.vc_hist.append(vc)
                self.valpha_hist.append(Valpha)
                self.vbeta_hist.append(Vbeta)
                self.vd_hist.append(Vd_out)
                self.vq_hist.append(Vq_out)
                self.fn_hist.append(Fsys)
                self.netP_hist.append(self.net_active)
                self.netQ_hist.append(self.net_reactive)
        """
        return va, vb, vc
    
    def inyectar_potencia(self, potencia_activa, potencia_reactiva):
        """
        Recibe la potencia inyectada al bus.
        """
        self.net_active = potencia_activa
        self.net_reactive = potencia_reactiva
