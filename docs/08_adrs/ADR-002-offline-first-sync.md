# ADR-002: Protocolo de Sincronización Offline-First, Patrón Outbox y Versionado Inmutable

* **Estado:** Aceptado
* **Fecha:** 2026-09-16
* **Interesados:** Estudiante EGB Superior, Docente STEM, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / ISO/IEC 25010 (Confiabilidad)

---

## Contexto
El estudiante utiliza la aplicación móvil en áreas rurales donde la conexión puede ser inestable. Cuando el dispositivo recupera acceso a internet, debe transmitir la telemetría acumulada sin pérdida de información y recibir los artefactos publicados por los docentes mientras estuvo desconectado, tolerando interrupciones súbitas en medio de la transferencia y evitando la corrupción del progreso académico. No se asume una red local en la institución: sin internet, el dispositivo no alcanza ningún servidor. Asimismo, las actualizaciones de contenido realizadas por los docentes en la nube no deben desestabilizar la sesión de estudio que el alumno tenga en curso.

## Decisión
Se decide implementar un protocolo de sincronización asíncrona eventual con los siguientes pilares:
1. **Patrón Transactional Outbox Local:** Toda acción formativa del estudiante se persiste atómicamente en SQLite dentro de la tabla `sync_outbox` en la misma transacción que el intento de la tarea, garantizando que ningún evento se pierda ante caídas de la app o apagados del teléfono.
2. **Idempotencia Global mediante UUIDv4:** Todos los registros de sesión, intento y diagnóstico conceptual se identifican con UUIDs generados en el cliente. El backend procesa las ingestas con operaciones `INSERT ... ON CONFLICT DO NOTHING`.
3. **Resolución de Conflictos Diferenciada:**
   - **Telemetría e Intentos:** Política *Client-Wins Aditiva* (los intentos del estudiante son sagrados e inmutables).
   - **Dominio Conceptual:** Política de fusión monotónica por marca de tiempo más reciente y acumulación de intentos.
   - **Contenido Curricular:** Política *Server-Wins con Versionado Inmutable*. Los caminos se distribuyen como archivos comprimidos `.bundle` con versión secuencial ($v_1, v_2, \dots$) y **verificación de integridad SHA-256** (sumas de verificación por paquete y por archivo; sin firma criptográfica asimétrica). Al reconectarse, el cliente informa su catálogo local (`installed_bundle`) mediante `POST /api/v1/sync/downstream` y recibe solo los bundles aprobados pendientes (nuevos o de versión superior), que descarga y verifica antes de instalar. El cliente mantiene activa la versión en curso hasta que el alumno supere el hito integrador (`CHECKPOINT`). *Enmienda ([ADR-019](ADR-019-reutilizacion-de-caminos-entre-docentes.md), 2026-11-17):* cuando un docente reutiliza un camino de otro autor «tal como está», el curso fija la versión aprobada aceptada por ese docente y `sync/downstream` sirve esa versión fijada hasta que el docente acepte una actualización nueva.

## Consecuencias
### Positivas
- **Cero Pérdida de Datos:** El patrón outbox previene inconsistencias si la red se corta a mitad del envío (**RNF-08**).
- **Simplicidad Determinista:** Se evitan algoritmos complejos de sincronización multidireccional (como CRDTs pesados), optimizando el uso de memoria en dispositivos móviles.
- **Integridad de Contenido:** La verificación de integridad SHA-256 (sin firma asimétrica) impide la carga de paquetes corruptos durante la transferencia o almacenamiento local.

### Negativas / Mitigaciones
- **Espacio en Almacenamiento Local:** La tabla `sync_outbox` acumula eventos hasta la reconexión. Se mitiga purgando los registros confirmados inmediatamente tras recibir el código HTTP 200 OK.

## Alternativas Descartadas

Registro retrospectivo (2026-10-26): estas alternativas se documentan después de la decisión, a partir del contexto y las consecuencias de este ADR, para cumplir la recomendación 5.8.1 de ISO/IEC/IEEE 42010:2011. No cambian la decisión.

- **Sincronización multidireccional con CRDT**: descartada por su complejidad y su costo de memoria en el móvil (Consecuencias, «Simplicidad Determinista»).
- **Sincronización por una red local de la institución** (servidor de aula): descartada porque el diseño no puede asumir esa red; sin internet el dispositivo no alcanza ningún servidor (Contexto).
