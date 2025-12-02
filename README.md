---
title: CLIP Image Search API
emoji: 🔍
colorFrom: blue
colorTo: green
sdk: docker
pinned: false
license: mit
---

# CLIP Image Search - Backend API

API REST para búsqueda semántica de imágenes usando CLIP (OpenAI) y PostgreSQL con pgvector.

## Características

- 🔍 Búsqueda por texto usando CLIP ViT-B/32
- 🖼️ Búsqueda por imagen
- 📚 Colecciones destacadas por categoría
- 🔥 Imágenes trending del día
- 🗄️ Base de datos: PostgreSQL + pgvector (30,607 imágenes)
- ☁️ Almacenamiento: Cloudinary

## Endpoints

- `POST /api/v1/search` - Búsqueda por texto
- `POST /api/v1/search-by-image` - Búsqueda por imagen
- `GET /api/v1/collections/featured` - Categorías populares
- `GET /api/v1/trending` - Imágenes trending
- `GET /api/v1/health` - Estado del servicio

## Documentación

Visita `/docs` para la documentación interactiva Swagger.

## Dataset

Caltech-256: 30,607 imágenes en 257 categorías.
