-- Script de inicialización de la base de datos
-- Se ejecuta automáticamente cuando se crea el contenedor de PostgreSQL

-- Habilitar extensión pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Crear tabla de imágenes
CREATE TABLE IF NOT EXISTS images (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    path TEXT NOT NULL,
    embedding VECTOR(512) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Crear índice para búsqueda rápida de vectores
-- IVFFlat con similitud coseno
-- lists = sqrt(num_rows) aproximadamente
-- Para 30K imágenes: sqrt(30000) ≈ 173, usamos 100 para empezar
CREATE INDEX IF NOT EXISTS images_embedding_idx 
ON images 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Índice para ordenar por fecha si es necesario
CREATE INDEX IF NOT EXISTS images_created_at_idx 
ON images (created_at DESC);

-- Índice para búsqueda por categoría
CREATE INDEX IF NOT EXISTS images_category_idx 
ON images (category);

COMMENT ON TABLE images IS 'Tabla de imágenes con embeddings de CLIP';
COMMENT ON COLUMN images.embedding IS 'Vector de 512 dimensiones normalizado';
COMMENT ON INDEX images_embedding_idx IS 'Índice IVFFlat para búsqueda rápida por similitud coseno';
