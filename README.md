# mockbench

mockbench turns a Raspberry Pi Zero 2 W into a development bench for bare-metal work on a Raspberry Pi 5. It powers the board, boots it over the network, records everything it says, and debugs it, all over SSH.

> **Status:** being built. The [guide](docs/guide/README.md) covers what exists so far. The design is in the [issues](https://github.com/mfalagan/mockbench/issues), one for each milestone up to `v1.0.0`. The examples below show where it is going.

## What it will look like

Send a kernel and boot it:

```bash
tar -c -C build . | ssh mockbench.local mock let k = push, boot k 30s
```

Wait for something to happen, but never forever:

```bash
ssh mockbench.local mock wait uart has tests passed within 60s
```

Keep something for later:

```bash
ssh mockbench.local bench save good = push < good.tar
```

`mock` does things, and `bench` makes things last. Nothing is installed on your computer.

## How it is made

mockbench is designed and directed by mfalagan and implemented with Claude Code. Every milestone is designed in its issue before it is built, and every release is tested on real hardware.

## Licence

[MIT](LICENSE). The changes mockbench makes to OpenOCD will be published under OpenOCD's own licence, the GPL.
