# boost_converter.py

class BoostConverter:
    """
    Representa el convertidor elevador DC/DC del script monolítico.
    Conserva la lógica original y los parámetros fijos.
    """
    def __init__(self):
        # Parámetros físicos, fijos como en el original
        self.L = 1.25e-3
        self.rL = 0.22
        self.C = 470e-6

    def dc_control(self, Vref, Vp):
        """
        Calcula el ciclo de trabajo (duty cycle).
        Lógica idéntica a la función 'dcctrl' original.
        No incluye la verificación de Vref == 0.
        """
        # La división por cero es posible si Vref es 0, como en el original
        u = (1 - Vp / Vref) 
        u = round(max(0.05, min(u, 0.95)),3)
        return u
    
    def update_inductor(self, Vp_actual, iL_actual, D_actual, Vdc_actual, step):
        """
        Calcula la nueva corriente del inductor para un paso de tiempo.
        Lógica idéntica a la función 'PlantaIL' original.
        """
        diL_dt_actual = (Vp_actual - self.rL * iL_actual - (1.0 - D_actual) * Vdc_actual) / self.L
        iL_nuevo = iL_actual + diL_dt_actual * step
        return iL_nuevo

    def update_capacitor(self, ic, t_sample, Vdc_current):
        """
        Calcula la nueva tensión del capacitor del bus DC.
        Lógica idéntica a la función 'PlantaRC' original.
        """
        Vdc_new = Vdc_current + (ic / self.C) * t_sample
        if Vdc_new <= 0: Vdc_new = 1e-6
        return Vdc_new