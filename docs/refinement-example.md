# Real refinement output

The [timer refinement from issue #55](https://github.com/MBroholm/software-factory/issues/55#issuecomment-7775646071)
illustrates the rendered task. It uses prompt v3, template v1 and Gemini 3.5
Flash-Lite. This excerpt decodes HTML entities and omits the workflow-generated
Source and usage sections; it is not a newly generated example.

```markdown
## Goal
Add an optional turn timer that allows choosing a time limit before starting,
displays the countdown, and passes the turn when time expires.

## Why
Reason not supplied.

## Constraints
- Depends on: #53

## Acceptance criteria
- [ ] A time limit can be chosen before starting
- [ ] The countdown is displayed
- [ ] The turn is passed when time expires

## Questions for the project owner
- None supplied.
```

The comment reports 548 prompt tokens, 76 candidate tokens and 624 total tokens.
This is one refinement, not the total usage or cost of the task. The workflow adds
the issue URL, source digest, revision key, captured comment IDs and prompt/template
versions, followed by a notice that explicit owner approval is required.

The criteria describe the timer but do not repeat the prior desktop-fit
requirement. Owner review must check requirements that span issues, as well as
those explicitly supplied in the current task. The [dated completion record](../evidence/issue-55-turn-timer-completion-20261217.json)
retains the actual QA revision and outcome.

Passing automated checks does not replace owner acceptance of the requested
behavior and browser usability.
