# Pruebas de cuentas en un entorno independiente

`compose.test.yaml` usa el proyecto `altamira-cuentas-tests`, un volumen propio
`test_db_data` y los puertos locales 18080 (web) y 18000 (API). No utiliza el
volumen `altamira_db_data` de la aplicacion habitual. No hace falta un `.env`.

Desde la raiz del repositorio, con Docker Desktop iniciado:

```powershell
docker compose -f compose.test.yaml up --build -d --wait db api web
docker compose -f compose.test.yaml run --build --rm pytest
docker compose -f compose.test.yaml run --build --rm frontend_checks
python scripts/check_persistence.py
docker compose -f compose.test.yaml run --build --rm e2e
docker compose -f compose.test.yaml down
```

La prueba de persistencia crea un escenario independiente y una cuenta bancaria.
Guarda su alias, etiquetas y saldo, junto con una compra de maquinaria en el
escenario de prueba. Reinicia API/web y luego
PostgreSQL/API/web, vuelve a ejecutar la inicializacion y compara los registros.
Tambien comprueba que los resultados del escenario base no cambien. Al terminar
retira los registros que creo, conservando la bitacora de auditoria.

Para repetir la validacion con un volumen nuevo, se puede cambiar el nombre del
proyecto sin borrar el anterior. Detenga antes el proyecto anterior para liberar
los puertos, agregue `-p altamira-cuentas-tests-final` a cada comando de Compose
y ejecute la persistencia con el mismo nombre:

```powershell
python scripts/check_persistence.py --project altamira-cuentas-tests-final
```

Las pruebas E2E usan el Chromium incluido en la imagen oficial de Playwright;
no necesitan instalar un navegador en Windows. Sus capturas, trazas e informe
HTML quedan en `.test-artifacts/` y no se versionan.

La misma secuencia se ejecuta en GitHub Actions al subir `Cod_Cuentas`, `main`
o un pull request hacia `main`. `down` conserva el volumen de pruebas para poder
inspeccionarlo; nunca debe ejecutarse una limpieza sobre el compose habitual
para preparar esta suite.
