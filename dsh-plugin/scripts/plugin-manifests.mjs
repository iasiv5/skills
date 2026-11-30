// plugin-manifests.mjs — pure multi-harness plugin manifest validation and version sync.
// Covers all 6 repo-level manifests: Antigravity, Claude Code (plugin + marketplace),
// OpenAI Codex (plugin + marketplace), and Cursor.

export const MANIFEST_PATHS = [
  "plugin.json",
  ".claude-plugin/plugin.json",
  ".claude-plugin/marketplace.json",
  ".codex-plugin/plugin.json",
  ".agents/plugins/marketplace.json",
  ".cursor-plugin/plugin.json"
];

export const ALLOWED_AG_MANIFEST_KEYS = new Set([
  "name",
  "displayName",
  "version",
  "description",
  "logo",
  "suggestedPrompts",
  "author",
  "homepage",
  "repository",
  "disabled"
]);

const KEBAB_NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const LOGO_EXT_RE = /\.(?:svg|png|jpe?g|webp)$/i;
const URI_SCHEME_RE = /^[a-z][a-z0-9+.-]*:/i;

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

export function validateAgManifest(manifest, { pkgVersion, hasFile } = {}) {
  const errors = [];
  if (!isPlainObject(manifest)) return ["plugin.json must be a JSON object"];

  for (const key of Object.keys(manifest)) {
    if (!ALLOWED_AG_MANIFEST_KEYS.has(key)) {
      errors.push(`plugin.json contains unsupported top-level key "${key}" (Antigravity silently drops unknown keys)`);
    }
  }
  if (typeof manifest.name !== "string" || !KEBAB_NAME_RE.test(manifest.name)) {
    errors.push(`plugin.json "name" must be a non-empty lowercase kebab-case string (got ${JSON.stringify(manifest.name)})`);
  }
  if (typeof manifest.description !== "string" || manifest.description.trim().length === 0) {
    errors.push('plugin.json "description" must be a non-empty string');
  }
  if (manifest.displayName !== undefined && (typeof manifest.displayName !== "string" || manifest.displayName.trim().length === 0)) {
    errors.push('plugin.json "displayName" must be a non-empty string when present');
  }
  if (manifest.version !== undefined && (typeof manifest.version !== "string" || manifest.version.trim().length === 0)) {
    errors.push('plugin.json "version" must be a non-empty string when present');
  }
  if (pkgVersion !== undefined && manifest.version !== pkgVersion) {
    errors.push(`plugin.json "version" (${JSON.stringify(manifest.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
  }
  if (manifest.logo !== undefined) {
    if (typeof manifest.logo !== "string" || manifest.logo.trim().length === 0) {
      errors.push('plugin.json "logo" must be a non-empty relative path string');
    } else {
      const logo = manifest.logo;
      if (URI_SCHEME_RE.test(logo) || logo.startsWith("/") || logo.includes("\\") || logo.split("/").includes("..")) {
        errors.push(`plugin.json "logo" must be a plugin-relative POSIX path without URL scheme or ".." (got ${JSON.stringify(logo)})`);
      } else if (!LOGO_EXT_RE.test(logo)) {
        errors.push(`plugin.json "logo" must end with .svg/.png/.jpg/.jpeg/.webp (got ${JSON.stringify(logo)})`);
      } else if (typeof hasFile === "function" && !hasFile(logo)) {
        errors.push(`plugin.json "logo" target does not exist: ${logo}`);
      }
    }
  }
  if (manifest.suggestedPrompts !== undefined) {
    if (!Array.isArray(manifest.suggestedPrompts) || manifest.suggestedPrompts.length === 0 || manifest.suggestedPrompts.length > 3) {
      errors.push('plugin.json "suggestedPrompts" must be an array of 1 to 3 non-empty strings');
    } else if (manifest.suggestedPrompts.some((p) => typeof p !== "string" || p.trim().length === 0)) {
      errors.push('plugin.json "suggestedPrompts" entries must all be non-empty strings');
    }
  }
  if (manifest.author !== undefined) {
    const okStr = typeof manifest.author === "string" && manifest.author.trim().length > 0;
    const okObj = isPlainObject(manifest.author) && typeof manifest.author.name === "string" && manifest.author.name.trim().length > 0 &&
      (manifest.author.url === undefined || (typeof manifest.author.url === "string" && manifest.author.url.startsWith("https://")));
    if (!okStr && !okObj) errors.push('plugin.json "author" must be a non-empty string or { name, url?: "https://..." }');
  }
  if (manifest.homepage !== undefined && (typeof manifest.homepage !== "string" || !manifest.homepage.startsWith("https://"))) {
    errors.push('plugin.json "homepage" must be an https:// URL');
  }
  if (manifest.repository !== undefined) {
    const okStr = typeof manifest.repository === "string" && manifest.repository.startsWith("https://");
    const okObj = isPlainObject(manifest.repository) && typeof manifest.repository.url === "string" && manifest.repository.url.startsWith("https://");
    if (!okStr && !okObj) errors.push('plugin.json "repository" must be an https:// URL or { type?, url: "https://..." }');
  }
  if (manifest.disabled !== undefined && typeof manifest.disabled !== "boolean") {
    errors.push('plugin.json "disabled" must be a boolean');
  }
  return errors;
}

export function readManifestVersions(relPath, manifest) {
  if (!isPlainObject(manifest)) return [];
  if (relPath === ".claude-plugin/marketplace.json") {
    return [manifest.metadata?.version, manifest.plugins?.[0]?.version];
  }
  if (relPath === ".agents/plugins/marketplace.json") {
    return [manifest.plugins?.[0]?.version];
  }
  return [manifest.version];
}

export function applyVersionToManifest(relPath, manifest, version) {
  const next = structuredClone(manifest);
  let changed = false;
  if (relPath === ".claude-plugin/marketplace.json") {
    if (next.metadata && next.metadata.version !== version) {
      next.metadata.version = version;
      changed = true;
    }
    if (Array.isArray(next.plugins) && next.plugins[0] && next.plugins[0].version !== version) {
      next.plugins[0].version = version;
      changed = true;
    }
  } else if (relPath === ".agents/plugins/marketplace.json") {
    if (Array.isArray(next.plugins) && next.plugins[0] && next.plugins[0].version !== version) {
      next.plugins[0].version = version;
      changed = true;
    }
  } else if (next.version !== version) {
    next.version = version;
    changed = true;
  }
  return { changed, next };
}

export function validateMultiHarnessManifests(manifestsByPath, { pkgVersion, hasFile } = {}) {
  const errors = [];
  for (const rel of MANIFEST_PATHS) {
    const manifest = manifestsByPath?.[rel];
    if (!isPlainObject(manifest)) {
      errors.push(`${rel}: missing or not a JSON object`);
      continue;
    }
    if (rel === "plugin.json") {
      errors.push(...validateAgManifest(manifest, { pkgVersion, hasFile }));
      continue;
    }
    if (typeof manifest.name !== "string" || !KEBAB_NAME_RE.test(manifest.name)) {
      errors.push(`${rel}: "name" must be a non-empty lowercase kebab-case string`);
    }
    if (rel === ".claude-plugin/marketplace.json") {
      if (!isPlainObject(manifest.owner) || typeof manifest.owner.name !== "string" || !manifest.owner.name.trim()) {
        errors.push(`${rel}: "owner.name" must be a non-empty string`);
      }
      if (!isPlainObject(manifest.metadata)) {
        errors.push(`${rel}: "metadata" must be an object`);
      } else if (pkgVersion !== undefined && manifest.metadata.version !== pkgVersion) {
        errors.push(`${rel}: "metadata.version" (${JSON.stringify(manifest.metadata.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
      }
      if (!Array.isArray(manifest.plugins) || manifest.plugins.length === 0 || !isPlainObject(manifest.plugins[0])) {
        errors.push(`${rel}: "plugins" must contain at least one plugin entry`);
      } else {
        const p = manifest.plugins[0];
        if (p.source !== "./") errors.push(`${rel}: "plugins[0].source" must be "./" (got ${JSON.stringify(p.source)})`);
        if (pkgVersion !== undefined && p.version !== pkgVersion) {
          errors.push(`${rel}: "plugins[0].version" (${JSON.stringify(p.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
        }
      }
      continue;
    }
    if (rel === ".agents/plugins/marketplace.json") {
      if (!Array.isArray(manifest.plugins) || manifest.plugins.length === 0 || !isPlainObject(manifest.plugins[0])) {
        errors.push(`${rel}: "plugins" must contain at least one plugin entry`);
      } else {
        const p = manifest.plugins[0];
        if (!isPlainObject(p.source) || p.source.path !== "./") {
          errors.push(`${rel}: "plugins[0].source.path" must be "./"`);
        }
        if (pkgVersion !== undefined && p.version !== pkgVersion) {
          errors.push(`${rel}: "plugins[0].version" (${JSON.stringify(p.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
        }
      }
      continue;
    }
    if (typeof manifest.description !== "string" || !manifest.description.trim()) {
      errors.push(`${rel}: "description" must be a non-empty string`);
    }
    if (pkgVersion !== undefined && manifest.version !== pkgVersion) {
      errors.push(`${rel}: "version" (${JSON.stringify(manifest.version)}) != package.json "version" (${JSON.stringify(pkgVersion)})`);
    }
    if ((rel === ".codex-plugin/plugin.json" || rel === ".cursor-plugin/plugin.json") && manifest.skills !== "./skills") {
      errors.push(`${rel}: "skills" must be "./skills" (got ${JSON.stringify(manifest.skills)})`);
    }
  }
  if (typeof hasFile === "function" && !hasFile("skills")) {
    errors.push('repo root "skills/" directory does not exist');
  }
  return errors;
}
