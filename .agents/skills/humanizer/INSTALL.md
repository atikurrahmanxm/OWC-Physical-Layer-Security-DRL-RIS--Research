# Install Humanizer Skill: Make AI Writing Sound Naturally Human (Cross-Agent Guide)

Copy the `humanizer/` folder into your coding agent's skills directory.

## 1. Google Antigravity

- **Project-scoped (recommended)**: place `humanizer/` at `.agents/skills/humanizer/` in your repository root (verified against Antigravity CLI 1.5.21 and built-in `agy-customizations/SKILL.md`).
- **Global (machine-wide)**: place `humanizer/` at `~/.gemini/config/skills/humanizer/` (documented in built-in `agy-customizations/SKILL.md`; machine-global reload not live-tested in this build).

## 2. Claude Code

- **Project-scoped**: place `humanizer/` at `.claude/skills/humanizer/` (docs: https://code.claude.com/docs/en/skills).
- **Global**: place `humanizer/` at `~/.claude/skills/humanizer/` (docs: https://code.claude.com/docs/en/skills).

## 3. OpenAI Codex / Cursor (Not Locally Live-Tested)

- **OpenAI Codex**: place `humanizer/` at `.agents/skills/humanizer/` (docs: https://developers.openai.com/codex/skills; not locally live-tested by this package).
- **Cursor**: reference `humanizer/SKILL.md` from `.cursor/rules/` or `AGENTS.md` (not locally live-tested; confirm discovery path in Cursor docs: https://docs.cursor.com/context/rules).

## 4. Verify Installation (Read-Only)

Run `scripts/verify.sh` using the directory where you installed `humanizer`:

```bash
# Antigravity / Codex project install:
bash .agents/skills/humanizer/scripts/verify.sh

# Antigravity global install:
bash ~/.gemini/config/skills/humanizer/scripts/verify.sh

# Claude Code project install:
bash .claude/skills/humanizer/scripts/verify.sh

# Claude Code global install:
bash ~/.claude/skills/humanizer/scripts/verify.sh
```
