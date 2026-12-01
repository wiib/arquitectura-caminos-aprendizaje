# Vista Arquitectónica de Despliegue Físico y Recursos de Hardware (VP-06: Deployment View)

La **Vista de Despliegue** modela el mapeo entre los contenedores lógicos de software y los nodos de hardware de ejecución física, detallando las restricciones de procesamiento, consumo de memoria principal (RAM) en el rango de **2GB a 6GB**, almacenamiento y conectividad de red intermitente, atendiendo a las preocupaciones **CRN-04**, **CRN-05**, **CRN-06**, **CRN-11** y **CRN-18** (las mismas de VP-06) bajo **ISO/IEC 42010** y el modelo **C4**.

---

## 1. Diagrama de Despliegue Físico (C4 - Nivel 4)

![Diagrama de Despliegue Físico (C4 - Nivel 4)](../images/c4/04_c4_deployment_physical.svg)

> **Código Fuente C4-PlantUML** ([ver archivo .puml](../diagrams/c4/04_c4_deployment_physical.puml)).

---

## 2. Mapa de Distribución de Memoria RAM en el Dispositivo Móvil

El siguiente esquema detalla el presupuesto de memoria RAM **de diseño** asignado en los dos escenarios típicos de hardware meta (2GB y 4GB de RAM total). Son estimaciones para un SLM de ≈ 1 B de parámetros en Q4_K_M ([ADR-003](../08_adrs/ADR-003-ondevice-inference-runtime.md)), no mediciones:

**Escenario A: dispositivo de gama media (4 GB de RAM total), SLM habilitado**

| Componente / proceso | Consumo de RAM (MB) |
| :--- | ---: |
| Sistema operativo Android + servicios base | ~ 1,600 |
| UI de la app móvil + SQLite (Room) | ~ 180 |
| Runtime llama.cpp + pesos SLM (Q4_K_M mmap) | ~ 1,150 |
| Búfer de inferencia (ventana de contexto de 512 tokens) | ~ 80 |
| Margen de seguridad libre (*headroom*) | ~ 1,086 |
| **Total utilizado: ~ 3,010 MB de 4,096 MB** | **Margen libre: 26.5 %** |

Resultado esperado: inferencia local con margen de memoria (sin medición en un dispositivo de 4 GB).

**Escenario B: dispositivo de gama baja (2 GB de RAM total), modo degradado preventivo**

| Componente / proceso | Consumo de RAM (MB) |
| :--- | ---: |
| Sistema operativo Android + servicios base | ~ 1,400 |
| UI de la app móvil + SQLite (Room) | ~ 160 |
| Runtime llama.cpp (pesos + búfer) | No se carga (0) |
| Motor de adaptación determinista + plantillas | ~ 20 |
| Margen de seguridad libre (*headroom*) | ~ 468 |
| **Total utilizado: ~ 1,580 MB de 2,048 MB** | **Margen libre: 22.9 %** |

Resultado: operación 100 % fluida con plantillas estáticas deterministas. Se previene la activación del Low Memory
Killer de Android.

**Límites del presupuesto:**

- En el escenario A, pesos y búfer suman 1 230 MB, **30 MB por encima** de la cota de RNF-03 (consumo pico del SLM
  $\le 1.2$ GB). El presupuesto no cumple RNF-03 tal como está escrito; o se reduce el búfer o se acepta la
  diferencia en la cota.
- El candidato de [ADR-008](../08_adrs/ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md), no adoptado (Gemma 4 E2B, archivo
  `.litertlm` de 2 468 MiB) no cabe en este presupuesto. En la muestra formal del
  [protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 (`E-25`,
  [análisis consolidado](../../data/results/edge_viability_2026-11-22/analisis_consolidado/README.md)), Ternary
  Bonsai 2 2B tuvo un pico de 759–855 MB en teléfonos de 3 711 a 7 656 MB de `MemTotal`, dentro de RNF-03; en las
  corridas exploratorias de `E-08` había llegado a 920–1 089 MB.
- La memoria no fue el límite en la muestra: ningún modelo activó el módulo local en los tres teléfonos, en CPU ni en GPU, por la
  latencia (sin `asimddp`, el prellenado tarda más de 8 s) o por la retroalimentación aceptada, y opera la degradación
  controlada ([ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md), `C-11`). El escenario A
  sigue siendo un presupuesto de diseño, no un umbral medido.

---

## 3. Especificaciones de Infraestructura y Conectividad

### 3.1 Nube (Cloud Server)
- **CPU:** Mínimo 2 vCPUs x86_64 o ARM64.
- **RAM:** 4 GB de memoria RAM.
- **Almacenamiento:** 40 GB SSD con soporte de almacenamiento persistente para base de datos y bundles.
- **Red:** Conectividad de banda ancha simétrica con certificado SSL/TLS (Let's Encrypt o corporativo) y cortafuegos para puertos 80/443.

### 3.2 Cliente Móvil (Edge)
- **Sistema Operativo:** Android 10 (API Level 29) o superior.
- **Arquitectura de Procesador:** ARM64 (`arm64-v8a`) con conjunto de instrucciones NEON.
- **Almacenamiento Libre:** Mínimo 500 MB (modo plantillas) / 1.6 GB (con modelo SLM local descargado).
- **Protección de datos (CRN-18, RNF-14, [ADR-022](../08_adrs/ADR-022-proteccion-de-datos-del-menor.md)):** comunicación con la nube solo por HTTPS (TLS 1.3 en el proxy; la compilación de entrega de la app prohíbe el tráfico sin cifrar); en el teléfono, los datos del estudiante (apodo, UUID seudonimizado, código de clase) solo en el almacenamiento interno de la app, que Android cifra en los teléfonos lanzados con Android 10 o posterior, y nunca en el almacenamiento externo. La app no agrega cifrado propio; ADR-022 lo exige cuando el teléfono guarde intentos o perfil ([vista de realización](05_prototype_realization.md)).
- **Conectividad:** Intermitente a internet (2G, 3G, 4G o WiFi con salida a internet), con periodos prolongados sin conexión o en modo avión durante las clases. **No se asume una red local institucional con servidores:** sin internet el dispositivo opera solo con sus recursos locales y sincroniza (upstream de telemetría y downstream de bundles pendientes) al recuperar la conexión.
