# Updating and rolling back

The card holds two systems, A and B. One is running and the other is spare. An update goes to the spare one, so the running one is never changed, and you can always go back.

A card flashed with `v0.1.0` has only one system and cannot update itself. [Flash it again](flashing-the-card.md) once.

## Update

```bash
ssh mockbench bench update
```

This downloads the newest release, writes it to the spare system, checks what was written, and restarts into it as a trial. It takes several minutes. If you already have the newest release, nothing happens.

The Zero then takes a few minutes to start. The new system is kept only if it is healthy: the Zero is on your network and answers over SSH, and every mockbench service is running. To see how it went:

```bash
ssh mockbench bench status
```

```
build 0123456789abcdef0123456789abcdef01234567
system B
spare A: build 89abcdef0123456789abcdef0123456789abcdef
last change: B was kept
```

If the new system is not healthy after 10 minutes, or stops responding, the Zero restarts into the old one by itself. The last line then says so. You do not have to touch anything. Your Wi-Fi must be working during an update: without it the new system looks unhealthy, and is not kept.

If the update is interrupted, because the power or the Wi-Fi goes, the running system is not affected. Run it again.

To install a particular release, name it: `bench update v0.2.0`.

To install an image from your computer, send it:

```bash
ssh mockbench bench update - < mockbench.img.xz
```

## Roll back

```bash
ssh mockbench bench rollback
```

The Zero restarts into the other system, and keeps it if it is healthy, just as with an update. Run it again to return. It is refused if the spare system is empty, or was never healthy.

## What is kept

Updating and rolling back both keep:

- your Wi-Fi, user, password and SSH keys, and the name of the Zero
- the identity of the Zero, so SSH does not warn you
- everything in your home folder

Anything else you changed stays with the system you changed it in. That includes packages you installed with `apt`.

## If the Zero does not come back

The Zero recovers by itself from a system that stops or does not answer. It cannot recover if the very first files it reads are damaged. `bench update` checks what it wrote to avoid that. If the Zero has not answered for 20 minutes, disconnect the power for 10 seconds and connect it again: it starts the system that last worked.
