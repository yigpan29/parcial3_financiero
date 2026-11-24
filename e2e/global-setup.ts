import { request } from '@playwright/test';
import type { FullConfig } from '@playwright/test';

/**
 * Comprueba que el entorno esté arriba y con los datos del caso cargados antes
 * de ejecutar ninguna prueba, para que un fallo de infraestructura no se
 * confunda con un fallo funcional.
 */
export default async function globalSetup(config: FullConfig) {
  const baseURL = (config.projects[0]?.use?.baseURL as string)
    ?? process.env.WEB_URL ?? 'http://localhost:8080';
  const context = await request.newContext({ baseURL });

  let health;
  try {
    const response = await context.get('/api/health', { timeout: 10_000 });
    if (!response.ok()) throw new Error(`HTTP ${response.status()}`);
    health = await response.json();
  } catch (error) {
    throw new Error(
      `No se pudo contactar el sistema en ${baseURL}.\n`
      + 'Levántelo antes de correr las pruebas E2E:\n\n'
      + '    docker compose up -d\n\n'
      + `Detalle: ${(error as Error).message}`,
    );
  }

  if (Number(health.cuentas) < 190 || Number(health.periodos) < 3) {
    throw new Error(
      'La base no tiene la carga inicial completa '
      + `(cuentas: ${health.cuentas}, periodos: ${health.periodos}).\n`
      + 'Revise "docker compose logs init".',
    );
  }

  const scenarios = await (await context.get('/api/scenarios')).json();
  const base = scenarios.scenarios.find((item: { is_base: boolean }) => item.is_base);
  if (!base) throw new Error('No existe el escenario base del caso Altamira.');

  const analysis = await (await context.get(
    `/api/analysis/${base.id}?target=2025&base=2024`)).json();
  if (analysis.income.totals.utilidad_neta !== '208500') {
    throw new Error(
      'El caso base no está en su estado original (utilidad neta 2025 distinta de 208,500). '
      + 'Use "Restablecer datos originales" antes de ejecutar las pruebas.',
    );
  }

  console.log(
    `[e2e] entorno listo en ${baseURL} · ${health.cuentas} cuentas · `
    + `${health.periodos} períodos · escenario base "${base.name}"`,
  );
  await context.dispose();
}
