# Architecture Audit Report Template (Phase 2)

Use this exact markdown template to generate the **Phase 2: Architecture Audit Report** and save it to `reports/audit-project-{N}.md`.

---

## Mandatory Formatting Rules

1. **Ordering**: Findings MUST be ordered strictly by severity:
   `CRITICAL` → `HIGH` → `MEDIUM` → `LOW`.
2. **Exact Locations**: Every finding MUST include the exact relative file path and 1-based line numbers (`File: <path>:<start_line>-<end_line>` or `File: <path>:<line>`).
3. **Minimum Coverage**: At least **5 findings** per project, including at least 1 `CRITICAL` or `HIGH`, at least 2 `MEDIUM`, at least 2 `LOW`, and explicit detection of **Deprecated APIs** where applicable.
4. **Confirmation Prompt**: When running interactively in CLI/chat, end Phase 2 with:
   `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]`

---

## Report Template

```markdown
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <project-directory-name>
Stack:   <Language> + <Framework>
Files:   <N> analyzed | ~<LOC> lines of code

## Summary
CRITICAL: <C> | HIGH: <H> | MEDIUM: <M> | LOW: <L>

## Findings

### [CRITICAL] <Finding Title>
File: <relative/path/to/file>:<line_start>-<line_end>
Description: <Clear technical explanation of what the code is doing wrong and why it violates security or MVC/SOLID.>
Impact: <Concrete risk to security, stability, testability, or maintainability.>
Recommendation: <Actionable fix describing which MVC layer/module should own this responsibility and how to rewrite it.>

### [HIGH] <Finding Title>
File: <relative/path/to/file>:<line_start>-<line_end>
Description: <Detailed description>
Impact: <Impact description>
Recommendation: <Actionable recommendation>

### [MEDIUM] <Finding Title>
File: <relative/path/to/file>:<line_start>-<line_end>
Description: <Detailed description>
Impact: <Impact description>
Recommendation: <Actionable recommendation>

### [LOW] <Finding Title>
File: <relative/path/to/file>:<line_start>-<line_end>
Description: <Detailed description (include Deprecated API details and modern replacement when applicable)>
Impact: <Impact description>
Recommendation: <Actionable recommendation>

================================
Total: <Total Count> findings
================================
```
