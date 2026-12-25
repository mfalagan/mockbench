# What you need

- A **Raspberry Pi Zero 2 W** and a power supply for it. Other models, including the first Zero and the Zero W, will not work.
- A **microSD card** of 8 GB or more, and a way to connect it to your computer. Everything on the card will be erased.
- A **2.4 GHz Wi-Fi network**, with its name and password. The Zero 2 W cannot use 5 GHz networks. Your computer must be on the same network.
- A **computer** with SSH and [Raspberry Pi Imager](https://www.raspberrypi.com/software/) version 2.0 or later. Older versions appear to work, but your settings never reach the card. Some Linux distributions still package an older one, so download it from that page and check the version when it starts.
- An **SSH key** on that computer. mockbench accepts keys only, never passwords. If the file `~/.ssh/id_ed25519.pub` does not exist, create a key with:

  ```bash
  ssh-keygen -t ed25519
  ```

Next: [Flashing the card](flashing-the-card.md)
