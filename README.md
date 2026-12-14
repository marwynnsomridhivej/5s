# 5s

Facilitates the organisation of 10 man League of Legends customs.

## Getting Started

Server members with permission to add bots should use this
[invite link](https://discord.com/oauth2/authorize?client_id=1573375640395321524)
to invite the bot with only the necessary permissions enabled.

## Commands

| Command   | Description                                                                                |
|-----------|--------------------------------------------------------------------------------------------|
| `/admin`  | Configure per-server bot administrators                                                    |
| `/create` | Creates a temporary voice channel with information provided in the configuration modal     |
| `/poll`   | Creates an availability poll for the current week (requires bot administrator designation) |

## Changelog

### 1.1.0-beta

#### Added

- `/admin` command allows server owners to designate server members as bot
administrators
  - Bot administrator designation grants permission to execute more sensitive
  commands
  - The server owner is by default considered a bot administrator and their
  designation as a bot administrator cannot be removed
  - Including the server owner, each server can have up to 25 designated bot
  administrators at a time
- `/poll` command allows bot administrators to create an availability poll for
the current week
  - The week is considered Monday through Sunday
  - Once a date has reached 10 votes, a private thread is automatically created,
  inviting all respondents and bot administrators to schedule and organise the
  custom game
  - Members that remove their availability for that day after the thread is
  created will lose access to that thread until they re-add their vote (not
  applicable to bot administrators)

#### Bugfixes

- Ensure all commands are executed in a traditional text channel
  - Users will receive a warning when attempting to execute commands in
  non-traditional text channel messageable channels, such as the chat area of
  voice channels
- Ensure the bot has the required permissions to send polls during execution of
the `/poll` command
- Use the correct number of parameters when inserting an entry into polls table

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
