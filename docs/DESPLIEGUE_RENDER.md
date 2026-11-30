# Despliegue en Render (planes gratuitos)

El archivo `render.yaml` de la raíz crea tres recursos. El entorno local no cambia: se
sigue levantando con `docker compose up --build -d`.

| Recurso | Tipo en Render | Equivale en Compose a |
|---|---|---|
| `altamira-parcial3-db` | PostgreSQL 16, plan free | `db` |
| `altamira-parcial3-api` | Web service Docker, plan free | `init` + `api` |
| `altamira-parcial3-web` | Sitio estático | `web` |

## Cómo desplegar

1. En Render: **New > Blueprint** y conectar este repositorio, rama `main`.
2. Confirmar que todos los recursos aparecen como gratuitos y aplicar.
3. Si Render asigna al backend una URL distinta de
   `https://altamira-parcial3-api.onrender.com`, corregir el destino de la regla
   `/api/*` en `render.yaml`.

No hay que escribir credenciales: las variables `POSTGRES_*` se toman de la base de datos.

## Migraciones y datos iniciales

Antes de iniciar la API se ejecuta `python -m app.initdb`: aplica las migraciones
pendientes y carga el caso Altamira solo si todavía no existe. En cada reinicio o nuevo
despliegue conserva los datos editados.

## Límites del plan gratuito

- La base de datos **caduca 30 días después de crearse**. Hay 14 días de gracia para
  pasar a un plan de pago; después Render la borra con sus datos. No incluye respaldos.
- Solo se permite una base gratuita por espacio de trabajo; capacidad de 1 GB.
- El backend se suspende tras 15 minutos sin tráfico y tarda alrededor de un minuto en
  despertar. Antes de una sustentación, abrir el sistema unos minutos antes.
- Hay 750 horas de instancia gratuitas al mes por espacio de trabajo.

Condiciones consultadas en <https://render.com/docs/free> el 30 de noviembre de 2026.

## Acceso

La aplicación no tiene inicio de sesión (fue diseñada para uso local). Publicada en
internet, cualquiera que conozca la URL puede ver, editar o restablecer los datos. Usar
únicamente datos académicos de prueba.
