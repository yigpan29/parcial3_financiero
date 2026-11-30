# Plan de pruebas — dónde se verifica cada criterio del PRD

Niveles de verificacion automatizados:

| Nivel | Herramienta | Qué valida | Cómo se ejecuta |
|---|---|---|---|
| Motor financiero | Pytest | Las fórmulas contra los fixtures del Anexo E y los valores de aceptación | `docker compose run --rm api python -m pytest tests/test_engine_altamira.py` |
| Exportación | Pytest + openpyxl | Que cada módulo produzca XLSX y PDF válidos, con dos decimales y alertas | `… tests/test_exports.py` |
| API + PostgreSQL | Pytest + TestClient | Carga, validaciones de captura, escenarios, auditoría y restablecimiento | `docker compose run --rm api python -m pytest tests/test_api.py` |
| Extremo a extremo | Playwright | Las nueve pantallas con un navegador real, como las usa el sustentante | `cd e2e && npm test` |

Las referencias de 2024 del enunciado se validan **contra los cálculos del motor**, nunca
contra valores escritos a mano en los reportes.

## Casos actuales de asignacion de cuentas

El contrato vigente contiene **480 casos** y **172,032 combinaciones** en [CASOS_PRUEBA_CLASIFICACION_CUENTAS.md](CASOS_PRUEBA_CLASIFICACION_CUENTAS.md).
Se ejecuta con `.\.venv\Scripts\python.exe scripts/verify_documented_accounts.py --full`
desde la raiz. El informe distingue una entrada aceptada de una prueba negativa
aprobada porque rechazo correctamente la entrada. Las matrices financieras usan
codigos de cuatro segmentos; el ensayo prepara y revierte sus padres en SQLite.
Las regresiones estan en `backend/tests/test_documented_account_cases.py` y
`backend/tests/test_account_assignment_robustness.py`. Esta ejecucion no sustituye
las pruebas con PostgreSQL ni las del navegador.

### PostgreSQL y navegador sin Docker

Resultado de la ejecucion actual: [VERIFICACION_POSTGRES_NAVEGADOR.md](VERIFICACION_POSTGRES_NAVEGADOR.md).

Si PostgreSQL 16 esta instalado y Playwright tiene Chromium descargado, el
verificador `scripts/verify_postgres_browser.py` levanta el cluster temporal,
crea una base exclusiva `altamira_test_...`, aplica migraciones y seeds,
ejecuta Pytest y despues Playwright. Todos los procesos comparten la misma
ejecucion local; al terminar se apagan los servicios de pruebas. Los logs y
resultados JUnit quedan en `.test-artifacts/`.

El cluster debe inicializarse dentro de `.test-artifacts/` con `initdb` y un
superusuario `codex_test`. El script rechaza directorios externos a esa carpeta.
Ejemplo desde PowerShell, con las rutas de PostgreSQL y Chromium instalados:

```powershell
& .\.venv\Scripts\python.exe scripts/verify_postgres_browser.py `
  --pg-bin 'C:\Program Files\PostgreSQL\16\bin' `
  --pg-data .test-artifacts/postgres/data-explicit `
  --browsers "$env:USERPROFILE\AppData\Local\ms-playwright"
```

Usa puertos locales 55433 (PostgreSQL), 18000 (API) y 18080 (frontend).
`--backend-only` y `--browser-only` permiten repetir una etapa; cada ejecucion
crea una base nueva salvo que se indique expresamente `--database-name`.

## Cobertura de las pruebas obligatorias (secciones 10 y 13.3 del PRD)

| ID | Prueba | Dónde se verifica |
|---|---|---|
| T01 | Docker en base vacía: carga completa, 50 cuentas 2025 | `test_api.py::test_carga_inicial_completa` · salida de `docker compose logs init` |
| T02 | Reinicio: persistencia sin duplicados | `test_api.py::test_segunda_carga_no_duplica` |
| T03 | Balanza original 2025 con Debe/Haber 20,116,250 | `test_engine_altamira.py::test_balanza_2025_cuadra_en_20116250` · `captura.spec.ts` |
| T04 | Cambiar un saldo sin contrapartida: alerta y reporte provisional | `test_api.py::test_descuadre_guarda_con_alerta_y_queda_provisional` · `captura.spec.ts` |
| T05 | Código válido nuevo: clasificación y agregación correctas | `test_api.py::test_crear_cuenta_valida_y_disponible_en_otros_periodos` · `captura.spec.ts` |
| T06 | Código duplicado o padre inválido: rechazo en UI y API | `test_api.py::test_rechazo_de_cuentas_invalidas` |
| T07 | Contracuenta: reduce el rubro sin doble contabilización | `test_engine_altamira.py::test_contracuentas_restan_dentro_de_su_rubro` |
| T08 | Balance 2024: total 6,985,250 y patrimonio 3,376,250 | `test_engine_altamira.py::test_balance_2024_contra_fixtures` |
| T09 | Resultados 2024: UN 458,250 y UPA 2.29 | `test_engine_altamira.py::test_resultados_2024_contra_fixtures` |
| T10 | Resultados 2025: UN 208,500 e ISR 69,500 | `test_engine_altamira.py::test_resultados_2025` · `estados.spec.ts` |
| T11 | Retenidas 2025: 2,101,750 | `test_engine_altamira.py::test_retenidas_2025` · `estados.spec.ts` |
| T12 | Flujo 2024: operación 734,250, caja 437,250, FCL 227,250 | `test_engine_altamira.py::test_flujo_2024_contra_fixtures` · `estados.spec.ts` |
| T13 | Flujo 2025: caja 337,750, cambio −99,500, conciliación cero | `test_engine_altamira.py::test_flujo_2025` · `estados.spec.ts` |
| T14 | 13 razones por año y Du Pont consistente | `test_engine_altamira.py::test_trece_razones_y_dupont` · `analisis.spec.ts` |
| T15 | Base horizontal cero o negativa | `test_engine_altamira.py::test_variacion_horizontal_con_base_cero_y_negativa` y `::test_cuenta_presente_solo_en_un_periodo_aparece_en_el_analisis` · `analisis.spec.ts` |
| T16 | Precio de mercado ausente: P/U en N/D | `test_api.py::test_precio_de_mercado_ausente_y_capturado` · `analisis.spec.ts` |
| T17 | Ventas por producto 9,540,000, diferencia cero | `test_engine_altamira.py::test_indicadores_complementarios` · `analisis.spec.ts` |
| T18 | Du Pont descompuesto: la suma de efectos iguala el cambio de ROE | `test_engine_altamira.py::test_dupont_descompuesto_suma_el_cambio_de_roe` · `analisis.spec.ts` |
| T19 | Pegar un rango con una fila inválida: no se guarda el lote | `test_api.py::test_lote_con_una_fila_invalida_no_guarda_nada` · `captura.spec.ts` |
| T20 | Clonar escenario por la API y editar: caso base intacto | `test_api.py::test_clonar_escenario_deja_intacto_el_caso_base` · `escenarios.spec.ts` |
| T21 | Cuenta nueva con impacto en flujo | `test_api.py::test_cuenta_nueva_con_impacto_en_flujo` |
| T22 | Cambiar intereses: UAII no cambia, sí UAI, ISR, UN y coberturas | `test_engine_altamira.py::test_cambiar_intereses_no_mueve_la_uaii` · `test_api.py::test_cambiar_intereses_recalcula_sin_tocar_la_uaii` |
| T23 | Seleccionar una cuenta del Excel no usada en el período | `test_api.py::test_agregar_cuentas_del_catalogo` · `captura.spec.ts` |
| T24 | Crear cuenta por código y nombre, disponible en otros períodos | `test_api.py::test_crear_cuenta_valida_y_disponible_en_otros_periodos` · `captura.spec.ts` |
| T25 | Grupo no imputable bloqueado y duplicado impedido | `test_api.py::test_agregar_cuentas_del_catalogo` · `captura.spec.ts` |
| T26 | Editar desde balance/resultados se refleja en captura y PostgreSQL | `test_api.py::test_edicion_desde_el_estado_financiero_actualiza_la_captura` · `estados.spec.ts` |
| T27 | ISR calculado, aviso de diferencia y rechazo de edición directa | `test_api.py::test_el_isr_no_es_editable` · `estados.spec.ts` · `captura.spec.ts` |
| T28 | Prefijo 6: muestra Gastos y sugiere el código disponible | `test_api.py::test_sugerencia_de_codigo_por_prefijo` · `captura.spec.ts` |
| T29 | Quitar una fila: cancelar no cambia nada, confirmar recalcula | `captura.spec.ts` · `test_api.py::test_quitar_fila_recalcula` |
| T30 | Descuadre: se guarda, alerta y resultados provisionales | `test_api.py::test_descuadre_guarda_con_alerta_y_queda_provisional` · `captura.spec.ts` |
| T31 | Exportar cada módulo a XLSX/PDF con alertas y dos decimales | `test_exports.py` · `test_api.py::test_exportacion_de_cada_modulo` · `exportacion.spec.ts` |
| T32 | Restablecer desde seeds con confirmación, sin alterar los seeds | `test_api.py::test_restablecer_caso_base` · `escenarios.spec.ts` |
| T33 | Sin login, modo oscuro exclusivo, operación local | `navegacion.spec.ts` |

## Recodificación del catálogo (mapeo v3)

| Qué se verifica | Dónde |
|---|---|
| Los códigos son exactamente los del mapeo, sin duplicados ni padres ausentes | `test_catalogo_v3.py::test_los_codigos_son_exactamente_los_del_mapeo` · `::test_no_hay_codigos_duplicados_y_todo_padre_existe` |
| Orden numérico y jerárquico por segmento (6.7 después de 6.6) | `test_catalogo_v3.py::test_el_catalogo_esta_ordenado_numerica_y_jerarquicamente` · `test_api_catalogo_v3.py::test_el_catalogo_llega_ordenado_numerica_y_jerarquicamente` |
| Se conservan las 154 cuentas del Excel, 5.4 Costos industriales y 2.2.04 Bonos | `test_catalogo_v3.py::test_se_conservan_las_cuentas_del_excel_y_los_grupos_pedidos` |
| Las 50 cuentas del caso están vinculadas una sola vez | `test_catalogo_v3.py::test_las_cuentas_del_caso_estan_vinculadas_una_sola_vez` · `test_api_catalogo_v3.py::test_el_catalogo_pasa_sus_propias_validaciones` |
| Una cuenta general admite saldo directo y conserva subcuentas | `test_catalogo_v3.py::test_las_cuentas_generales_admiten_saldo_y_subcuentas` · `test_api_catalogo_v3.py::test_una_cuenta_general_admite_saldo_directo` |
| Las cuentas 5, 12 y 34 usan subcuenta específica y su padre solo agrupa | `test_catalogo_v3.py::test_las_cuentas_del_caso_usan_subcuenta_especifica` · `test_api_catalogo_v3.py::test_las_cuentas_del_caso_usan_subcuenta_especifica` |
| Depreciación y amortización acumuladas son hermanas con rubros independientes | `test_catalogo_v3.py::test_depreciacion_y_amortizacion_acumuladas_son_hermanas` |
| La ronda 003 mueve las tres cuentas sin eliminar el padre | `test_catalogo_v3.py::test_la_segunda_ronda_mueve_las_tres_cuentas_a_su_subcuenta` |
| El saldo general y el de sus subcuentas no se duplican | `test_catalogo_v3.py::test_alcance_propio_suma_cada_importe_una_sola_vez` · `::test_alcance_incluye_subcuentas_excluye_los_importes_ya_contenidos` · `test_api_catalogo_v3.py::test_alcance_incluye_subcuentas_no_duplica_el_saldo` |
| El caso ya no tiene cuentas generales con saldo: duplicidad imposible | `test_catalogo_v3.py::test_el_caso_no_tiene_cuentas_generales_con_saldo` |
| Alcance indeterminado: avisa y pide aclaración sin tocar importes | `test_catalogo_v3.py::test_alcance_indeterminado_avisa_y_no_modifica_importes` |
| Un agrupador puro no admite saldos | `test_catalogo_v3.py::test_captura_en_un_agrupador_se_rechaza` · `test_api_catalogo_v3.py::test_un_agrupador_puro_no_admite_saldos` |
| Nombre del Excel arriba y nombre de Altamira debajo | `test_catalogo_v3.py::test_nombre_principal_del_excel_y_nombre_de_altamira_debajo` · `test_api_catalogo_v3.py::test_los_reportes_traen_el_nombre_de_altamira_como_segunda_linea` · `escenarios.spec.ts` |
| Búsqueda por código, nombre original y nombre de Altamira | `test_api_catalogo_v3.py::test_se_busca_por_codigo_nombre_original_y_nombre_de_altamira` · `escenarios.spec.ts` |
| Un alias no crea una cuenta independiente | `test_catalogo_v3.py::test_un_alias_no_crea_una_cuenta_independiente` |
| Un grupo con varios rubros no propone uno: pide elegirlo y ofrece las opciones | `test_catalogo_v3.py::test_grupo_con_varios_rubros_pide_elegir_el_rubro` |
| El rubro elegido en un grupo dudoso se guarda, completa el flujo y queda confirmado | `test_catalogo_v3.py::test_rubro_elegido_en_grupo_dudoso_se_guarda_y_queda_confirmado` · `::test_rubro_elegido_en_grupo_dudoso_debe_ser_compatible_con_la_raiz` |
| Un grupo con un solo rubro se clasifica sin preguntar | `test_catalogo_v3.py::test_grupo_con_un_solo_rubro_se_clasifica_sin_preguntar` |
| Los mapeos ya definidos no se vuelven a pedir; quedan los que requieren revisión | `test_catalogo_v3.py::test_los_mapeos_confirmados_no_se_vuelven_a_pedir` |
| Migración por identidad, sin reemplazos globales de código | `test_catalogo_v3.py::test_el_plan_de_migracion_no_hace_reemplazos_globales` |
| Los importes de Altamira no cambian de valor, solo de código | `test_catalogo_v3.py::test_los_importes_de_altamira_no_cambian_de_valor` · `::test_la_balanza_2025_sigue_cuadrando` |
| Cada ronda de la recodificación se aplica una sola vez y no duplica registros | `test_api_catalogo_v3.py::test_la_recodificacion_no_se_repite` · `test_api.py::test_segunda_carga_no_duplica` |
| Reiniciar no sobrescribe las ediciones del catálogo del usuario | `test_api_catalogo_v3.py::test_reiniciar_no_sobrescribe_las_ediciones_del_catalogo` |
| La sugerencia usa el siguiente código del grupo y ofrece aparte los libres | `test_api_catalogo_v3.py::test_la_sugerencia_usa_el_siguiente_codigo_del_grupo` · `test_api.py::test_sugerencia_de_codigo_por_prefijo` |
| Crear subcuenta bajo una cuenta general y conversión explícita de una específica | `test_api_catalogo_v3.py::test_crear_subcuenta_bajo_una_cuenta_general` · `::test_crear_subcuenta_bajo_una_cuenta_especifica_exige_conversion` |
| **Los resultados financieros son los mismos antes y después de migrar** | `test_catalogo_v3.py::test_los_resultados_financieros_no_cambian_tras_la_recodificacion` (estado de resultados, balance, retenidas, flujo, FCL, 13 razones, validación) y toda la batería previa de `test_engine_altamira.py`, que pasa sin cambios de valores |

## Lo que sigue siendo verificación manual

- **Operación sin internet (T33, parte offline).** El sistema no usa CDN ni servicios
  externos: fuentes del sistema, librerías empaquetadas en la imagen y sin claves de API.
  Comprobarlo exige desconectar la red de la máquina, algo que una prueba automatizada
  dentro del mismo entorno no demuestra.
- **Primera carga sobre una base realmente vacía (T01).** `test_carga_inicial_completa`
  valida el resultado de la carga; para repetirla desde cero:
  `docker compose down -v && docker compose up -d && docker compose logs init`.

## Notas de ejecución

- Las pruebas de API y las E2E comparten la base de datos, por eso corren en serie.
- Todo lo que escribe datos trabaja sobre un escenario duplicado que se crea y elimina en
  la propia prueba; el caso base queda como estaba.
- `escenarios.spec.ts` ensucia el caso base a propósito para probar el restablecimiento y
  lo deja restaurado al terminar; `global-setup.ts` verifica antes de cada ejecución que el
  caso base esté en su estado original y aborta con un mensaje claro si no lo está.
