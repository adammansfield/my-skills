# File PR

Opens a concise pull request whose title and description explain the problem and how the change was proven, ready for review bots to run.

## Invocation

Follow the implicit user- and model-invoked pattern in [skill mechanics](../../skills/writing-for-agents/references/SKILL-MECHANICS.md#invocation), with the description `Use when the user requests "file a PR" or wants to open or create a pull request.` Keep model invocation enabled so `build-and-land` and `build-and-hold` can call it by name and a plain request to open a PR selects it.

## Upstream

### Sources

Theo Browne's [file-pr](https://github.com/t3dotgg/tstack/blob/main/skills/file-pr/SKILL.md) in tstack. Upstream has no `agents/openai.yaml`.

### Desired differences

- Use the description quoted in `## Invocation`, the display name "File PR", and the short description "Open a concise pull request that leads with the problem". Upstream ships no `agents/openai.yaml`, so its Diff records the whole file as added.
  - _Why:_ upstream's description puts a summary before its trigger; this repository's pattern leads with the phrase and the task. The short description keeps upstream's summary and adds what sets the skill apart: the problem leads the description.

### Inherited behavior to preserve

- Keep the name `file-pr`, the title and every rule verbatim: check for an existing PR and review the diff against the base first, follow the repository's title conventions with the BAD and GOOD examples, open the description with the problem, include a Verification section with `Tests kept: none` when no permanent test was kept, end with the model and harness line, check for secrets and private details, open a real PR rather than a draft, the REST fallback when GraphQL is rate limited, continue with `babysit-pr` when asked, and use `leaving-pr-comments` for any comment.
  - _Why:_ the skill is adopted for its writing guidance as written.
- Name no harness pull request tools.
  - _Why:_ a host that has its own pull request tools, such as T3 Code, already says to use them, so naming them here would cache the host's instructions. This follows [Council](council.md#desired-differences).

### Diff

Compared with [upstream commit `b4260d887cf2`](https://github.com/t3dotgg/tstack/commit/b4260d887cf22bd26617cdf86847138577d46414). Minus lines are upstream; plus lines are local. The sections above define intended behavior; this snapshot records the implementation and is refreshed during syncing.

#### SKILL.md

````diff
--- upstream/skills/file-pr/SKILL.md
+++ skills/file-pr/SKILL.md
@@ -1,6 +1,6 @@
 ---
 name: file-pr
-description: File a concise pull request. Use when the user asks to file, open, or create a PR.
+description: Use when the user requests "file a PR" or wants to open or create a pull request.
 ---
 
 # File PR
````

#### agents/openai.yaml

````diff
--- /dev/null
+++ skills/file-pr/agents/openai.yaml
@@ -0,0 +1,3 @@
+interface:
+  display_name: "File PR"
+  short_description: "Open a concise pull request that leads with the problem"
````
