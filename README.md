[Download compatibility release v3.1.5](https://github.com/TheNINJALLO/endstone-super-enchants/releases/tag/v3.1.5).

> Compatibility update **3.1.5** targets **Endstone 0.11.16 / BDS 1.26.65.1**, protocol **2225**, Python **3.11+**. API level remains **0.11**. Keep configuration and player data when replacing the wheel. Earlier acceptance records below describe their original builds; current qualification is tracked in the workspace upgrade report.

<!-- endstone-professional-header:start -->
<p align="center">
  <img src="docs/assets/banner.svg" width="100%" alt="Endstone Super Enchants &mdash; Apply allowed enchants up to 32767; generate enchanted books. OP + tag &#39;opsec&#39; required">
</p>

<p align="center">
  <a href="https://github.com/TheNINJALLO/endstone-super-enchants/actions/workflows/wheel-release.yml"><img alt="Build" src="https://img.shields.io/github/actions/workflow/status/TheNINJALLO/endstone-super-enchants/wheel-release.yml?branch=main&amp;style=for-the-badge&amp;logo=githubactions&amp;logoColor=white&amp;label=Build"></a>
  <a href="https://github.com/TheNINJALLO/endstone-super-enchants/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/TheNINJALLO/endstone-super-enchants?display_name=tag&amp;style=for-the-badge&amp;label=Release"></a>
</p>

<p align="center">
  <img alt="Endstone 0.11.16" src="https://img.shields.io/badge/Endstone-0.11.16-52b7a8?style=flat-square">
  <img alt="API 0.11" src="https://img.shields.io/badge/API-0.11-63b8ff?style=flat-square">
  <img alt="BDS 1.26.65.1" src="https://img.shields.io/badge/BDS-1.26.65.1-8b7dff?style=flat-square">
  <img alt="Python >=3.11" src="https://img.shields.io/badge/Python-%3E=3.11-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white">
</p>

<p align="center">
  <strong>Apply allowed enchants up to 32767; generate enchanted books. OP + tag &#39;opsec&#39; required.</strong>
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> &bull;
  <a href="#how-to-use">How to use</a> &bull;
  <a href="#commands-and-permissions">Commands</a> &bull;
  <a href="#install">Install</a> &bull;
  <a href="https://github.com/TheNINJALLO/endstone-super-enchants/releases">Releases</a>
</p>

## Overview

Apply allowed enchants up to 32767; generate enchanted books. Every command requires the `opsec` tag. This release targets Endstone 0.11.15 and Minecraft Bedrock Dedicated Server 1.26.60.6, and is distributed as a Python wheel for direct installation in an Endstone server.

## What it does

- Force-applies supported enchantments up to level 32767 to held items or worn armor.
- Creates high-level enchanted books and removes enchantments from items or armor.
- Gates every command behind the `opsec` scoreboard tag.

## How to use

1. Grant a trusted operator the security tag with `/tag <player> add opsec`.
2. Hold the target item and use `/op_enchant`, or use the armor/book variants shown below.
3. Use `all` as the enchantment only when every supported enchantment is intended, and verify the target player before submitting.
4. Remove access with `/tag <player> remove opsec` when administrative work is finished.

## Commands and permissions

| Command / usage | What it does | Access |
|---|---|---|
| `/op_enchant <enchant: str> <level: int> [player: str]` | Apply enchantment(s) to held item (force, ignores item type) | Scoreboard tag `opsec` |
| `/op_enchant_armor <enchant: str> <level: int> [player: str]` | Apply enchantment(s) to all worn armor (force, ignores item type) | Scoreboard tag `opsec` |
| `/strip_enchants [player: str]` | Remove all enchantments from held item | Scoreboard tag `opsec` |
| `/strip_enchants_armor [player: str]` | Remove all enchantments from all worn armor | Scoreboard tag `opsec` |
| `/op_book <enchant: str> <level: int> [count: int]` | Give an enchanted book with stored enchantments | Scoreboard tag `opsec` |

## Compatibility

| Component | Supported version |
|---|---|
| Endstone | `0.11.15` |
| Endstone API | `0.11` |
| Bedrock Dedicated Server | `1.26.60.6` |
| Python | `>=3.11` |
| Plugin release | `v3.1.4` |

## Install

Download the wheel from the matching GitHub release:

```bash
gh release download v3.1.5 --repo TheNINJALLO/endstone-super-enchants --pattern "*.whl"
```

Copy the downloaded wheel into the server's `plugins/` directory, remove any older wheel for the same plugin, and restart Endstone.

> [!IMPORTANT]
> Use Endstone `0.11.15` with BDS `1.26.60.6`. Back up worlds and plugin data before upgrading a production server.

For example, hold a sword and run `/op_enchant sharpness 32767`. Use `all` for all supported enchants. Quote gamertags containing spaces: `/op_enchant sharpness 32767 "Example Player"`.

Version 3.1.5 uses a single optional-argument command definition for each command, fixes the native NBT fallback and enchant removal, checks metadata writes, and checks inventory capacity before creating books. Numeric enchant IDs come from the running registry instead of a legacy table, and `all` includes `lunge`. It reports failed operations explicitly and preserves enchanted metadata instead of falling back to an unenchanted `/give`. The local 0.11.15 server checks cover command parsing and item metadata; connected-player inventory/anvil behavior still needs an in-game check. The previously reported syntax error was not reproduced with the original command definitions.

## Configuration and secrets

Runtime databases, logs, local `.env` files, server directories, and root `config.toml` files are excluded from source releases. When an example configuration is provided, copy it locally and keep live tokens, passwords, webhook URLs, and server identifiers out of Git.

## Release automation

Every `v*` tag runs [the wheel release workflow](.github/workflows/wheel-release.yml), builds the package in a clean GitHub runner, stores the wheel as a workflow artifact, and attaches it to the matching GitHub release.
<!-- endstone-professional-header:end -->
