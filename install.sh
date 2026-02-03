#!/bin/bash
#
# Install Claude Code Hooks Template
# Usage: ~/claude-hooks-template/install.sh [target-directory]
#

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET="${1:-.}"
TARGET="$(cd "$TARGET" && pwd)"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}Claude Code Hooks Installer${NC}"
echo "Template: $SCRIPT_DIR"
echo "Target:   $TARGET"
echo ""

# Check if target has existing .claude directory
if [ -d "$TARGET/.claude" ]; then
    echo -e "${YELLOW}Warning: .claude directory already exists at target${NC}"
    read -p "Backup existing and continue? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        BACKUP_DIR="$TARGET/.claude.backup.$(date +%Y%m%d%H%M%S)"
        mv "$TARGET/.claude" "$BACKUP_DIR"
        echo -e "${GREEN}Backed up to: $BACKUP_DIR${NC}"
    else
        echo "Aborted."
        exit 1
    fi
fi

# Create .claude directory structure
echo "Creating .claude directory structure..."
mkdir -p "$TARGET/.claude"

# Copy shared components (hooks, utils, status_lines, output-styles)
echo "Copying shared components..."
cp -r "$SCRIPT_DIR/.claude/hooks" "$TARGET/.claude/"
cp -r "$SCRIPT_DIR/.claude/status_lines" "$TARGET/.claude/"
cp -r "$SCRIPT_DIR/.claude/output-styles" "$TARGET/.claude/"

# Copy agents and commands (user may customize these)
echo "Copying agents and commands..."
cp -r "$SCRIPT_DIR/.claude/agents" "$TARGET/.claude/"
cp -r "$SCRIPT_DIR/.claude/commands" "$TARGET/.claude/"

# Copy settings.json
echo "Copying settings.json..."
cp "$SCRIPT_DIR/.claude/settings.json" "$TARGET/.claude/"

# Copy AI documentation (helps AI understand the hooks system)
echo "Copying AI documentation..."
cp -r "$SCRIPT_DIR/ai_docs" "$TARGET/"

# Copy CLAUDE.md (project-specific AI instructions)
if [ -f "$SCRIPT_DIR/CLAUDE.md" ]; then
    echo "Copying CLAUDE.md..."
    cp "$SCRIPT_DIR/CLAUDE.md" "$TARGET/"
fi

# Copy specs directory (plan templates for /plan_w_team)
if [ -d "$SCRIPT_DIR/specs" ]; then
    echo "Copying specs directory..."
    cp -r "$SCRIPT_DIR/specs" "$TARGET/"
fi

# Copy linter configs (referenced by validators)
echo "Copying linter configs..."
[ -f "$SCRIPT_DIR/ruff.toml" ] && cp "$SCRIPT_DIR/ruff.toml" "$TARGET/"
[ -f "$SCRIPT_DIR/ty.toml" ] && cp "$SCRIPT_DIR/ty.toml" "$TARGET/"

# Create logs directory
echo "Creating .logs directory..."
mkdir -p "$TARGET/.logs"

# Create example .env file for customization
if [ ! -f "$TARGET/.claude/hooks/.env" ]; then
    echo "Creating .env.example..."
    cat > "$TARGET/.claude/hooks/.env.example" << 'EOF'
# Claude Code Hooks Environment Configuration
# Copy this to .env and fill in your values

# Text-to-Speech (optional)
ELEVENLABS_API_KEY=
OPENAI_API_KEY=

# Your name for personalized messages
USER_NAME=

# GitHub token (for gh CLI, usually auto-detected)
# GITHUB_TOKEN=
EOF
    echo -e "${YELLOW}Note: Copy .claude/hooks/.env.example to .claude/hooks/.env and add your API keys${NC}"
fi

# Add .logs to .gitignore if it exists
if [ -f "$TARGET/.gitignore" ]; then
    if ! grep -q "^\.logs" "$TARGET/.gitignore"; then
        echo "Adding .logs to .gitignore..."
        echo -e "\n# Claude Code hooks logs\n.logs/" >> "$TARGET/.gitignore"
    fi
fi

echo ""
echo -e "${GREEN}✓ Installation complete!${NC}"
echo ""
echo "Installed:"
echo "  • .claude/hooks/       - Hook scripts and validators"
echo "  • .claude/agents/      - Team agents (builder, frontend, api, db, test)"
echo "  • .claude/commands/    - Slash commands (/plan, /build, etc.)"
echo "  • ai_docs/             - AI documentation (hooks, subagents, etc.)"
echo "  • specs/               - Plan templates"
echo "  • CLAUDE.md            - Project instructions for Claude"
echo ""
echo "Next steps:"
echo "  1. cd $TARGET"
echo "  2. cp .claude/hooks/.env.example .claude/hooks/.env"
echo "  3. Edit .claude/hooks/.env with your API keys"
echo "  4. Edit CLAUDE.md with project-specific instructions"
echo "  5. Customize .claude/settings.json as needed"
echo ""
echo "To update hooks later, re-run this script."
