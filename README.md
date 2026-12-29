<img src="https://raw.githubusercontent.com/agreen/ha-dawnsun-rf-fan/main/custom_components/dawnsun_rf_fan/brand/icon.png" alt="" width="96" align="right">

# DawnSun RF Ceiling Fan for Home Assistant

Control ceiling fans that use the **TX028C-S** remote (304 MHz), sold with Hampton Bay and Home
Decorators Collection fans. The **TR220A** remote (304.25 MHz) is included too, but has not been tried on a fan yet.
You pick the remote during setup. With a TX028C-S, each fan becomes a device in Home Assistant with:

- a **fan**: off, low, medium, high
- a **light**: on, off
- **Change light color** and **Change brightness** buttons, with a **Brightness hold time** setting
- a **Power** switch for the motor and light together

There are two parts:

1. **This integration** knows the fans. It builds the codes and gives you the entities.
2. **A radio transmitter** sends them. It knows nothing about fans. The sample here is an ESP32 with a CC1101 radio
   running [ESPHome](https://esphome.io/), but any transmitter in Home Assistant's
   [radio frequency](https://www.home-assistant.io/integrations/radio_frequency/) platform that can send on/off keyed
   signals at 304 MHz should do.

> **Status: early test version.** One real fan has been controlled through this integration, and its owner reported that
> it works, including power on and off. The color and brightness buttons are new and have not been tried on a fan yet.

This is an unofficial project. It is not affiliated with DawnSun, Hampton Bay, Home Decorators Collection or The Home Depot.

## Which fans does it work with?

Look at the label on the back of the remote or inside its battery cover. The remote matters more than the name of the fan.
Go by the model, **TX028C-S** or **TR220A**. Don't go by the FCC ID: remotes with `A25-TX028` use at least
two different sets of codes.

| Fan or remote | Light | Fan speeds | Based on |
| --- | --- | --- | --- |
| Our first fan, TX028C-S remote (fan model not recorded) | **Tested** with this integration | **Tested** with this integration | Its owner's report that it works, not a check of each speed |
| Our second fan, TX028C-S remote (fan model not recorded) | **Partly tested**: on, sent by test firmware | Expected: same remote model | Our own recording and test send |
| Home Decorators Collection Ashby Park 52 in. (59252), TX028C-S | **Uncertain**, see below | Expected: codes are identical | [Public recordings][flipper] of the remote that came with it, all 16 switch settings |
| Home Decorators Collection Beckford 52 in., **TX028C-2** remote | Expected: same codes | Expected: same codes | [spetryjohnson's project][spetry]. Pick TX028C-S during setup |
| Hampton Bay fans run by [rniemand's project][rniemand] | Expected: same codes | Expected: same codes | Its source code; remote model not stated |

**Tested** means a fan was seen to react. **Expected** means the codes match, but nobody has reported trying this integration.

**Ashby Park light.** In those recordings the files named light on and light off hold `82` and `81`. On our remote `82` is
power off, and its light buttons send `8D` and `8E`. [Another project][patrickdk]
has the same meanings as our remote, so those two file names are probably mistakes. If your fan's speeds work but its light doesn't, please open an issue.

**Claimed elsewhere, not checked.** [One blog][blog] also lists the Ashby Park 59253 and 59259, Chelton 59246, Beckford
YG630BN and YG630MBK, and Mena 54 in. as TX028C-S fans. It gives no source.

### TR220A (not tested on a fan)

The codes were received from one TR220A remote (Chungear, FCC ID `KUJCE10318`), and nothing has been sent to its fan yet. Its fan,
light and power codes match rtl_433's [published decoder][ashby] for a Hampton Bay Ashby Park fan. Setup offers:

- a **fan**: off, low, medium, high
- **Toggle light**. This remote has one light code, so Home Assistant can't know whether the light is on
- a **Power** switch. Which code is on and which is off comes from owners of an [HD3][hd3] and a [TX028-RS][rs], and has not
  been tried on our TR220A's fan. It can't follow the light, so it shows as on only while the fan is on or after you turn it
  on. The HD3's owner says power on also sets the fan to high, which Home Assistant wouldn't show

It sends the light code of a remote whose O/D switch is on D. Hampton Bay's manual for a similar remote (TR221A) says D is for
dimmable bulbs and O for others.

Two other remotes are reported to use these codes, so they may work if you pick TR220A. Nobody has tried it:

- [**HD3**][hd3], also at 304.25 MHz
- [**TX028-RS**][rs], near 304.05 MHz as far as its owner could tell. That owner never got a transmitter to control the fan

If you have one of these remotes, please
[tell us what happens](https://github.com/agreen/ha-dawnsun-rf-fan/issues/new?template=fan-report.yml).

### Unknown or probably not compatible

| Remote | Why |
| --- | --- |
| Other TX028 versions (TX028C-L, -N, -R and so on) | Unknown. In the FCC test reports for `A25-TX028` (page 19) and `A25-TXO28` (page 23), the plots of a TX028-N appear to show the TR220A's codes. That is our reading of the plots, not something the reports state. Sellers disagree on whether these remotes are interchangeable |
| Hampton Bay remotes with 12-bit codes, CHQ8BT7030T | [Recordings][flipper-fans] show a different, shorter code |
| Hampton Bay remotes with codes starting `2F43` (`D0BC` in [this project][d0bc]) | [Similar signal][d0bc], different codes and timing |
| Harbor Breeze remotes with an `A25` FCC ID | Same way of sending bits, but different codes, frequency (315 MHz) and timing (about 440 to 490 / 880 to 950 µs). Home Assistant's [rf-protocols][rfp] library has its codes |

### Check your own remote

For a TX028C-S, with an RTL-SDR and [rtl_433](https://github.com/merbanan/rtl_433), run `rtl_433 -c tools/tx028.conf` and press a button.
If the code starts with `039` and ends in a byte from the [table below](#the-signal), your fan should work. Please open an
issue with your fan's model, the remote's label and what worked, so the table can grow.
There is a [form for it](https://github.com/agreen/ha-dawnsun-rf-fan/issues/new?template=fan-report.yml).

## Install

You need Home Assistant **2026.10 or later** and a transmitter that can send at 304 MHz.

**With HACS** (called *Marketplace* in Home Assistant 2026.11 and later):

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=agreen&repository=ha-dawnsun-rf-fan&category=integration)

Or open the three-dot menu, choose **Custom repositories**, and add `https://github.com/agreen/ha-dawnsun-rf-fan` with
type *Integration*. Download it, then restart Home Assistant.

**By hand:** copy `custom_components/dawnsun_rf_fan` into the `custom_components` folder of your Home Assistant
configuration, then restart Home Assistant.

Then:

1. Go to **Settings > Devices & services > Add integration** and search for **DawnSun RF Ceiling Fan**.
2. Pick the model of your remote.
3. Pick your transmitter, and your remote's switches from a list that shows the switch positions and the matching code, such as
   `up, down, up, down = 1010 (039A)`. Either look at the four small switches under the battery cover, or go by the code
   if you already know it: a received code of `039A8B` is the line with `039A`. Up is on. If your TX028C-S code starts
   with `FC6`, it is written the other way around, see [Old codes](#old-codes).
4. Choose **Send the test** to switch the light off and on, or save without testing.

Repeat for each fan. Fans are told apart by their switches, so two fans in range of each other need different settings.
To see or change the remote's code or the transmitter later, use **Reconfigure** on the integration's page.

## Sample ESPHome transmitter

This is a complete configuration for an ESP32 with a CC1101 radio module. It uses the
[esphome-cc1101-rf-proxy](https://github.com/agreen/esphome-cc1101-rf-proxy) package, whose README has the wiring, other
boards and settings. The package needs ESPHome 2026.12 or later.

```yaml
# Your own config for an ESP32 board, for ESPHome Device Builder. The secrets go in Device Builder's own Secrets.

substitutions:
  name: rf-proxy-a1b2c3         # any unique name. Boards you adopt get the end of their MAC address here
  friendly_name: RF Proxy a1b2c3

packages:
  agreen.cc1101-rf-proxy: github://agreen/esphome-cc1101-rf-proxy/cc1101-rf-proxy-esp32.yaml@main

esphome:
  name: ${name}
  name_add_mac_suffix: false    # the name above is already complete
  friendly_name: ${friendly_name}

api:
  encryption:
    key: !secret api_encryption_key

ota:
  - id: !extend ota_esphome
    encryption:                 # wireless updates need the same key

wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
```

Power the CC1101 from **3.3 V, not 5 V**, and connect an antenna before sending. Once Home Assistant has added the board,
pick its **RF Transmitter** when you set up a fan.

If a fan doesn't react, the radio module may be off frequency. The package has a **Frequency Offset** setting for that.
Check the rules for radio transmitters where you live.

If the board can't join your Wi-Fi, it opens a hotspot without a password. The package's README says how to add one.

## Good to know

- **The state is a best guess.** The fan never reports back, so Home Assistant shows what it last sent. If someone uses
  the physical remote, or the fan misses a signal, Home Assistant won't notice.
- **Power** has its own codes for on and off, and shows as on while the fan or light is on. After you turn it back on,
  Home Assistant shows what was on before. On our first fan the speed did come back; the light is assumed to do the same.
- **On and off are separate codes**, not a toggle. Sending "off" to a fan that is already off should do no harm.
- **Turning the fan on** without a speed uses the last speed, or low the first time.
- **Brightness and color are buttons, not a slider or a color picker.** The remote only has "change" buttons, and the
  fan never says where it is. Brightness turns around at both ends, and the fan remembers both settings, so there is no
  known point to count from either.
- **Change brightness** acts like holding the remote's button for the **Brightness hold time**, 0.3 to 4 seconds. Press it
  again to go further. We haven't checked whether the shortest hold changes anything. The limit is there because an
  ESP32 transmitter can restart itself if a single send takes 5 seconds or more.
- **If you rename the transmitter's entity ID**, pick it again with **Reconfigure**.

## The signal

This is the TX028C-S. The TR220A works the same way, see [its codes](#tr220a-codes).

A press is one fixed 24-bit code, sent 7 times, or for as long as brightness is held:

    039     A             8B
    fixed   DIP switches  button

**A long pulse counts as 1** on this remote, and a short pulse as 0. That is a choice for each remote, so that its codes
read naturally. It changes how codes are written, not what is sent. The switches are 4 bits, switch 1 first. Up (on) is
`1` and down is `0`, so up, down, up, down is `1010` = `A`.

| Button | Byte | Used here |
| --- | --- | --- |
| Power on | `81` | yes |
| Power off (motor and light) | `82` | yes |
| Fan off / low / medium / high | `88` / `89` / `8A` / `8B` | yes |
| Light on / off | `8D` / `8E` | yes |
| Brightness (repeats while held) | `91` | yes |
| Light color (next one) | `92` | yes |

| Property | Value |
| --- | --- |
| Frequency | 304.0 MHz |
| Modulation | On/off keying |
| Start | 400 µs on |
| Bit 1 | 400 µs off, 800 µs on |
| Bit 0 | 800 µs off, 400 µs on |
| Between repeats | 13.9 ms off |

### TR220A codes

**A short pulse counts as 1** on this remote, and a long pulse as 0. That way its fan and light codes stay small, and it is
how Holtek's data sheets, CAME, Flipper and RC Switch read this kind of signal. rtl_433's Ashby Park decoder counts a long
pulse as 1, so subtract its codes from `FFFFFF` to compare.

The start is `FFF`, then the switches, then the button byte. A switch that is on sends a long pulse here too, which makes it
a `0`: off, on, on, off is sent as `1001`, so the codes start with `FFF9`. In setup, on is always `1`.

| Button | Byte | Used here |
| --- | --- | --- |
| Fan off / high / medium / low | `00` / `01` / `02` / `03` | yes |
| Light, O/D switch on D / on O | `1B` / `1A` | `1B` |
| Power on / off, as reported for other remotes | `9A` / `9B` | yes |
| O/D switch moved to O / to D | `97` / `96` | no |

It uses 304.25 MHz, 380 µs short, 766 µs long and 12.65 ms between repeats. The real remote's pulses are a little shorter
than its pauses, and its repeats vary from 12.3 to 13.4 ms.

### Old codes

Which pulse counts as 1 is only a way of writing things down. Up to version 0.4.0 this project counted a **short** pulse as
1, and [rniemand's project][rniemand] still does. Every bit is the other way around there, but the signal sent is exactly
the same. To convert one of its codes, subtract it from `FFFFFF`.

These are the TX028C-S codes:

| | Old | New |
| --- | --- | --- |
| Start of every code | `FC6` | `039` |
| Switches up, down, up, down | `5` | `A` |
| Switches down, up, up, up | `8` | `7` |
| Switches all up / all down | `0` / `F` | `F` / `0` |
| Power on / off | `7E` / `7D` | `81` / `82` |
| Fan off / low / medium / high | `77` / `76` / `75` / `74` | `88` / `89` / `8A` / `8B` |
| Light on / off | `72` / `71` | `8D` / `8E` |
| Brightness | `6E` | `91` |
| Light color | `6D` | `92` |
| Example: fan high, up, down, up, down | `FC6574` | `039A8B` |

### How this relates to rf-protocols

[rf-protocols][rfp] is the library Home Assistant uses to describe radio signals.
This integration builds its commands on the library's `RadioFrequencyCommand` class, which is what lets it send through any
transmitter in Home Assistant. The library doesn't have these remotes yet. Their encoder is written in the library's own
style and kept in `rf_codes`, so it can be replaced by the library if it is accepted there.

Speed, brightness and color bytes match all 96 of those [public recordings][flipper], for every switch setting.

## Development

On Linux, macOS or WSL, with Python 3.14:

    uv venv && uv pip install -r requirements-test.txt
    uv run --no-project pytest

The signals live in `custom_components/dawnsun_rf_fan/rf_codes`, and what each remote can do in `models.py`. Neither depends on
Home Assistant itself. To add a remote with the same kind of signal, add its codes there and an entry to `MODELS`.

"DawnSun" comes from the `A25` FCC prefix, which a manual index lists under DawnSun Electronic Technology. The icon is
original artwork ([source](assets/icon.svg)). Licensed under [MIT](LICENSE).

[ashby]: https://github.com/merbanan/rtl_433/blob/master/conf/hamptonbay-ceilingfan.conf
[flipper]: https://github.com/UberGuidoZ/Flipper/tree/main/Sub-GHz/Ceiling_Fans/TX028C-S_Remote
[flipper-fans]: https://github.com/UberGuidoZ/Flipper/tree/main/Sub-GHz/Ceiling_Fans
[rs]: https://github.com/owenb321/hampton-bay-fan-mqtt/issues/9
[spetry]: https://github.com/spetryjohnson/cc1101-mqtt-fan-controller
[patrickdk]: https://github.com/patrickdk77/hampton-bay-fan-mqtt/blob/63cef7b0351bd971da3907f2c56c40b933e0ef01/rf-fans/hamptonbay2.cpp
[rniemand]: https://github.com/rniemand/hampton-bay-fan-mqtt
[blog]: https://hampton-ceilingfans.com/tx028c-s-hampton-bay-remote-compatibility/
[hd3]: https://community.home-assistant.io/t/hampton-bay-fan-rf-mqtt-bridge/205589/25
[d0bc]: https://github.com/alexandrezia/hampton-bay-fan-flipper
[rfp]: https://github.com/home-assistant-libs/rf-protocols
