export type CodeSegments = [string, string, string, string];

export const ROOT_NAMES: Record<string, string> = {
  '1': 'Activos', '2': 'Pasivos', '3': 'Capital (Patrimonio)',
  '4': 'Ingresos', '5': 'Costos', '6': 'Gastos',
};

export function compatibleCashflows(
  bucket: string, tags: string[], byBucket: Record<string, string[]>, byTag: Record<string, string[]>,
): string[] {
  return (byBucket[bucket] ?? []).filter((flow) => (
    tags.every((tag) => !byTag[tag] || byTag[tag].includes(flow))
  ));
}

export function splitCode(code: string): CodeSegments {
  const parts = code.split('.');
  return [parts[0] ?? '', parts[1] ?? '', parts[2] ?? '', parts[3] ?? ''];
}

export function canonicalPart(value: string, index: number): string {
  if (!/^[0-9]{1,2}$/.test(value) || Number(value) < 1 || Number(value) > (index === 0 ? 6 : 99)) return '';
  return index < 2 ? String(Number(value)) : String(Number(value)).padStart(2, '0');
}

export function codePrefix(parts: CodeSegments, length: number): string {
  const canonical = parts.slice(0, length).map(canonicalPart);
  return canonical.every(Boolean) ? canonical.join('.') : '';
}

export function editSegment(parts: CodeSegments, index: number, value: string): CodeSegments {
  const next = [...parts] as CodeSegments;
  next[index] = value;
  if (canonicalPart(value, index) !== canonicalPart(parts[index], index)) {
    for (let i = index + 1; i < 4; i += 1) next[i] = '';
  }
  return next;
}
