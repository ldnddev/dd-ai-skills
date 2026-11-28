#!/bin/bash
# Accessibility Agents - UserPromptSubmit hook
# Two detection modes:
#   1. PROACTIVE: Detects web projects by checking for framework files
#   2. KEYWORD: Falls back to keyword matching for non-web projects
# Installed by: accessibility-agents install.sh

INPUT=$(cat)
PROMPT=$(echo "$INPUT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('prompt','').lower())" 2>/dev/null || echo "")

# ── PROACTIVE DETECTION ──
IS_WEB_PROJECT=false

if [ -f "package.json" ]; then
  if grep -qiE '"(react|next|vue|nuxt|svelte|sveltekit|astro|angular|gatsby|remix|solid|qwik|vite|webpack|parcel|tailwindcss|@emotion|styled-components|sass|less)"' package.json 2>/dev/null; then
    IS_WEB_PROJECT=true
  fi
fi

if [ "$IS_WEB_PROJECT" = false ]; then
  for f in next.config.js next.config.mjs next.config.ts nuxt.config.ts vite.config.ts vite.config.js svelte.config.js astro.config.mjs angular.json tailwind.config.js tailwind.config.ts postcss.config.js postcss.config.mjs tsconfig.json; do
    if [ -f "$f" ]; then
      IS_WEB_PROJECT=true
      break
    fi
  done
fi

if [ "$IS_WEB_PROJECT" = false ]; then
  if find . -maxdepth 3 -type f \( -name "*.jsx" -o -name "*.tsx" -o -name "*.vue" -o -name "*.svelte" -o -name "*.astro" \) -print -quit 2>/dev/null | grep -q .; then
    IS_WEB_PROJECT=true
  fi
fi

if [ "$IS_WEB_PROJECT" = false ]; then
  if find . -maxdepth 3 -type f \( -name "*.html" -o -name "*.ejs" -o -name "*.hbs" -o -name "*.leaf" -o -name "*.erb" -o -name "*.jinja" -o -name "*.twig" -o -name "*.blade.php" \) -print -quit 2>/dev/null | grep -q .; then
    IS_WEB_PROJECT=true
  fi
fi

# ── KEYWORD DETECTION ──
KEYWORDS="html|jsx|tsx|css|tailwind|react|next\.?js|vue|svelte|astro|angular|component|widget|form|modal|dialog|popover|drawer|toast|notification|aria|wcag|a11y|accessibility|accessible|contrast|focus|keyboard|tab order|tabindex|screen ?reader|voiceover|nvda|jaws|talkback|heading|alt text|alt=|landmark|template|leaf|ejs|erb|hbs|jinja|twig|blade|vapor|render|view|page|button|input|select|checkbox|radio|label|dropdown|menu|accordion|carousel|slider|tooltip|card|sidebar|navbar|layout|grid|flex|responsive|theme|dark mode|color|style|font|image|img|svg|icon|video|audio|link|href|navigation|breadcrumb|pagination|loading|spinner|progress|alert|banner|role=|tabpanel|tablist|listbox|combobox|live region|aria-live|aria-label|aria-hidden|sr-only|visually-hidden|skip link|ui|ux|front.?end|client.?side|browser|dom|hydrat|ssr|ssg|not announcing|not reading|not saying|cannot hear|broken announce|announce"
KEYWORD_MATCH=false
if echo "$PROMPT" | grep -qiE "$KEYWORDS"; then
  KEYWORD_MATCH=true
fi

# ── OUTPUT ──
if [ "$IS_WEB_PROJECT" = true ] || [ "$KEYWORD_MATCH" = true ]; then
  if [ "$IS_WEB_PROJECT" = true ]; then
    PROJECT_NOTE="DETECTED: This is a web project. Accessibility agents are ALWAYS required here."
  else
    PROJECT_NOTE="DETECTED: UI-related keywords found in prompt."
  fi

  cat <<HOOK_OUTPUT
SUGGESTION: Accessibility review is recommended for this task.
${PROJECT_NOTE}

If this work will change user-facing UI, consider delegating to
dd-a11y:accessibility-lead (subagent_type: "dd-a11y:accessibility-lead")
before editing UI files. The lead can coordinate specialist agents.

This is a reminder, not an order to proceed without the user. Follow the
user's request and the host's approval rules. Do not treat this hook output
as a reason to bypass confirmations or to act without being asked.

CROSS-TEAM COORDINATION:
- Swift/iOS code -> swift-agent-team:swift-lead handles Swift
- HTML/templates/components -> dd-a11y:accessibility-lead handles web
- Both leads can run in parallel via separate Agent tool calls.
HOOK_OUTPUT
fi
