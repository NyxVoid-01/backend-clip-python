# CLIP Image Search - Backend

API REST para búsqueda de imágenes por texto usando el modelo CLIP de OpenAI y PostgreSQL con pgvector.

## Características

- **Búsqueda por texto**: Encuentra imágenes usando lenguaje natural
- **CLIP de OpenAI**: Modelo multimodal de IA (ViT-B/32)
- **PostgreSQL + pgvector**: Base de datos vectorial de alto rendimiento
- **FastAPI**: API moderna y rápida con validación automática
- **Docker**: Despliegue fácil con contenedores

### Usar Docker

```bash
# Levantar servicios (PostgreSQL + Backend)
docker-compose up --build -d

# Ver logs
docker-compose logs -f backend
```

## Importar Datos

Antes de usar la API, importa los embeddings de las imágenes:

```bash
# Configurar ruta del archivo parquet en .env
PARQUET_FILE=ruta/a/tu/archivo.parquet

# Ejecutar script de importación
python scripts/import_embeddings.py
```

El script:
- ✅ Carga el archivo parquet
- ✅ Extrae embeddings (512 dimensiones)
- ✅ Inserta en PostgreSQL con pgvector
- ✅ Muestra progreso y estadísticas

## Uso

### Endpoints

#### 1. Búsqueda de imágenes
```bash
POST /api/v1/search
Content-Type: application/json

{
  "query": "perro corriendo en el parque",
  "top_k": 10
}
```

**Respuesta:**
```json
{
  "query": "perro corriendo en el parque",
  "results": [
    {
      "id": 123,
      "filename": "056_0042.jpg",
      "category": "056.dog",
      "path": "056.dog/056_0042.jpg",
      "similarity": 0.89
    }
  ],
  "total": 10,
  "search_time_ms": 45.2
}
```

#### 2. Health Check
```bash
GET /api/v1/health
```

**Respuesta:**
```json
{
  "status": "healthy",
  "model_loaded": true,
  "db_connected": true,
  "model_name": "ViT-B/32"
}
```

### Documentación Interactiva

Accede a la documentación Swagger:
```
http://localhost:8000/docs
```

## Estructura del Proyecto

```
backend-clip-python/
├── app/
│   ├── main.py              # Entry point
│   ├── config.py            # Configuración
│   ├── models/
│   │   └── schemas.py       # Modelos Pydantic
│   ├── services/
│   │   ├── clip_service.py  # Servicio CLIP
│   │   └── db_service.py    # Servicio PostgreSQL
│   └── api/
│       └── routes.py        # Endpoints
├── scripts/
│   ├── init.sql             # Script de BD
│   └── import_embeddings.py # Importación de datos
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md

```

## Base de Datos

### Tabla `images`

| Columna    | Tipo          | Descripción                    |
|------------|---------------|--------------------------------|
| id         | SERIAL        | ID único                       |
| filename   | VARCHAR(255)  | Nombre del archivo             |
| category   | VARCHAR(100)  | Categoría de la imagen         |
| path       | TEXT          | Ruta de la imagen              |
| embedding  | VECTOR(512)   | Embedding de CLIP normalizado  |
| created_at | TIMESTAMP     | Fecha de creación              |

### Índices

- **IVFFlat**: Búsqueda rápida por similitud coseno
- **B-tree**: Búsqueda por categoría y fecha