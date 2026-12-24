# Skills

These are plain markdown, usable by people or any agent.

Each folder holds one `SKILL.md`: a method the ForgeProof maintainers use to check that a check
actually checks something. The `name` / `description` header at the top lets agent tools that
load skill folders pick it up; people can simply read it.

| skill | what it is for |
|---|---|
| [`stop-condition-method`](stop-condition-method/SKILL.md) | setting thresholds and publishing measured rates with honest intervals |
| [`mutation-testing`](mutation-testing/SKILL.md) | proving a test suite tests something by killing mutants, and the limits of a KILLED verdict |
| [`gate-redteam`](gate-redteam/SKILL.md) | proving a gate, hook or validator works by having a non-author attack it |
| [`broken-pattern-corpus`](broken-pattern-corpus/SKILL.md) | testing a checker against deliberately broken code pairs, and growing that corpus |

Each file is a public rewrite of a private working note; its last line names the original
skill and the md5 of the private file at the time of copy.
