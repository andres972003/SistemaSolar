# panel_solar.py
import math

class SolarPanel:
    """
    Una clase de panel solar diseñada para ser usada de forma procedural.

    Contiene los parámetros físicos y expone cada ecuación como un método
    separado, forzando al script principal a gestionar el estado y la
    secuencia de llamadas, replicando el estilo del código monolítico.
    """
    def __init__(self):
        # Parámetros físicos del panel encapsulados en la clase
        self.Isc, self.Ki, self.Voc = 8.21, 0.0032, 32.9
        self.Ns, self.Rs, self.Rsh = 54, 0.221, 415.405
        self.n, self.q, self.K = 1.3, 1.6e-19, 1.38e-23
        self.Eg0, self.Tn = 1.1, 298

    def photon_current(self, G, T): #Iph
        """Calcula la fotocorriente (Iph)."""
        return (G / 1000) * (self.Isc - (self.Ki * (T - self.Tn)))

    def reverse_saturation_current(self, T): #Irs 
        """Calcula la corriente de saturación inversa (Irs)."""
        denominator = self.n * self.Ns * self.K * T
        exponent = self.q * self.Voc / max(denominator, 1e-12)
        return self.Isc / max(math.exp(min(exponent, 700)) - 1, 1e-9)

    def saturation_current(self, Irs, T): #Io
        """Calcula la corriente de saturación del diodo (Io)."""
        exponent = ((self.Eg0 * self.q) / (self.n * self.K)) * ((1 / self.Tn) - (1 / T))
        return Irs * ((T / self.Tn)**3) * math.exp(min(exponent, 700))

    def shunt_current(self, V, I): #Ish
        """Calcula la corriente de fuga (Ish)."""
        if abs(self.Rsh) < 1e-12: return 1e6
        p = (V + I*self.Rs)/self.Rsh
        return p

    def panel_current(self, Iph, Ish, Im): #I
        """Calcula la corriente final del panel (I)."""
        return Iph - Im - Ish

    def diode_current(self, V, I, Io, T): #Im
        """Calcula la corriente del diodo (Im)."""
        denominator = self.n * self.Ns * self.K * T
        exponent = self.q * (V + I * self.Rs) / max(denominator, 1e-12)
        return Io * (math.exp(min(exponent, 700)) - 1)