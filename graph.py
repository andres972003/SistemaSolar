import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

def plot_pv_variables(df):
    """
    Crea y guarda una gráfica del voltaje y la corriente del panel fotovoltaico (PV).
    """
    print("Generando gráfica de Voltaje y Corriente del Panel PV...")
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # Eje Y izquierdo para el Voltaje (V_pv) - Color Verde
    color = 'forestgreen'
    ax1.set_xlabel('Muestras de Simulación [n]', fontsize=12)
    ax1.set_ylabel('Voltaje (V)', fontsize=12, color=color)
    ax1.plot(df.index, df['V_pv'], color=color, label='Voltaje del Panel (V_pv)')
    ax1.tick_params(axis='y', labelcolor=color)
    ax1.grid(True, which='both', linestyle='--', linewidth=0.5)

    # Eje Y derecho para la Corriente (I_pv) - Color Amarillo
    ax2 = ax1.twinx()
    color = 'goldenrod'
    ax2.set_ylabel('Corriente (A)', fontsize=12, color=color)
    ax2.plot(df.index, df['I_pv'], color=color, label='Corriente del Panel (I_pv)', linestyle='--')
    ax2.tick_params(axis='y', labelcolor=color)

    fig.suptitle('Variables de Operación del Panel Fotovoltaico', fontsize=16)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    
    # Combinar leyendas para una mejor visualización
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper right')
    
    plt.savefig('solar_pv_variables.png', dpi=300)
    plt.close(fig)
    print(" -> 'solar_pv_variables.png' guardada.")

def plot_boost_converter_operation(df):
    """
    Crea y guarda una gráfica del ciclo de trabajo y el voltaje del bus DC.
    """
    print("Generando gráfica de operación del convertidor DC-DC...")
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, ax1 = plt.subplots(figsize=(12, 6))

    # Eje Y izquierdo para el Voltaje del bus DC (V_dc) - Color Verde
    color = 'darkolivegreen'
    ax1.set_xlabel('Muestras de Simulación [n]', fontsize=12)
    ax1.set_ylabel('Voltaje Bus DC (V)', fontsize=12, color=color)
    ax1.plot(df.index, df['V_dc'], color=color, label='Voltaje Bus DC (V_dc)')
    ax1.tick_params(axis='y', labelcolor=color)
    ax1.grid(True, which='both', linestyle='--', linewidth=0.5)
    
    # Eje Y derecho para el Ciclo de Trabajo (duty_cycle) - Color Amarillo
    ax2 = ax1.twinx()
    color = 'gold'
    ax2.set_ylabel('Ciclo de Trabajo', fontsize=12, color=color)
    ax2.plot(df.index, df['duty_cycle'], color=color, label='Ciclo de Trabajo', linestyle='--')
    ax2.tick_params(axis='y', labelcolor=color)

    fig.suptitle('Operación del Convertidor DC-DC Boost', fontsize=16)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    
    lines, labels = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax2.legend(lines + lines2, labels + labels2, loc='upper right')

    plt.savefig('solar_boost_converter.png', dpi=300)
    plt.close(fig)
    print(" -> 'solar_boost_converter.png' guardada.")


def plot_active_power_output(df):
    """
    Crea y guarda una gráfica de la potencia activa inyectada a la red (Pw).
    """
    print("Generando gráfica de potencia activa inyectada...")
    plt.style.use('seaborn-v0_8-whitegrid')
    fig, ax = plt.subplots(figsize=(12, 6))

    # Gráfica de Potencia - Color Verde
    ax.plot(df.index, df['Pw'] / 1000, label='Potencia Activa Inyectada (Pw)', color='seagreen')
    
    ax.set_title('Potencia Activa Inyectada a la Red (Pw)', fontsize=16)
    ax.set_xlabel('Muestras de Simulación [n]', fontsize=12)
    ax.set_ylabel('Potencia (kW)', fontsize=12)
    ax.legend(fontsize=10)
    ax.grid(True)

    plt.tight_layout()
    plt.savefig('solar_active_power_output.png', dpi=300)
    plt.close(fig)
    print(" -> 'solar_active_power_output.png' guardada.")


# --- SCRIPT PRINCIPAL ---
if __name__ == "__main__":
    file_path = 'resultadosSolar.csv'
    
    try:
        # Cargar el archivo CSV en un DataFrame de pandas
        df = pd.read_csv(file_path)
        
        print(f"Archivo '{file_path}' cargado exitosamente.")
        
        # Generar las tres gráficas solicitadas
        plot_pv_variables(df)
        plot_boost_converter_operation(df)
        plot_active_power_output(df)
        
        print("\nProceso completado. Todas las gráficas han sido guardadas como archivos PNG.")

    except FileNotFoundError:
        print(f"\n--- ERROR ---")
        print(f"El archivo '{file_path}' no fue encontrado.")
        print("Asegúrate de que el archivo CSV esté en la misma carpeta que el script o proporciona la ruta completa.")
    except KeyError as e:
        print(f"\n--- ERROR ---")
        print(f"Una columna necesaria no fue encontrada en el CSV: {e}")
        print("Por favor, verifica que los nombres de las columnas en tu archivo coincidan con los del script.")
    except Exception as e:
        print(f"\n--- ERROR ---")
        print(f"Ocurrió un error inesperado: {e}")