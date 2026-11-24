# Sistema web de análisis financiero — Industrias Plásticas Altamira, S.A.

Aplicación local que captura, clasifica y analiza estados financieros en tablas editables
tipo hoja de cálculo, y resuelve el parcial 3 de Administración Financiera. **Todos los
resultados se calculan a partir de los datos de entrada**: no hay cifras precargadas en el
código, y cualquier saldo puede modificarse durante la sustentación para ver el efecto
inmediato en los siete módulos.

- Frontend: React + TypeScript + Vite (modo oscuro, sin inicio de sesión), Recharts.
- Backend: FastAPI + Python, motor financiero con `Decimal`.
- Base de datos: PostgreSQL con volumen persistente.
- Todo empaquetado localmente: sin CDN, sin claves de API y sin internet una vez instalado.

## 1. Requisitos

- Docker Desktop (o Docker Engine) con Docker Compose v2.
- Nada más: el catálogo de cuentas y los datos del caso vienen en los archivos *seed*.

## 2. Inicio en un solo comando

```bash
cp .env.example .env          # credenciales locales de PostgreSQL y puertos
docker compose up --build -d
```

Al terminar, abra **http://localhost:8080**.

| Servicio | Qué hace | Puerto en el host |
|---|---|---|
| `db` | PostgreSQL 16 con volumen `altamira_db_data` y healthcheck | no se publica |
| `init` | Aplica migraciones y carga los seeds (transaccional e idempotente) | — |
| `api` | FastAPI; espera a que `init` termine con éxito | 8000 (`/api/docs`) |
| `web` | Interfaz y proxy `/api` hacia la API | 8080 |

### Consultar la carga inicial

```bash
docker compose logs init
```

Debe mostrar las migraciones aplicadas, las cuentas creadas y, por período, el número de
cuentas y las sumas de Debe y Haber. La carga falla con un mensaje claro si algún dato no
cumple las validaciones (50 cuentas en 2025, balanza cuadrada en 20,116,250 por lado,
padres existentes, importes no negativos).

### Detener sin perder datos

```bash
docker compose down           # conserva el volumen y las ediciones
docker compose up -d          # vuelve a levantar con los mismos datos
```

Una segunda inicialización no duplica cuentas ni sobrescribe ediciones: el servicio `init`
detecta que el caso ya está cargado e informa `sin_cambios`.

## 3. Restablecer los datos originales de Altamira

En la barra superior, **Restablecer datos originales** pide confirmación explícita y
recarga el caso base desde los seeds inmutables en una sola transacción. No borra el
volumen, conserva las cuentas que usted haya creado y no toca los demás escenarios.
Equivalente por API:

```bash
curl -X POST "http://localhost:8000/api/admin/reset?confirm=RESTABLECER"
```

## 4. Los siete módulos

| Módulo | Qué calcula |
|---|---|
| 1. Captura de datos | Balanza y estados editables por período, validación Debe = Haber o Activos = Pasivos + Capital, parámetros, productos, referencias de industria y movimientos de flujo |
| 2. Estado de resultados | Ventas netas, costo de ventas, utilidad bruta, UAII, UAI, ISR calculado al 25%, utilidad neta y UPA |
| 3. Balance general | Comparativo con contracuentas restadas, patrimonio de cierre y conciliación de utilidades retenidas |
| 4. Flujo de efectivo | Método indirecto, conciliación exacta con Caja y bancos, y FCL |
| 5. Razones financieras | Las 13 razones con industria, diferencia, tendencia, semáforo del 10% y Du Pont |
| 6. Análisis horizontal y vertical | Variación absoluta y relativa por cuenta y subtotal, análisis vertical y dos gráficos |
| 7. Indicadores complementarios | Escudo fiscal, costo después de impuestos, valor en libros y P/U, ventas por producto, utilidad frente a flujo, Du Pont descompuesto y costo de la política de crédito |

Cada módulo exporta a **XLSX** y **PDF** con el período, las fórmulas o los resultados
pertinentes y la alerta de provisionalidad cuando alguna conciliación falla.

## 5. Cómo trabajar en las tablas

- Doble clic o `F2` para editar; `Enter` baja, `Tab` avanza, las flechas navegan.
- Pegue rangos tabulados desde Excel. Si la primera columna es un código de cuenta, el
  pegado se mapea por código; si no, se aplica posicionalmente desde la celda activa.
  **Si una sola fila del lote es inválida, no se guarda ninguna** y se indican fila, campo
  y motivo.
- `Shift` + flechas selecciona varias filas; `Supr` pone en cero la selección.
- Las celdas de entrada y las calculadas se distinguen visualmente y por etiqueta de
  estado; al pulsar `ƒ` en un resultado se muestra su fórmula, su sustitución y las cuentas
  fuente.
- El guardado es automático en cada edición válida, con estados *guardando / guardado /
  error* en la barra superior. Una edición fallida se conserva en la celda para reintentar.
- **+ Agregar cuenta** ofrece buscar en el catálogo completo (incluidas las cuentas del
  Excel original que el caso no usa) o crear una cuenta nueva por código y nombre, con
  detección automática de jerarquía, padre, naturaleza y rubro.

## 6. Estructura del repositorio

```text
compose.yaml              Servicios db, init, api y web
.env.example              Credenciales locales y puertos
backend/
  app/engine/             Motor financiero (sin dependencias de UI ni de base de datos)
  app/api/                Endpoints REST
  app/export/             Reportes XLSX y PDF
  app/initdb.py           Migraciones + carga automática (servicio init)
  app/seedstore.py        Carga idempotente y restablecimiento
  migrations/001_init.sql Esquema versionado
  seed/                   Datos de carga generados de los anexos del PRD
  seed/generate_seed.py   Generador de los seeds a partir del PRD
  tests/                  Pytest: motor, exportación e integración API/DB
frontend/src/             Interfaz React (9 pantallas + grid editable)
e2e/                      Playwright: pruebas de extremo a extremo sobre el navegador
docs/                     Manual de usuario, decisiones e informe ejecutivo
```

## 7. Pruebas

### Unitarias e integración (Pytest)

```bash
# Motor financiero y exportación (no requieren base de datos)
docker compose run --rm api python -m pytest tests/test_engine_altamira.py tests/test_exports.py

# Todo, incluida la integración API + PostgreSQL
docker compose run --rm api python -m pytest
```

### Extremo a extremo (Playwright)

Con el entorno levantado, una vez por máquina:

```bash
cd e2e
npm install
npm run install:browser
```

Y después:

```bash
cd e2e && npm test
```

Conducen un navegador real contra `http://localhost:8080` y recorren las nueve pantallas:
edición de celdas con autoguardado, pegado de rangos desde Excel con lote atómico, alta de
cuentas desde el catálogo y creación por código sugerido, edición directa de partidas en
los estados financieros, semáforo y Du Pont, descarga real de los XLSX y PDF de cada
módulo, escenarios aislados y restablecimiento del caso. Las pruebas que escriben datos
trabajan sobre un escenario duplicado que crean y eliminan ellas mismas, así que el caso
base no queda alterado. `npm run report` abre el informe HTML y `npm run test:headed`
muestra el navegador.

| Ejecución | Qué cubre |
|---|---|
| `npm test` | toda la suite E2E en serie |
| `npm test -- captura.spec.ts` | solo el módulo de captura |
| `npm run test:ui` | modo interactivo de Playwright |

Las pruebas de Pytest validan las referencias 2024 del enunciado **contra los cálculos del
motor**:
utilidad neta 458,250 y UPA 2.29; activos totales 6,985,250 y patrimonio 3,376,250; flujo
de operación 734,250, caja final 437,250 y FCL 227,250. Para 2025 comprueban UAI 278,000,
ISR 69,500, utilidad neta 208,500, retenidas 2,101,750, caja final 337,750 con
conciliación cero, escudo fiscal 106,500 y ventas por producto 9,540,000 sin diferencia.

## 8. Regenerar los seeds desde el PRD

Los archivos de `backend/seed/` se versionan y se generan de los anexos A–E:

```bash
python backend/seed/generate_seed.py PRD_Sistema_Financiero_Altamira_v3.0.md
```

El generador normaliza los códigos como texto, conserva los nombres del Excel original,
registra el nombre del caso como alias, aplica las excepciones de naturaleza y verifica que
el caso tenga 50 cuentas y que la balanza 2025 cuadre antes de escribir.

## 9. Notas de alcance

- Sin inicio de sesión, sin autenticación y sin módulo de respaldo o importación de
  respaldos; uso local.
- El ISR es siempre calculado (25% sobre la UAI positiva) y no admite edición por interfaz
  ni por API; el ISR de los datos originales se conserva como referencia histórica y, si
  difiere, el sistema lo avisa.
- Las decisiones pendientes del PRD se implementaron según su propuesta heredada y están
  documentadas en [docs/DECISIONES.md](docs/DECISIONES.md); ninguna se cerró por inferencia
  silenciosa.
