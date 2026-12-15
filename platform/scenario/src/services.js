// Service catalogue entries: variables, template expansion and config consistency checks.

export const serviceRef = (x) => (typeof x === 'string' ? { name: x, vars: {} } : { name: x.name, vars: x.vars ?? {} });

const SAFE = /^[A-Za-z0-9._/-]+$/;
const asArray = (v) => (Array.isArray(v) ? v : [v]);

export function templateVars(text) {
  return [...String(text).matchAll(/\{\{([a-z][a-z0-9_]*)\}\}/g)].map((m) => m[1]);
}

// Effective variable values for a service entry on a host. Returns {values, errors: [message]}.
export function resolveVars(def, overrides = {}) {
  const values = {};
  const errors = [];
  for (const [k, spec] of Object.entries(def.vars ?? {})) values[k] = spec.default;
  for (const [k, v] of Object.entries(overrides)) {
    const spec = def.vars?.[k];
    if (!spec) {
      errors.push({ key: k, message: `unknown variable '${k}' (this service has: ${Object.keys(def.vars ?? {}).join(', ') || 'none'})` });
      continue;
    }
    values[k] = v;
  }
  for (const [k, v] of Object.entries(values)) {
    const spec = def.vars[k];
    const items = asArray(v);
    if (items.length === 0) errors.push({ key: k, message: `variable '${k}' must not be empty` });
    for (const it of items) {
      if (!SAFE.test(String(it))) errors.push({ key: k, message: `value ${JSON.stringify(it)} of '${k}' may only contain letters, digits and . _ / -` });
      else if (spec.choices && !spec.choices.map(String).includes(String(it))) errors.push({ key: k, message: `'${it}' is not allowed for '${k}' (choices: ${spec.choices.join(', ')})` });
    }
  }
  return { values, errors };
}

export function expand(text, values) {
  return text.replace(/\{\{([a-z][a-z0-9_]*)\}\}/g, (_, k) => asArray(values[k]).join(' '));
}

// Values the config_check allows for its directive: `allowed` expanded once per item of the list variable.
export function allowedConfigValues(check, values) {
  const vars = [...new Set(templateVars(check.allowed))];
  if (vars.length !== 1) return [check.allowed];
  return asArray(values[vars[0]]).map((item) => check.allowed.replace(`{{${vars[0]}}}`, String(item)));
}

// Values of DIRECTIVE (case-insensitive) in a config file's text.
export function directiveValues(text, directive) {
  const out = [];
  for (const line of text.split('\n')) {
    const m = /^\s*(\S+)\s+(\S+)/.exec(line);
    if (m && m[1].toLowerCase() === directive.toLowerCase()) out.push(m[2]);
  }
  return out;
}
