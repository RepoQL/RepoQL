#!/usr/bin/env node
// Write each plugin's skills in full, from the skill sources in RepoQL.Core.
//
//   node scripts/inline-skills.mjs <RepoQL.Core>/src/L1/engine/RepoQL.Engine.Documentation/skills
//   (cd clawdbot && npm run sync:skills)      # then mirror them into the OpenClaw plugin
//
// A plugin ships every instruction its skills give. A skill never fetches its text at run time: plugin
// directories refuse a plugin whose instructions come from a server, because the text an agent follows was
// then never in the version that was reviewed.
//
// For every skill a plugin carries that has a source folder, this keeps the plugin's own frontmatter (its name
// and description are written for that agent), replaces the body with the source body, and copies the source's
// other files beside it. A route skill (ROUTES) has no source of its own: it keeps its opening and points at
// the effective-markdown files it routes to. Skills a plugin writes itself (OWNED) are never touched, except
// that a source file such a skill needs beside it (EXTRAS) is copied in.
//
// Every help:///skills/ address in the source becomes a path relative to the file that holds it. An address
// that reaches a skill the plugin does not carry, or a file that does not exist, fails the run.
//
// A source skill can also link to a help page beside the skills, by a relative path that only resolves in
// RepoQL.Core. That link becomes the page's help:/// address, which the agent reads through RepoQL. A line
// that transcludes help pages becomes the read call that returns them.
import { cpSync, existsSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "fs";
import { dirname, join, posix, relative, resolve } from "path";
import { fileURLToPath } from "url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SOURCE = process.argv[2] && resolve(process.argv[2]);

const PLUGINS = [
  "repoql",
  "repoql-codex",
  "repoql-cursor",
  "repoql-antigravity",
  "repoql-hermes",
  "repoql-opencode",
  "repoql-uplink",
  "repoql-uplink-antigravity",
];

/** Skills written in this repository for every plugin; each has no source or differs from it on purpose. */
const OWNED = new Set(["troubleshooting-repoql", "monitoring-repoql"]);

/** Skills one plugin writes for itself. */
const OWNED_BY = {
  "repoql-uplink": new Set(["using-uplinks"]),
  "repoql-uplink-antigravity": new Set(["using-uplinks"]),
};

/** Skills that route to one document type of effective-markdown: skill name → that type's folder. */
const ROUTES = {
  findings: "findings",
  flow: "flow",
  "north-star": "north-star",
  plan: "plan",
  "system-design": "design",
};

/** Source files a plugin's own skill carries beside it: plugin → skill → file name → source path. */
const EXTRAS = {
  "repoql-uplink": { "using-uplinks": { "setting-up.md": "using-uplinks/SKILL.md" } },
  "repoql-uplink-antigravity": { "using-uplinks": { "setting-up.md": "using-uplinks/SKILL.md" } },
};

/** Source wording about loading files through RepoQL. Each rule must match, so a reworded source fails the run. */
const FILE_RULES = {
  "research/SKILL.md": [
    {
      name: "brief for a general subagent",
      pattern: /give a general subagent the direction plus `help:\/\/\/skills\/research\/subagent\.md`/,
      replace: "give a general subagent the direction plus the full text of `help:///skills/research/subagent.md`",
    },
  ],
  "effective-markdown/SKILL.md": [
    {
      name: "how to read the guides",
      pattern:
        /Read every file you are going to apply in full, using `=> content`\. If you skim a guide, you will follow half of it\. You can load several files in one call by joining them with `;`, for example `[^`]+`\./,
      replace:
        "Read every file you are going to apply in full. If you skim a guide, you will follow half of it. Each path in this skill is relative to the file that names it.",
    },
    {
      name: "what a type folder holds",
      pattern: /`help:\/\/\/skills\/effective-markdown\/<folder>\/\*\.md` loads a type's guide/,
      replace: "The folder `<folder>/` holds a type's guide",
    },
  ],
};

if (!SOURCE || !existsSync(join(SOURCE, "effective-markdown", "SKILL.md"))) {
  console.error("Usage: node scripts/inline-skills.mjs <RepoQL.Core>/src/L1/engine/RepoQL.Engine.Documentation/skills");
  process.exit(1);
}

const failures = [];

for (const plugin of PLUGINS) {
  const skills = join(ROOT, "plugins", plugin, "skills");
  const carried = new Set(readdirSync(skills).filter((name) => statSync(join(skills, name)).isDirectory()));
  for (const name of [...carried].sort()) {
    if (OWNED.has(name) || OWNED_BY[plugin]?.has(name)) {
      for (const [file, from] of Object.entries(EXTRAS[plugin]?.[name] ?? {})) {
        const key = posix.join(name, file);
        const text = source(join(SOURCE, from));
        writeFileSync(join(skills, name, file), localize(applyRules(addressHelp(text, from, `${plugin}/${key}`), from), key, carried, skills, `${plugin}/${key}`));
      }
      continue;
    }
    const target = join(skills, name);
    const { frontmatter, body } = split(readFileSync(join(target, "SKILL.md"), "utf8"));
    if (ROUTES[name]) {
      writeFileSync(join(target, "SKILL.md"), frontmatter + route(name, body, carried, `${plugin}/${name}`));
    } else if (existsSync(join(SOURCE, name))) {
      rmSync(target, { recursive: true, force: true });
      cpSync(join(SOURCE, name), target, { recursive: true });
      for (const file of markdownFiles(target)) {
        const key = posix.join(name, relative(target, file).split("\\").join("/"));
        const text = source(file);
        const adapted = localize(applyRules(addressHelp(text, key, `${plugin}/${key}`), key), key, carried, skills, `${plugin}/${key}`);
        writeFileSync(file, key === `${name}/SKILL.md` ? frontmatter + split(adapted).body : adapted);
      }
    } else {
      failures.push(`${plugin}/${name}: no source folder, and the skill is not listed as owned or as a route`);
    }
  }
  console.log(`inlined  ${plugin}`);
}

for (const [file, rules] of Object.entries(FILE_RULES)) {
  for (const rule of rules) {
    if (!rule.applied) failures.push(`${file}: rule "${rule.name}" matched nothing`);
  }
}

if (failures.length) {
  console.error(`\n${failures.length} problem(s):`);
  for (const failure of [...new Set(failures)]) console.error(`  - ${failure}`);
  process.exit(1);
}

/** A source file's text with LF line endings, whichever way its checkout wrote them. */
function source(path) {
  return readFileSync(path, "utf8").replace(/\r\n/g, "\n");
}

/** The opening `---` block, kept verbatim, and everything after it. */
function split(text) {
  const match = /^---\r?\n[\s\S]*?\r?\n---\r?\n/.exec(text);
  return match ? { frontmatter: match[0], body: text.slice(match[0].length) } : { frontmatter: "", body: text };
}

/** A route skill's body: its own opening, then the effective-markdown files it applies. */
function route(name, body, carried, where) {
  if (!carried.has("effective-markdown")) failures.push(`${where}: routes to effective-markdown, which the plugin does not carry`);
  const folder = ROUTES[name];
  if (!existsSync(join(SOURCE, "effective-markdown", folder))) failures.push(`${where}: effective-markdown has no ${folder}/ folder`);
  const opening = body.split(/^## Load$/m)[0].trimEnd();
  return `${opening}

## Load

This skill applies the effective-markdown skill, which ships beside it. Read these in full before you write, each path relative to this file:

- \`../effective-markdown/SKILL.md\`: the hard rules for every document
- every file in \`../effective-markdown/${folder}/\`: the guide for this document type, and its exemplars

Then choose your audience in that skill's "Who will read it?" section, and read the audience guide it names.
`;
}

function applyRules(text, key) {
  for (const rule of FILE_RULES[key] ?? []) {
    const next = text.replace(rule.pattern, rule.replace);
    rule.applied ||= next !== text;
    text = next;
  }
  return text;
}

/**
 * Give a help page outside the skills its help:/// address. `key` is the source file's path under the skills
 * folder, so a link that climbs out of that folder names a page the plugin does not ship.
 */
function addressHelp(text, key, where) {
  const linked = text.replace(/\]\(((?:\.\.\/)+[^)#\s]+)(#[^)\s]*)?\)/g, (link, path, anchor = "") => {
    const page = posix.normalize(posix.join("skills", posix.dirname(key), path));
    if (page.startsWith("skills/")) return link;
    if (page.startsWith("../") || !existsSync(join(SOURCE, "..", page))) {
      failures.push(`${where}: ${path} names a help page that does not exist`);
      return link;
    }
    return `](help:///${page}${anchor})`;
  });
  return linked.replace(/^@(help:\/\/\/\S.*)$/gm, (line, address) => `\`read("${address}")\``);
}

/** Turn each help:///skills/ address into a path relative to the file at `key`, and check that it resolves. */
function localize(text, key, carried, skills, where) {
  return text.replace(/help:\/\/\/skills\/([a-z0-9-]+)\/([^\s`)"';]*)(?: => [a-z]+(?:: [a-z]+)?)?/g, (address, skill, rest) => {
    if (!carried.has(skill) && !existsSync(join(SOURCE, skill))) return address; // an example address, not a skill
    if (!carried.has(skill)) {
      failures.push(`${where}: ${address} reaches the skill "${skill}", which the plugin does not carry`);
      return address;
    }
    const literal = rest.split(/[*<]/)[0];
    if (!existsSync(join(skills, skill, literal)) && !existsSync(join(SOURCE, skill, literal))) {
      failures.push(`${where}: ${address} names a file that does not exist`);
    }
    const path = posix.relative(posix.dirname(key), posix.join(skill, rest)) || ".";
    return rest === "" || rest.endsWith("/") ? `${path}/` : path;
  });
}

function markdownFiles(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    return entry.isDirectory() ? markdownFiles(path) : entry.name.endsWith(".md") ? [path] : [];
  });
}
