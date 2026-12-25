# Flashing the card

This writes mockbench to the microSD card, with your Wi-Fi and your SSH key already in it. Raspberry Pi Imager is the only way to install mockbench.

## 1. Download

From the [releases page](https://github.com/mfalagan/mockbench/releases), download these two files into the same folder:

- `mockbench.img.xz`, the image. Do not unpack it.
- `mockbench.rpi-imager-manifest`, which tells Imager how to set it up.

While the mockbench repository is private, Imager cannot download the image itself. Tell the manifest to use your copy by running this in that folder:

```bash
sed "s|\"url\": \"https://.*/|\"url\": \"file://$PWD/|" mockbench.rpi-imager-manifest > local.rpi-imager-manifest
```

## 2. Write the card

Put the card in your computer and open `local.rpi-imager-manifest` with Imager. If a double click does not do it, start Imager and choose **App options**, then **Content repository**, **Edit**, **Use custom file**, and pick the file. The title of the window ends with "Using data from local.rpi-imager-manifest".

Then go through Imager's steps:

| Step | What to choose |
|---|---|
| Device | Raspberry Pi Zero 2 W |
| OS | mockbench |
| Storage | Your card. Check its size: everything on it will be erased. |
| Hostname | `mockbench` |
| Localisation | The capital city of your country. Imager fills in the time zone and keyboard, and sets the Wi-Fi rules for your country. |
| User | A user name and a password. Use the user name you have on your computer, so that you do not have to type it with every command. The password is for `sudo`, not for logging in. |
| Wi-Fi | The name and password of your 2.4 GHz network |
| Remote access | Turn on **Enable SSH** and choose **Use public key authentication**. Then press **Browse** and choose your `.pub` file, or paste its contents and press **Add**. |

Do not skip any of these steps, and do not choose password authentication for SSH: mockbench refuses passwords, so you would be locked out. If that happens, flash the card again.

On the last page, check that the storage is your card, and press **Write**.

## 3. Start the Zero

Put the card in the Zero and connect the power to the port marked `PWR IN`. The first start takes a few minutes, because the Zero sets itself up. Then, from your computer:

```bash
ssh mockbench.local bench status
```

Answer `yes` when SSH asks about the new host. mockbench answers with the build it is running:

```
build 0123456789abcdef0123456789abcdef01234567
```

If your user name on the Zero is different from the one on your computer, write it in front: `ssh name@mockbench.local bench status`.

## If it does not answer

- **"Remote host identification has changed"**: you have flashed the card again, so the Zero has a new identity. Forget the old one with `ssh-keygen -R mockbench.local`.
- **"Could not resolve hostname"**: wait a few minutes and try again. If it goes on, the Zero is probably not on your Wi-Fi. Check that the network is 2.4 GHz and flash the card again, typing the network name and password with care.
- **"Permission denied (publickey)"**: the Zero does not know your key, or you are using a different user name. Flash the card again and check the User and Remote access steps.
