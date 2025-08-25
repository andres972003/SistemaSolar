class MpptController:
    """
    Controlador de seguimiento del punto de máxima potencia (MPPT)
    utilizando el algoritmo Perturbar y Observar (P&O) con la lógica corregida.
    """
    def __init__(self, v_ref_initial=430.0, v_ref_step=0.2, v_ref_min=0.0, v_ref_max=500.0):
        # Estado del controlador
        self.Vold = 0.0
        self.Pold = 0.0
        self.Vref = v_ref_initial
        
        # Parámetros de configuración
        self.v_ref_step = v_ref_step
        self.v_ref_min = v_ref_min
        self.v_ref_max = v_ref_max
        self.first_run = True

    def calculate_vref(self, Vap, I):
        """
        Calcula el nuevo Vref usando la lógica P&O estándar y funcional.
        """
        # En el primer paso, solo inicializa los valores y retorna el Vref inicial
        if self.first_run:
            self.Vold = Vap
            self.Pold = Vap * I
            self.first_run = False
            return self.Vref

        # 1. Calcular nueva potencia y los cambios (delas)
        Pnew = Vap * I
        dV = Vap - self.Vold
        dP = Pnew - self.Pold
        
        # 2. Lógica estándar del algoritmo Perturbar y Observar
        if dP > 0:
            # Si la potencia aumenta, seguir perturbando en la misma dirección
            if dV > 0:
                self.Vref += self.v_ref_step
            else:
                self.Vref -= self.v_ref_step
        elif dP < 0:
            # Si la potencia disminuye, revertir la dirección de la perturbación
            if dV > 0:
                self.Vref -= self.v_ref_step
            else:
                self.Vref += self.v_ref_step
        # Si dP es 0, no se realiza ningún cambio en Vref

        # 3. Limitar el voltaje de referencia para evitar que se salga de rango
        self.Vref = max(self.v_ref_min, min(self.Vref, self.v_ref_max))

        # 4. Actualizar el estado para la próxima iteración
        self.Vold = Vap
        self.Pold = Pnew

        return self.Vref