// Library entry: load + validate + compile in one call.
import { dirname } from 'node:path';
import { loadYamlFile, loadCatalogue, parseYaml } from './load.js';
import { validateScenario, validateCatalogue, formatProblems } from './validate.js';
import { compile } from './compile.js';

export { validateScenario, validateCatalogue, formatProblems, compile, loadYamlFile, loadCatalogue, parseYaml };

export class ScenarioError extends Error {
  constructor(problems) {
    super(formatProblems(problems));
    this.problems = problems;
  }
}

// Compile a scenario file. Throws ScenarioError listing every problem when it is invalid.
export function compileFile(file, { catalogueFile } = {}) {
  const doc = loadYamlFile(file);
  const catalogue = loadCatalogue(catalogueFile);
  const catErrors = validateCatalogue(catalogue);
  if (catErrors.length) throw new ScenarioError(catErrors.map((e) => ({ path: `catalogue.${e.path}`, message: e.message })));
  const baseDir = dirname(file);
  const { errors, warnings } = validateScenario(doc, { catalogue, baseDir });
  if (errors.length) throw new ScenarioError(errors);
  return { files: compile(doc, catalogue, { baseDir }), warnings, doc };
}
