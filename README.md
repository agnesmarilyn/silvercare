# SilverCare SG

Our capstone project: a website for seniors, hosted on Azure.
See it live at <https://app-silvercare-6u6bnx.azurewebsites.net>.

This guide is for group members who want to work on it with an AI such as Claude
or ChatGPT.

## 1. Set up (once)

1. Install [Git](https://git-scm.com/downloads) and
   [Python 3.13](https://www.python.org/downloads/).
2. Open a terminal in the folder where you want the project, and run:

   ```
   git clone https://dev.azure.com/ZulhardyR/gen-capstone/_git/gen-capstone
   ```

   Sign in with your school account if asked. You now have a `gen-capstone` folder.
3. Tell Git who you are, so your work is under your name:

   ```
   cd gen-capstone
   git config user.name "Your Name"
   git config user.email "your school email"
   ```

## 2. Connect your AI

Use an AI app that can open a folder on your computer:

| If you have | Use |
|---|---|
| Claude | [Claude Code](https://claude.com/product/claude-code) |
| ChatGPT | [Codex](https://openai.com/codex) |
| Another AI | Any coding agent that can open a folder |

Open the `gen-capstone` folder in it. An ordinary chat in your web browser can't
open the folder.

Then paste this **at the start of every new chat**:

```text
Before doing anything, read these files in this project:
1. AGENTS.md
2. Every file in docs/agent-rules/
3. docs/changelog/changelog.md and docs/changelog/bugfixes.md
4. docs/superpowers/specs/2026-12-11-silvercare-poc-design.md (the design)

Follow the rules in them. Then tell me in plain words what the project is, what is
already built, and the main rules you must follow. Don't change anything yet.
```

Check that its answer makes sense before you give it work.

## 3. Work on it

**Start** each new task from the latest version. Use a short name for your task:

```
git switch main
git pull
git switch -c feat/my-task
```

**Ask** your AI for one thing at a time. For example:

> Run the website on my computer so I can see it.

> Make the "Need help?" button bigger. Test it and update the changelog.

**Upload** it when you are happy:

```
git add .
git commit -m "Describe what you changed"
git push -u origin feat/my-task
```

## 4. Put it on the live site

1. Open [Pull requests](https://dev.azure.com/ZulhardyR/gen-capstone/_git/gen-capstone/pullrequests)
   and choose **New pull request**, from your branch into `main`.
2. Wait for the checks to pass. If one fails, paste the error into your AI, fix it,
   and upload again.
3. Look through the **Files** tab. Anything you didn't expect? Ask your AI about it.
4. Choose **Approve**, then **Complete**.
5. Open [Pipelines](https://dev.azure.com/ZulhardyR/gen-capstone/_build) and the run that
   just started. Wait for **Show planned changes**, then read the last lines of its
   **Plan** step. If it will **destroy** anything, stop and ask the group.
6. Choose **Review**, then **Approve**.
7. When it finishes, check the [live site](https://app-silvercare-6u6bnx.azurewebsites.net).

## 5. Undo a change

**Not merged yet?** Open the pull request and choose **Abandon**. The live site was
never changed.

**Already merged?** Revert it. This makes a new pull request that does the opposite:

1. Open [Pull requests](https://dev.azure.com/ZulhardyR/gen-capstone/_git/gen-capstone/pullrequests?_a=completed),
   choose **Completed**, and open the one you want to undo.
2. Choose **Revert**, keep `main` as the target, and confirm.
3. Create the pull request it offers.
4. Follow section 4 from step 2. The live site changes back only after the final
   **Approve**.

If it says there are **conflicts**, newer work touched the same lines. Ask your AI:

> Pull request NUMBER needs to be reverted, but there are conflicts. Start a new branch
> from the latest main, revert it there, keep everyone's newer work, and test it.

Want the change back later? Revert the revert the same way.

## Please don't

- Push straight to `main`.
- Put passwords, keys or real personal details in the code or your AI chat.
- Let your AI change anything in Azure.

Stuck? Paste the error into your AI, or ask the group.
