# Memoria del Proyecto Escolar: FilmRecommender

## 1. Introducción
**FilmRecommender** es un sistema avanzado de recomendación de películas que aprovecha la Inteligencia Artificial y el Procesamiento de Lenguaje Natural (NLP) para entender el *significado semántico* de las consultas de los usuarios. A diferencia de los motores de búsqueda tradicionales basados en palabras clave, este proyecto permite a los usuarios describir qué quieren ver en lenguaje natural (por ejemplo, "una película de ciencia ficción sobre viajes en el tiempo con una trama compleja") y recibir recomendaciones precisas.

## 2. ¿Por qué este Proyecto?
El objetivo principal de este proyecto es resolver el problema de la "parálisis por análisis" en las plataformas de streaming. Los sistemas de recomendación estándar a menudo dependen del filtrado colaborativo (lo que les gustó a otros) o de una coincidencia simple de metadatos (géneros, actores).

**FilmRecommender** tiene como objetivos:
- Proporcionar **capacidades de búsqueda semántica**: Entender el *contexto* de una consulta.
- Equilibrar **relevancia y calidad**: Usar un sistema de puntuación híbrido que considera tanto qué tan bien coincide una película con la descripción como su aclamación crítica general.
- Explorar **tecnologías modernas de IA**: Implementar bases de datos vectoriales y modelos transformer en una aplicación del mundo real.

## 3. Arquitectura Técnica (Estructura)
El proyecto se estructura en tres componentes principales: un backend en Python para el procesamiento de datos e inferencia, un frontend en React para la interfaz de usuario y un panel interactivo para análisis.

### Estructura de Directorios
- **`src/` (Lógica Backend)**: Contiene el código central en Python.
    - `api/`: Endpoints de FastAPI que manejan las solicitudes del cliente.
    - `services/`: Lógica de negocio, incluido el motor de recomendación (`recommender.py`).
    - `embeddings/`: Scripts para generar embeddings vectoriales a partir del texto (`generator.py`).
    - `data/`: Ingesta de datos y scripts de preprocesamiento.
- **`nexo/` (Frontend)**: Una aplicación web moderna construida con **React** y **Vite**.
    - `src/components/`: Componentes de UI reutilizables (por ejemplo, MovieCard).
    - `src/pages/`: Vistas principales (Inicio, Búsqueda, Detalles).
- **`dashboard.py`**: Un panel de análisis construido con **Streamlit** para visualizar distribuciones de datos y probar el motor de recomendación internamente.
- **`data/`**: Almacena conjuntos de datos crudos y procesados (archivos Parquet) y el índice vectorial FAISS.

## 4. Tecnologías Utilizadas
### Backend (IA y Datos)
- **Python**: Lenguaje de programación principal.
- **SentenceTransformers**: Framework para embeddings de texto e imagen de última generación.
- **FAISS (Facebook AI Similarity Search)**: Librería para búsqueda eficiente de similitud de vectores densos.
- **Pandas**: Para manipulación y análisis de datos.
- **FastAPI**: Framework web de alto rendimiento para la API.

### Frontend
- **React**: Librería de JavaScript para construir interfaces de usuario.
- **Vite**: Herramienta de frontend de próxima generación.
- **TypeScript**: Para código con tipado seguro.
- **CSS Modules**: Para estilos modulares y con ámbito.

### Herramientas e Infraestructura
- **HuggingFace Datasets**: Fuente de los datos de películas.
- **Streamlit**: Para prototipado rápido del panel de datos.

## 5. Modelo Utilizado
El núcleo del sistema de inteligencia es un **Modelo de Lenguaje basado en Transformers**.

- **Nombre del Modelo**: `all-mpnet-base-v2`
- **Tipo**: Sentence Transformer (mapeando oraciones a un espacio vectorial denso de 768 dimensiones).
- **Razón de la Elección**: Este modelo ofrece la mejor calidad para tareas de búsqueda semántica, capturando matices sutiles en el lenguaje mejor que modelos más pequeños como `all-MiniLM-L6-v2`, incluso si es ligeramente más costoso computacionalmente.

## 6. Cómo se "Entrenan" (Procesan) los Datos
Dado que el modelo está *pre-entrenado* en cantidades masivas de datos de texto, no lo "entrenamos" desde cero. En su lugar, realizamos un **Proceso de Indexación**:

1.  **Ingesta de Datos**: El sistema descarga el conjunto de datos `timashan/movies-cinemagoer` desde HuggingFace.
2.  **Preprocesamiento**: Se limpian los datos (normalizando calificaciones, arreglando problemas de texto).
3.  **Generación de Embeddings**:
    - Para cada película, se crea una "representación de texto rica" combinando su Título, Trama, Géneros, Director y Elenco.
    - El modelo `all-mpnet-base-v2` procesa este texto y produce un vector (embedding) de 768 números que representan el significado semántico de la película.
    - Este proceso es manejado por `src/embeddings/generator.py`.
4.  **Indexación**: Estos vectores se almacenan en un **Índice FAISS**. Esto permite al sistema comparar millones de vectores en milisegundos para encontrar las coincidencias más cercanas.

## 7. Cómo Funciona (Funcionalidad)
El viaje del usuario sigue este flujo:

1.  **Entrada del Usuario**: El usuario escribe una consulta en el frontend de React (por ejemplo, "películas de deportes inspiradoras").
2.  **Vectorización**: El backend recibe el texto y usa el mismo modelo `all-mpnet-base-v2` para convertir la consulta en un vector.
3.  **Búsqueda de Similitud**: El sistema pregunta al índice FAISS: *"¿Qué vectores de películas son matemáticamente más cercanos a este vector de consulta?"*
4.  **Ranking Híbrido**:
    - El sistema recupera los mejores candidatos basados en similitud semántica.
    - Luego aplica una fórmula de **Puntuación Híbrida**:
      `Puntuación Final = (Similitud * 0.7) + (Puntuación de Calidad * 0.3)`
    - *Puntuación de Calidad* se deriva de la calificación de la película y el recuento de votos, asegurando que los usuarios vean películas populares y de alta calidad que *también* coincidan con su solicitud.
5.  **Visualización**: Los resultados ordenados se envían de vuelta al frontend y se muestran como tarjetas de películas interactivas.

## 8. Conclusión
**FilmRecommender** demuestra con éxito cómo la IA moderna puede mejorar la experiencia del usuario. Al ir más allá de la coincidencia de palabras clave hacia la comprensión semántica, proporciona una forma más intuitiva y efectiva de descubrir contenido. El proyecto combina una ingeniería de backend robusta con un frontend moderno y elegante, creando una aplicación de IA completa y funcional.
