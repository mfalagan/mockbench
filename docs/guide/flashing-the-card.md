# Flashing the card

This writes mockbench to the microSD card, with your Wi-Fi and an SSH key already in it. Raspberry Pi Imager is the only way to install mockbench.

## 1. Create a key for the bench

mockbench accepts SSH keys only, never passwords. Create a key just for it:

```bash
ssh-keygen -t ed25519 -f ~/.ssh/mockbench -C mockbench
```

This makes two files: `~/.ssh/mockbench`, which is secret, and `~/.ssh/mockbench.pub`, which goes on the card. A key of its own means that you can copy it to every computer that uses the bench without sharing your personal one.

Leave the passphrase empty if scripts will use the bench on their own. If you set one, load the key with `ssh-add ~/.ssh/mockbench` before running scripts.

## 2. Write the card

Download `mockbench.rpi-imager-manifest` from the [releases page](https://github.com/mfalagan/mockbench/releases). It tells Imager where the image is and how to set it up. Imager downloads the image itself.

Put the card in your computer and open the file with Imager. If a double click does not do it, start Imager and choose **App options**, then **Content repository**, **Edit**, **Use custom file**, and pick the file. The title of the window ends with "Using data from mockbench.rpi-imager-manifest".

Then go through Imager's steps:

| Step | What to choose |
|---|---|
| Device | Raspberry Pi Zero 2 W |
| OS | mockbench, followed by its version |
| Storage | Your card. Check its size: everything on it will be erased. |
| Hostname | The name of the Zero on your network. This guide uses `mockbench`. |
| Localisation | The capital city of your country. Imager fills in the time zone and keyboard, and sets the Wi-Fi rules for your country. |
| User | Any user name, and a password. The password is for `sudo`, not for logging in. |
| Wi-Fi | The name and password of your 2.4 GHz network |
| Remote access | Turn on **Enable SSH** and choose **Use public key authentication**. Then press **Browse** and choose `mockbench.pub`, or paste its contents and press **Add**. |

Do not skip any of these steps, and do not choose password authentication for SSH: mockbench refuses passwords, so you would be locked out. If that happens, flash the card again.

On the last page, check that the storage is your card, and press **Write**.

## 3. Tell SSH about the bench

Add this to `~/.ssh/config` on your computer, with the user name you chose in Imager. If you chose another hostname, change `mockbench.local` too, and keep the `.local`.

```
Host mockbench
    HostName mockbench.local
    User your-user-name
    IdentityFile ~/.ssh/mockbench
    IdentitiesOnly yes
    HostKeyAlias mockbench
```

From now on the bench is simply `ssh mockbench`, whatever its hostname and user are. The rest of this guide, and mockbench's own scripts, rely on that name.

To use the bench from another computer, copy `~/.ssh/mockbench` and this part of the configuration to it. The key must be readable only by you: `chmod 600 ~/.ssh/mockbench`.

## 4. Start the Zero

Put the card in the Zero and connect the power to the port marked `PWR IN`. The first start takes a few minutes, because the Zero sets itself up. Then, from your computer:

```bash
ssh mockbench bench status
```

Answer `yes` when SSH asks about the new host. mockbench answers with the build it is running:

```
build 0123456789abcdef0123456789abcdef01234567
system A
spare B: empty
```

Next: [Updating and rolling back](updating.md)

## If it does not answer

- **"Remote host identification has changed"**: you have flashed the card again, so the Zero has a new identity. Forget the old one with `ssh-keygen -R mockbench`.
- **"Could not resolve hostname"**: wait a few minutes and try again. If it goes on, check the `HostName` in your SSH configuration. If that is right, the Zero is probably not on your Wi-Fi. Check that the network is 2.4 GHz and flash the card again, typing the network name and password with care.
- **"Permission denied (publickey)"**: the Zero does not know your key, or the `User` in your SSH configuration is not the one you chose in Imager. If the user is right, flash the card again and check the Remote access step.
