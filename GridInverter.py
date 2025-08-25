import math

class GridConnectedInverter:
    """
    Ejemplo de clase que integra:
      - Control de tensión DC (PI)
      - Control de corriente en ejes dq (PI desacoplado)
      - Cálculo de potencia P y Q
    Siguiendo la idea del diagrama:
      1) "Power control loop" para Vdc.
      2) "Current control loop" + desacople.
    """

    def __init__(self, fn=60, Tn=110, Vdcref=429.0):
        # Parámetros nominales
        self.fn = fn             # Frecuencia nominal (Hz)
        self.Tn = Tn             # Tensión nominal AC (ej. 110 V en eje d)
        self.Vdcref = Vdcref     # Tensión de referencia del bus DC

        # >>> 1) Ganancias del PI de Vdc ("Power control loop")
        # Ajusta según tu sintonía en continuo o discreto
        self.Kp_vdc = 0.008 #0.4069
        self.Ki_vdc = 0.016 #0.3871
        # Integrador del control de Vdc
        self.I_int_vdc = 0.0

        # >>> 2) Ganancias y estados del control de corriente inversor
        # Ejemplo de control "PI" implementado como lazo discreto simple
        # con la función control3(...) que tú mismo definiste
        self.E7 = 0.0; self.y4 = 0.0  # Para eje d
        self.E9 = 0.0; self.y5 = 0.0  # Para eje q

        # Estados de la corriente medida en el inversor
        self.Idi = 0.0
        self.Iqi = 0.0
        # Estados atrasados (para la función "inductor")
        self.Idi1 = 0.0
        self.Iqi1 = 0.0

    # --------------------------------------------------
    # Bloque: Control PI "genérico" de Vdc
    # --------------------------------------------------
    def controlvdc_PI(self, error, I_int_prev, Kp, Ki, Ts,
                      I_int_min=-10.0, I_int_max=10.0):
        """
        Implementa un PI sencillo en tiempo discreto:
          u[k] = Kp*e[k] + Ki * (integrador)
          integrador[k] = integrador[k-1] + e[k]*Ts
        con saturación del integrador entre I_int_min y I_int_max.
        """
        I_int = I_int_prev + error * Ts
        # Evitar integrador excesivo
        I_int = max(min(I_int, I_int_max), I_int_min)

        # Salida de control
        u = Kp * error + Ki * I_int
        return u, I_int

    # --------------------------------------------------
    # Bloque: Control PI de Corriente (Eje d o q)
    # --------------------------------------------------
    def control3(self, E, E_prev, y_prev):
        """
        Ejemplo de tu control discreto para la corriente:
           y[k] = 0.09 * e[k] + 0.2 * e[k-1] + y[k-1]
        Ajusta las ganancias a tus necesidades reales.
        """
        y = 0.09 * E + 0.2 * E_prev + y_prev
        return y

    # --------------------------------------------------
    # Bloque: Desacople (decoupledC)
    # --------------------------------------------------
    def decoupledC(self, Md, Mq, Wg, Id, Iq):
        """
        Aplica el término de desacople:
          Ud = Md - (Iq * Wg * Ls)
          Uq = Mq + (Id * Wg * Ls)
        """
        Ls = 5e-3
        Ud1 = Md - (Iq * Wg * Ls)
        Uq1 = Mq + (Id * Wg * Ls)

        # Evitar valores negativos o muy pequeños
        Ud = Ud1 if Ud1 > 1e-6 else 1e-6
        Uq = Uq1 if Uq1 > 1e-6 else 1e-6
        return Ud, Uq

    # --------------------------------------------------
    # Bloque: Modelo del inductor + lazo interno
    # --------------------------------------------------
    def inductor(self, Vtd, Vtq, VdG, VqG, wt, Idi1, Iqi1):
        """
        Aproxima la dinámica del inductor Ls en el inversor:
          xd = Vtd - VdG + Iq * Ls * wt
          Idi[n+1] = ...
        """
        Ls = 5e-3
        xd = Vtd - VdG + (Iqi1 * Ls * wt)
        Ud1 = (Idi1 * 0.9) + (0.2 * xd)

        xq = Vtq - VqG - (Idi1 * Ls * wt)
        Uq1 = (Iqi1 * 0.9) + (0.2 * xq)

        # Evitar valores negativos
        Ud = Ud1 if Ud1 > 1e-6 else 1e-6
        Uq = Uq1 if Uq1 > 1e-6 else 1e-6

        return Ud, Uq

    # --------------------------------------------------
    # Bloque principal: step()
    # --------------------------------------------------
    def step(self, Vdc, Vdi, Vqi, theta, Iqg, sample_time):
        """
        Un paso de simulación:
          - 'Vdc': tensión medida en el bus DC
          - 'Vdi', 'Vqi': tensiones en el eje d-q del inversor
          - 'theta': velocidad angular o fase (ej. wt)
          - 'Iqg': alguna corriente externa o de la carga
          - 'sample_time': periodo de muestreo
        Devuelve:
          Pw, Pq: Potencias activa y reactiva
          self.Idi, self.Iqi: corrientes de salida del inversor
          Vdt: tensión de control en eje d
          Idiref: referencia de corriente en d
        """

        # ---------------------------
        # 1) Control de Vdc ("Power control loop")
        #    => genera la referencia de corriente Id*
        # ---------------------------
        Evdc = self.Vdcref - Vdc
        Mvdc, self.I_int_vdc = self.controlvdc_PI(
            Evdc, self.I_int_vdc,
            self.Kp_vdc, self.Ki_vdc,
            sample_time
        )
        # En tu diagrama, la salida del PI de Vdc se traduce en I*d (o P->I*d).
        # Aquí lo simplificamos a:
        #Idiref = Mvdc
        # Ejemplo: se podría restar Iqg si tuvieras otra topología:
        Idiref = Iqg - Mvdc
        # pero en tu caso lo dejas como Idiref = Mvdc

        # (Opcional) Si quieres inyectar Q=0, fijas Iqiref=0
        Iqiref = 0.0

        # ---------------------------
        # 2) Lazo de corriente en eje d
        # ---------------------------
        E6 = Idiref - self.Idi
        Mdi = self.control3(E6, self.E7, self.y4)
        self.E7, self.y4 = E6, Mdi

        # ---------------------------
        # 3) Lazo de corriente en eje q
        # ---------------------------
        E8 = Iqiref - self.Iqi
        Mqi = self.control3(E8, self.E9, self.y5)
        self.E9, self.y5 = E8, Mqi

        # ---------------------------
        # 4) Desacople (decoupledC)
        #    => genera tensiones de control Vdt, Vqt
        # ---------------------------
        Vdt, Vqt = self.decoupledC(Mdi, Mqi, theta, self.Idi, self.Iqi)

        # ---------------------------
        # 5) "Modelo" del inductor
        #    => calcula nuevas corrientes Idi, Iqi
        # ---------------------------
        Idi_new, Iqi_new = self.inductor(Vdt, Vqt, Vdi, Vqi, theta,
                                         self.Idi1, self.Iqi1)
        self.Idi = Idi_new
        self.Iqi = Iqi_new
        self.Idi1 = Idi_new
        self.Iqi1 = Iqi_new

        # ---------------------------
        # 6) Cálculo de potencia (P, Q)
        #    P = v_d * i_d + v_q * i_q
        #    Q = v_d * i_q - v_q * i_d
        # ---------------------------
        Pw = (self.Idi * Vdi) + (self.Iqi * Vqi)
        Pq = (self.Idi * Vqi) - (Vdi * self.Iqi)

        # Retornamos variables de interés
        return Pw, Pq, self.Idi, self.Iqi, Vdt, Idiref
