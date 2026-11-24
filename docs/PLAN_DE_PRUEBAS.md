# Plan de pruebas — dónde se verifica cada criterio del PRD

Tres niveles, todos automatizados:

| Nivel | Herramienta | Qué valida | Cómo se ejecuta |
|---|---|---|---|
| Motor financiero | Pytest | Las fórmulas contra los fixtures del Anexo E y los valores de aceptación | `docker compose run --rm api python -m pytest tests/test_engine_altamira.py` |
| Exportación | Pytest + openpyxl | Que cada módulo produzca XLSX y PDF válidos, con dos decimales y alertas | `… tests/test_exports.py` |
| API + PostgreSQL | Pytest + TestClient | Carga, validaciones de captura, escenarios, auditoría y restablecimiento | `docker compose run --rm api python -m pytest tests/test_api.py` |
| Extremo a extremo | Playwright | Las nueve pantallas con un navegador real, como las usa el sustentante | `cd e2e && npm test` |

Las referencias de 2024 del enunciado se validan **contra los cálculos del motor**, nunca
contra valores escritos a mano en los reportes.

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
| T20 | Clonar escenario y editar: caso base intacto | `test_api.py::test_clonar_escenario_deja_intacto_el_caso_base` · `escenarios.spec.ts` |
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
