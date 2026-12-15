// Loading scenario and catalogue YAML files.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import YAML from 'yaml';

const here = dirname(fileURLToPath(import.meta.url));
export const BUILTIN_CATALOGUE = join(here, '..', 'catalogue', 'services.yaml');

export function parseYaml(text, label) {
  const doc = YAML.parseDocument(text, { prettyErrors: true, uniqueKeys: true });
  if (doc.errors.length) {
    const msg = doc.errors.map((e) => e.message.split('\n')[0] + (e.linePos ? ` (line ${e.linePos[0].line})` : '')).join('; ');
    throw new Error(`${label}: invalid YAML: ${msg}`);
  }
  return doc.toJS();
}

export function loadYamlFile(file) {
  return parseYaml(readFileSync(file, 'utf8'), file);
}

export function loadCatalogue(file = BUILTIN_CATALOGUE) {
  return loadYamlFile(file) ?? {};
}
