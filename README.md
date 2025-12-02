# CLIP Image Search - Backend

API REST para búsqueda de imágenes por texto usando el modelo CLIP de OpenAI y PostgreSQL con pgvector.

## Características

- **Búsqueda por texto**: Encuentra imágenes usando lenguaje natural
- **Búsqueda por imagen**: Encuentra imágenes similares a una imagen subida
- **Colecciones destacadas**: Explora categorías populares con imágenes representativas
- **Trending**: Descubre imágenes populares del día
- **Traducción automática**: Traduce consultas de español a inglés
- **CLIP de OpenAI**: Modelo multimodal de IA (ViT-B/32)
- **PostgreSQL + pgvector**: Base de datos vectorial en Render
- **Cloudinary**: Almacenamiento de imágenes en la nube
- **FastAPI**: API moderna y rápida con validación automática
- **Docker**: Despliegue fácil con contenedores

## Requisitos

- Docker y Docker Compose
- Cuenta en Render con PostgreSQL + pgvector
- Archivo `.env` con las credenciales

## Configuración

1. Copia el archivo de ejemplo:
```bash
cp .env.example .env
```

2. Configura tus credenciales de PostgreSQL en `.env`:
```env
DATABASE_URL=postgresql://usuario:password@host:5432/nombre_bd
MODEL_NAME=ViT-B/32
DEVICE=cpu
CORS_ORIGINS=*
```

## Instalación

### Usar Docker (Recomendado)

```bash
# Levantar el servicio backend
docker-compose up --build -d

# Ver logs
docker-compose logs -f backend
```

## Uso

### Endpoints

#### 1. Búsqueda de imágenes por texto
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
      "path": "https://res.cloudinary.com/.../056_0042.jpg",
      "similarity": 0.89
    }
  ],
  "total": 10,
  "search_time_ms": 45.2
}
```

#### 2. Búsqueda de imágenes por imagen
```bash
POST /api/v1/search-by-image
Content-Type: multipart/form-data

file: [archivo de imagen]
top_k: 6
```

#### 3. Colecciones destacadas
```bash
GET /api/v1/collections/featured?limit=4
```

**Respuesta:**
```json
{
  "collections": [
    {
      "id": "056.dog",
      "name": "Perros",
      "category_prefix": "056.dog",
      "count": 232,
      "featured_image": "https://res.cloudinary.com/.../image.jpg",
      "description": "Perros y mascotas",
      "search_query": "perros, mascotas, cachorros"
    }
  ],
  "total_collections": 4
}
```

#### 4. Imágenes trending
```bash
GET /api/v1/trending?limit=10
```

**Respuesta:**
```json
{
  "query": "trending",
  "results": [
    {
      "id": 456,
      "filename": "mountain_sunrise.jpg",
      "category": "021.mountain",
      "path": "https://res.cloudinary.com/.../image.jpg",
      "similarity": 0.9
    }
  ],
  "total": 10,
  "search_time_ms": 234.5
}
```

#### 5. Health Check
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
│   ├── main.py                    # Entry point
│   ├── config.py                  # Configuración
│   ├── models/
│   │   └── schemas.py             # Modelos Pydantic
│   ├── services/
│   │   ├── clip_service.py        # Servicio CLIP
│   │   ├── db_service.py          # Servicio PostgreSQL
│   │   └── translation_service.py # Traducción ES->EN
│   └── api/
│       └── routes.py              # Endpoints
├── scripts/
│   └── test_api.py                # Tests de la API
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env
└── README.md
```

## Base de Datos

### Tabla `images` (PostgreSQL en Render)

| Columna    | Tipo          | Descripción                    |
|------------|---------------|--------------------------------|
| id         | INTEGER       | ID único                       |
| image_name | VARCHAR       | Nombre del archivo             |
| category   | VARCHAR       | Categoría de la imagen         |
| image_url  | TEXT          | URL de Cloudinary              |
| embedding  | VECTOR(512)   | Embedding de CLIP normalizado  |
| created_at | TIMESTAMP     | Fecha de creación              |

### Índices

- **IVFFlat**: Búsqueda rápida por similitud coseno
- Contiene más de 30,000 imágenes del dataset Caltech-256