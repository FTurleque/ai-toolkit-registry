#!/usr/bin/env node
// Regenerates the plugin's skills/ and commands/ folders from the OpenSpec CLI installed on this machine.
//
// The texts ship inside the @fission-ai/openspec npm package: this script asks the installed CLI
// for them. Skills are written exactly as `openspec init --scope global` writes them. Commands are
// the ones `openspec init --tools claude` writes under .claude/commands/opsx/, placed at the root of
// commands/ so that Claude Code registers them as /openspec:<id>, and their /opsx:<id> references
// are rewritten to that name. Running the script twice with the same CLI version changes nothing.
//
// Usage: node resources/sync-openspec.mjs [--check]
//   --check  exit 1 if skills/ or commands/ differs from what the installed CLI would write; write nothing.
// The package is looked up in npm's global folders; OPENSPEC_PACKAGE_DIR names it explicitly.

import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const PLUGIN_NAME = 'openspec';
const SKILL_PREFIX = 'openspec';
const SKILLS_FOLDER = 'skills';
const COMMANDS_FOLDER = 'commands';
const pluginRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const checkOnly = process.argv.includes('--check');

// Global node_modules folders where npm installs packages, found without running any program.
function globalModuleRoots() {
  const nodePrefix = path.dirname(path.dirname(process.execPath));
  const roots = [
    process.env.npm_config_prefix && path.join(process.env.npm_config_prefix, 'node_modules'),
    process.env.npm_config_prefix && path.join(process.env.npm_config_prefix, 'lib', 'node_modules'),
    process.env.APPDATA && path.join(process.env.APPDATA, 'npm', 'node_modules'),
    path.join(path.dirname(process.execPath), 'node_modules'),
    path.join(nodePrefix, 'lib', 'node_modules'),
  ];
  return [...new Set(roots.filter(Boolean))];
}

function locateOpenSpecPackage() {
  const explicitDir = process.env.OPENSPEC_PACKAGE_DIR;
  const candidates = explicitDir
    ? [explicitDir]
    : globalModuleRoots().map((root) => path.join(root, '@fission-ai', 'openspec'));
  const packageDir = candidates.find((candidate) => existsSync(path.join(candidate, 'package.json')));
  if (!packageDir) {
    throw new Error(`OpenSpec CLI not found in:\n  ${candidates.join('\n  ')}\n` +
      'Install it (npm install -g @fission-ai/openspec@latest) or set OPENSPEC_PACKAGE_DIR to its folder.');
  }
  return packageDir;
}

async function loadInternalModule(packageDir, relativePath) {
  return import(pathToFileURL(path.join(packageDir, 'dist', relativePath)).href);
}

function normalizeLineEndings(text) {
  return text.replaceAll('\r\n', '\n');
}

function toPosix(relativePath) {
  return relativePath.split(path.sep).join('/');
}

function listFilesUnder(folder) {
  if (!existsSync(folder)) return [];
  return readdirSync(folder, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => toPosix(path.relative(pluginRoot, path.join(entry.parentPath, entry.name))));
}

// Files the script owns: everything inside skills/openspec*/, and the .md files at the root of commands/.
function listManagedFiles() {
  const skillsDir = path.join(pluginRoot, SKILLS_FOLDER);
  const skillFiles = existsSync(skillsDir)
    ? readdirSync(skillsDir, { withFileTypes: true })
      .filter((entry) => entry.isDirectory() && entry.name.startsWith(SKILL_PREFIX))
      .flatMap((entry) => listFilesUnder(path.join(skillsDir, entry.name)))
    : [];
  const commandsDir = path.join(pluginRoot, COMMANDS_FOLDER);
  const commandFiles = existsSync(commandsDir)
    ? readdirSync(commandsDir, { withFileTypes: true })
      .filter((entry) => entry.isFile() && entry.name.endsWith('.md'))
      .map((entry) => `${COMMANDS_FOLDER}/${entry.name}`)
    : [];
  return [...skillFiles, ...commandFiles];
}

async function buildExpectedSkillFiles(packageDir, version) {
  const { expectedSkillFiles } = await loadInternalModule(packageDir, 'core/skill-installer.js');
  const expectedFiles = new Map();
  for (const [skillName, files] of expectedSkillFiles(version)) {
    for (const [fileName, text] of files) expectedFiles.set(`${SKILLS_FOLDER}/${skillName}/${fileName}`, text);
  }
  return expectedFiles;
}

async function buildExpectedCommandFiles(packageDir) {
  const { getCommandContents } = await loadInternalModule(packageDir, 'core/shared/skill-generation.js');
  const { claudeAdapter } = await loadInternalModule(packageDir, 'core/command-generation/adapters/claude.js');
  const commandContents = getCommandContents();
  const commandIds = new Set(commandContents.map((content) => content.id));
  const toPluginInvocation = (body) => body.replace(/\/opsx:([a-z-]+)/g,
    (reference, commandId) => (commandIds.has(commandId) ? `/${PLUGIN_NAME}:${commandId}` : reference));
  const expectedFiles = new Map();
  for (const content of commandContents) {
    const text = claudeAdapter.formatFile({ ...content, body: toPluginInvocation(content.body) });
    expectedFiles.set(`${COMMANDS_FOLDER}/${content.id}.md`, text);
  }
  return expectedFiles;
}

function readCurrentText(relativePath) {
  const target = path.join(pluginRoot, relativePath);
  return existsSync(target) ? normalizeLineEndings(readFileSync(target, 'utf8')) : undefined;
}

function listDifferences(expectedFiles) {
  const differences = [];
  for (const [relativePath, text] of expectedFiles) {
    const current = readCurrentText(relativePath);
    if (current !== text) differences.push(`${current === undefined ? 'missing' : 'changed'}: ${relativePath}`);
  }
  for (const relativePath of listManagedFiles()) {
    if (!expectedFiles.has(relativePath)) differences.push(`obsolete: ${relativePath}`);
  }
  return differences;
}

function removeEmptySkillFolders() {
  const skillsDir = path.join(pluginRoot, SKILLS_FOLDER);
  if (!existsSync(skillsDir)) return;
  const folders = readdirSync(skillsDir, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => path.join(entry.parentPath, entry.name))
    .sort((left, right) => right.length - left.length);
  for (const folder of folders) {
    if (readdirSync(folder).length === 0) rmSync(folder, { recursive: true, force: true });
  }
}

function writeExpectedFiles(expectedFiles) {
  for (const relativePath of listManagedFiles()) {
    if (!expectedFiles.has(relativePath)) rmSync(path.join(pluginRoot, relativePath), { force: true });
  }
  removeEmptySkillFolders();
  for (const [relativePath, text] of expectedFiles) {
    const target = path.join(pluginRoot, relativePath);
    mkdirSync(path.dirname(target), { recursive: true });
    writeFileSync(target, text);
  }
}

const packageDir = locateOpenSpecPackage();
const { version } = JSON.parse(readFileSync(path.join(packageDir, 'package.json'), 'utf8'));
const skillFiles = await buildExpectedSkillFiles(packageDir, version);
const commandFiles = await buildExpectedCommandFiles(packageDir);
const expectedFiles = new Map([...skillFiles, ...commandFiles]);
const differences = listDifferences(expectedFiles);
const skillCount = new Set([...skillFiles.keys()].map((relativePath) => relativePath.split('/')[1])).size;
const summary = `${skillCount} skills and ${commandFiles.size} commands from OpenSpec ${version}`;

if (checkOnly) {
  if (differences.length) {
    console.error(`skills/ and commands/ are not in sync with OpenSpec ${version}:\n  ${differences.join('\n  ')}`);
    process.exit(1);
  }
  console.log(`skills/ and commands/ match: ${summary}.`);
} else {
  writeExpectedFiles(expectedFiles);
  console.log(`Wrote ${summary}` + (differences.length ? ` (${differences.length} change(s)).` : ' (already up to date).'));
}
