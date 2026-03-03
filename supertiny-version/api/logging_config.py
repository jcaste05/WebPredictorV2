"""
Configuración de logging estructurado para la API.

¿Por qué logging estructurado?
- Los logs se envían como JSON con campos consistentes
- Promtail puede parsearlos fácilmente
- Grafana puede filtrar por campos específicos (level, endpoint, duration, etc.)

Flujo:
1. Tu código Python → logger.info(...)
2. JSONFormatter convierte a JSON → {"timestamp": "...", "level": "INFO", "message": "..."}
3. Se imprime a stdout → Kubernetes lo captura automáticamente
4. Promtail lee los logs de Kubernetes → Los envía a Loki
5. Grafana consulta Loki → Tú ves los logs en el dashboard
"""

import logging
import sys
from pythonjsonlogger import jsonlogger


def setup_logging():
    """
    Configura el logger principal de la aplicación.
    
    ¿Qué hace?
    - Crea un handler que escribe a stdout (salida estándar)
    - Aplica un formateador JSON para estructurar los logs
    - Configura el nivel de logging (INFO = captura info, warning, error, critical)
    
    ¿Por qué stdout?
    - Kubernetes captura automáticamente todo lo que se imprime en stdout/stderr
    - No necesitas configurar nada especial, solo imprimir logs
    - Promtail leerá estos logs directamente de los archivos de Kubernetes
    """
    
    # Obtener el logger raíz (afecta a toda la aplicación)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Handler: define DÓNDE se escriben los logs (en este caso, stdout)
    handler = logging.StreamHandler(sys.stdout)
    
    # Formatter: define CÓMO se formatean los logs (en este caso, JSON)
    # fmt: campos que queremos incluir en cada log
    # datefmt: formato de la fecha (ISO 8601 para compatibilidad universal)
    formatter = jsonlogger.JsonFormatter(
        fmt='%(asctime)s %(name)s %(levelname)s %(message)s %(pathname)s %(lineno)d',
        datefmt='%Y-%m-%dT%H:%M:%S'
    )
    
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger


def get_logger(name: str):
    """
    Obtiene un logger con un nombre específico.
    
    ¿Para qué?
    - Permite identificar de qué parte del código viene cada log
    - Ejemplo: get_logger("auth") → logs de autenticación
    - En Loki puedes filtrar: {name="auth"}
    
    Args:
        name: Identificador del logger (generalmente el nombre del módulo)
    
    Returns:
        Logger configurado listo para usar
    """
    return logging.getLogger(name)
