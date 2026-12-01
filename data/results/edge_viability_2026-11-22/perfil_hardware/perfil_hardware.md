# Perfil de hardware (descriptivo)

Generado por `construir_perfil.py`. No es una clasificación: la gama de la muestra sigue la regla de `MemTotal`
del protocolo (§2.2, `VE-D1`). Prellenado y decodificación: mediana de las corridas de confirmación de la
calibración `VR8` con la configuración elegida (unos 115 tokens de prellenado y 32 de decodificación).

| Teléfono | SoC | CPU (GSMArena) | `asimddp` | GPU (GSMArena) | `MemTotal` | Variante de RAM compatible | Bonsai 2 2B: prellenado / decodificación (tok/s), TTFT | Qwen3 1.7B: prellenado / decodificación (tok/s), TTFT |
| :--- | :--- | :--- | :---: | :--- | ---: | :--- | :--- | :--- |
| Samsung Galaxy A21s (SM-A217M) | Exynos 850 | Octa-core (4x2.0 GHz Cortex-A55 & 4x2.0 GHz Cortex-A55) | no | Mali-G52 | 3 711 MB | 4 GB (anunciadas: 2/3/4/6 GB) | 4,62 / 2,50, 24,4 s | 7,23 / 3,19, 15,9 s |
| HONOR X7b (CLK-LX3) | SM6225 | Octa-core (4x2.4 GHz Kryo 265 Gold & 4x1.9 GHz Kryo 265 Silver) | no | Adreno 610 | 7 656 MB | 8 GB (anunciadas: 6/8/12 GB) | 6,90 / 4,31, 16,4 s | 11,32 / 6,56, 10,2 s |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | Exynos 990 | Octa-core (2x2.73 GHz Mongoose M5 & 2x2.50 GHz Cortex-A76 & 4x2.0 GHz Cortex-A55) | sí | Mali-G77 MP11 | 7 444 MB | 8 GB (anunciadas: 8/12 GB) | 18,44 / 10,96, 6,1 s | 66,37 / 17,89, 1,7 s |
