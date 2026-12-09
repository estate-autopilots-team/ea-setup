# Estate Autopilots: set up a computer in one step

**For EA team members.** Open the Claude app → **Code** tab, paste this one line and press Enter:

```
Set me up for Estate Autopilots: follow https://github.com/estate-autopilots-team/ea-setup
```

The EA bot sends you your own exact line, with your name and GitHub username in it, e.g.
`Set me up for Estate Autopilots as Osheen, GitHub osheen-ranaea: follow https://github.com/estate-autopilots-team/ea-setup`.
Setup then checks it is really your GitHub account (never the shared one).

Claude does the rest. You only:
- paste a code on a GitHub page and click **Authorize**;
- click the green **Join** button when the EA invitation shows up.

It ends with "You're ready ✅" and your tasks.

Other ways (same result):
- **Plugin:** type `/plugin marketplace add estate-autopilots-team/ea-setup`, then `/plugin install ea-setup@ea-setup`, then say **set me up**.
- **Terminal (needs Node):** `npx -y github:estate-autopilots-team/ea-setup --name <YourFirstName>`

**For Claude:** read [FOR-CLAUDE.md](FOR-CLAUDE.md) and follow it step by step.

This repo is public on purpose: it holds only the setup script and instructions, no client data and no secrets.
Everything private (tools, projects) is downloaded only after the person signs in to GitHub and the EA team lets them in.
