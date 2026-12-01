# Vista Arquitectónica de Contexto del Sistema (VP-01: System Context View)

La **Vista de Contexto** define las fronteras del sistema, identificando los usuarios humanos directos y los sistemas o servicios externos con los que interactúa la plataforma educativa de dos niveles, dando respuesta a las preocupaciones **CRN-01**, **CRN-02**, **CRN-03**, **CRN-07**, **CRN-12**, **CRN-14**, **CRN-15** y **CRN-16** de acuerdo con la norma **ISO/IEC 42010** y el modelo **C4**.

---

## 1. Diagrama de Contexto del Sistema (C4 - Nivel 1)

![Diagrama de Contexto del Sistema (C4 - Nivel 1)](../images/c4/01_c4_context_system.svg)

> **Código Fuente C4-PlantUML** ([ver archivo .puml](../diagrams/c4/01_c4_context_system.puml)).

---

## 2. Elementos del Contexto

### 2.1 Actores Humanos
1. **Docente de Áreas STEM (EGB Superior):**
   - Interactúa exclusivamente a través del portal web de gestión docente.
   - Define objetivos pedagógicos, selecciona el nivel de Bloom objetivo y revisa los artefactos producidos.
   - Consulta el progreso agregado de sus estudiantes tras los eventos de sincronización.
2. **Estudiante de Educación General Básica Superior:**
   - Usuario final en dispositivos móviles Android (gama media/baja).
   - Realiza sesiones de estudio completas en ausencia de conexión a internet, con los artefactos de los bundles ya instalados en su dispositivo.
   - Recibe retroalimentación formativa inmediata adaptada a sus fallos específicos, generada en el propio dispositivo (plantillas estáticas o SLM local).
   - Al recuperar internet, su dispositivo sincroniza el progreso y recibe los artefactos publicados mientras estuvo desconectado. No se asume una red local en la institución educativa.

### 2.2 Sistemas Externos
1. **Proveedores de LLMs en la Nube (Cloud LLMs):**
   - Servicios externos de inferencia a gran escala encargados de la generación macro de contenidos.
   - Accedidos mediante contratos tipados con validación sintáctica estricta y control de costos por token.
2. **Repositorio Curricular Oficial STEM (RAG Knowledge Base):**
   - Base de conocimiento documental que indexa las destrezas con criterio de desempeño y estándares del currículo oficial de EGB Superior, garantizando el anclaje pedagógico.
