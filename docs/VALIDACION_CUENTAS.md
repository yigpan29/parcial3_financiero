# Evidencia de validacion de cuentas y codificacion

## Estado de la version actual

La ultima ejecucion completa del backend aprobo **386 pruebas, sin fallos ni omisiones**, con PostgreSQL 16.4 disponible. Las **53 pruebas de Chromium** contra la API y PostgreSQL y las **25 pruebas del frontend** tambien pasaron; la compilacion termino correctamente. Se verificaron concurrencia real, creacion de cuentas, rechazos sin cambios en los saldos y persistencia al recargar el navegador. El alcance, el error de seleccion de escenario corregido y la evidencia estan en [VERIFICACION_POSTGRES_NAVEGADOR.md](VERIFICACION_POSTGRES_NAVEGADOR.md). No se verificaron Docker ni el reinicio completo de servicios en esta ejecucion.

Las expectativas vigentes estan en [CASOS_PRUEBA_CLASIFICACION_CUENTAS.md](CASOS_PRUEBA_CLASIFICACION_CUENTAS.md) y la ejecucion reproducible en [RESULTADOS_CASOS_CLASIFICACION.md](RESULTADOS_CASOS_CLASIFICACION.md). El verificador actualiza ese informe y falla si encuentra diferencias. Para las reglas consulte [ASIGNACION_CUENTAS_ROBUSTA.md](ASIGNACION_CUENTAS_ROBUSTA.md).

## Evidencia historica de versiones anteriores

Los resultados y commits que siguen se conservan como antecedente, con su alcance original. No describen la ejecucion de esta version.


Validacion local del 29 de noviembre de 2026, sobre
`e82da17ebf0573912992525d6d2c2655e8b4e238`. Este codigo contiene la integracion
de `origin/main` en `9769e90bf568f8e9d1d176e95dbe1ed556a4f3bf`, las mejoras de
cuentas y los ajustes del entorno de pruebas. Los cambios posteriores de
documentacion no modifican el codigo ejecutado.

El commit equivalente en `Cod_Cuentas` es
`237a03af93127bf5bce906824b1cd55f5fd3c7a4`. Los cambios probados en el worktree
`e82da17` se incorporaron mediante cherry-pick: los arboles de ambos commits
solo difieren en `docs/CODIFICACION_GUIADA.md`, sin diferencias en el codigo de
produccion, las pruebas ni su infraestructura.

## Entorno y aislamiento

Se utilizo PostgreSQL 16 real, Python 3.12, Node 22 y Chromium de la imagen
oficial de Playwright 1.49.1. El proyecto `altamira-cuentas-tests-final` creo su
propio volumen `altamira-cuentas-tests-final_test_db_data` y publico unicamente
los puertos locales 18080 y 18000. No se utilizo `altamira_db_data` ni se
restablecieron datos de la instalacion habitual.

Las etapas del entorno final se ejecutaron en serie: backend completo,
compilacion y pruebas completas del frontend, persistencia y navegador. Los
documentos requeridos por las pruebas del informe se montaron en solo lectura.
La comparacion de main utilizo otro proyecto y otro volumen, sin publicar
puertos y sin compartir datos con el entorno final.

## Resultados

| Verificacion | Resultado |
| --- | --- |
| Backend completo, incluida API PostgreSQL | 306 aprobadas, 1 fallo preexistente, 0 omitidas; 78.62 s |
| Carreras PostgreSQL incluidas en el backend | 3 aprobadas: duplicado concurrente, alta frente a PATCH y alta frente a DELETE |
| Compilacion del frontend | Aprobada |
| Todos los archivos de pruebas del frontend | 23 aprobadas, 0 fallidas, 0 omitidas |
| Persistencia despues de reinicios e init | Aprobada |
| Navegador Chromium | 45 aprobadas, 0 fallidas, 0 omitidas, sin reintentos; 4.1 min |

Las carreras retienen la transaccion del alta, comprueban el bloqueo real de
PostgreSQL y despues verifican las respuestas 201/422, la identidad unica de la
cuenta, la jerarquia intacta y la ausencia de auditoria parcial. El observador
usa AUTOCOMMIT para consultar conexiones nuevas sin reutilizar una instantanea
antigua de `pg_stat_activity`.

La persistencia crea su propio escenario, una cuenta bancaria con alias,
etiquetas y saldo y una compra de maquinaria. Compara los identificadores y
valores despues de reiniciar API/web, despues de reiniciar PostgreSQL/API/web y
despues de repetir la inicializacion. Tambien compara los totales del escenario
base y elimina al terminar los registros temporales.

El navegador comprobo la cadena grupo de dos segmentos → cuenta principal de
tres → subcuenta de cuatro. El nuevo padre sin clasificacion concluyente exige
un rubro explicito antes de permitir el alta. La fila nueva queda con saldo
cero y la balanza permanece cuadrada. Tambien pasaron la creacion guiada
existente, ediciones y recarga, pegado de Excel, aislamiento de escenarios,
restablecimiento del caso base, estados financieros y todas las exportaciones
XLSX/PDF cubiertas por la suite.

Se reviso visualmente la captura exitosa
`test-results/grupos-crea-grupo-cuenta-p-dd772-gnificado-y-rubro-explicito-chromium/creacion-guiada.png`.
Muestra el formulario de padres expandido, sus significados y los cuatro
campos independientes del codigo `1.4.01.01`.

## Fallo ya presente en main

El unico fallo del backend completo es
`tests/test_api.py::test_sugerencia_de_codigo_por_prefijo`, linea 123.
`GET /api/accounts/suggest?prefix=6` devuelve `6.8`, mientras esa prueba espera
`6.11`. El catalogo actual contiene los hijos `6.1` a `6.7`; otra prueba del
mismo main, `test_la_sugerencia_usa_el_siguiente_codigo_del_grupo`, exige `6.8`.

Se exporto el codigo original exacto de main `9769e90` y se ejecuto ese caso
contra una base PostgreSQL nueva con su propia inicializacion y API real
mediante TestClient. Reprodujo el mismo fallo `assert '6.8' == '6.11'`:
1 caso ejecutado, 1 fallido, 0 omitidos, 4.99 s. El proyecto de comparacion
`altamira-cuentas-tests-main` fue detenido conservando su volumen.

No se modificaron esa asercion, sus datos originales ni codigo ajeno para
obtener un resultado verde. Por ello la suite completa sigue fallando y no
debe presentarse como totalmente aprobada ni habilitar una fusion automatica.
El workflow ejecuta las demas verificaciones si el entorno se levanto, pero
conserva el estado fallido de cualquier etapa.

## Artefactos

Los archivos locales no versionados quedan en `.test-artifacts/`:

- `pytest-validado.log`: backend completo definitivo.
- `pytest-origin-main.log`: reproduccion del fallo sobre main original.
- `concurrencia-observador.log`: las tres carreras PostgreSQL.
- `frontend-final.log`: compilacion y las 23 pruebas del frontend.
- `persistencia-final.log`: comparaciones tras los dos reinicios e init.
- `e2e-final.log`, `playwright-report/` y `test-results/`: navegador y capturas.

Las instrucciones reproducibles del entorno estan en
[PRUEBAS_AISLADAS.md](PRUEBAS_AISLADAS.md).
