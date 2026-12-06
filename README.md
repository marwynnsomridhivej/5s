# 5s

Create temporary voice channels where only members of a stack can speak

## Getting Started

This project is currently WIP. Instructions will be added as functionality is
built.

### Invite

Use this [invite link](https://discord.com/oauth2/authorize?client_id=1573375640395321524)
to invite the bot with only the necessary permissions enabled.

## Commands

So far, only one command exists. This document will be updated whenever more
commands are added.

| Command   | Description                                                                            |
|-----------|----------------------------------------------------------------------------------------|
| `/create` | Creates a temporary voice channel with information provided in the configuration modal |

## Changelog

### 1.0.1-beta

#### Added

- Ensure selected category meets one of the following requirements to prevent
abuse:
  - Is the only selectable category
  - Already contains at least one voice channel

### 1.0.0-beta

#### Added

- This is the initial release beta version
- `/create` makes a temporary voice channel according to the configuration set
in the configuration modal upon command execution
- Temporary voice channels will automatically delete themselves when no more
stack members are connected
