# Comprobaciones exploratorias de privacidad del prototipo

28 de diciembre de 2026, hora de Ecuador continental (UTC−5). Código de referencia `e11476c`. Python 3.14.10, pytest 9.2.0, FastAPI 0.170.1, Starlette 1.11.2, HTTPX 0.29.0 y Pydantic 2.14.4.

Desde la raíz, con la implementación de referencia instalada en el entorno del proyecto, ejecutar sin escribir cachés en la evidencia.

```bash
.venv/bin/python -B -m pytest -p no:cacheprovider -q data/results/privacidad_2026-12-28_221129/comprobaciones.py
```

Resultado en esta ubicación, cinco comprobaciones superadas en 1,42 s. Una prueba que reproduce una limitación también pasa cuando se observa la conducta esperada. Los mensajes se inspeccionaron en memoria. Los cursos y los borradores se crearon en directorios temporales. No se utilizaron datos reales, dispositivos, proveedores externos ni un servidor desplegado.

| Comprobación | Observación conservada |
|---|---|
| Recursos Android | El manifiesto desactiva el respaldo y referencia la política de red. Las configuraciones principal y de depuración declaran valores opuestos para tráfico sin cifrar. |
| Consulta por curso | Dos clientes consultaron cada uno los dos códigos y la lista sin código. Cada código devolvió el paquete correspondiente. Sin código se devolvieron ambos. Las seis llamadas de registro recibieron el seudónimo. |
| Telemetría | La ruta confirmó un intento sintético y pasó el seudónimo al registrador sin la marca del error. |
| Reformulación | Se rechazaron con 422 dos campos adicionales probados por separado. Una marca en el mensaje del docente llegó al cliente simulado. |
| Corrección experimental | Se repitió el control de campos adicionales. La marca en la resolución llegó al cliente simulado. |

En las dos últimas comprobaciones se inspeccionó la entrada al cliente, con independencia de que el texto devuelto superara las salvaguardas. No se midieron ni la entrega por red ni el almacenamiento de registros en producción. Véase el [análisis](../../../docs/09_evaluation/analisis-riesgos-privacidad.md).
