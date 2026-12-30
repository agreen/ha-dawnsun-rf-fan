<img src="https://raw.githubusercontent.com/agreen/ha-dawnsun-rf-fan/main/custom_components/dawnsun_rf_fan/brand/icon.png" alt="" width="96" align="right">

# RF Ceiling Fan for Home Assistant

Control ceiling fans that use the **TX028C-S** remote (304 MHz), sold with Hampton Bay and Home
Decorators Collection fans. The **TR220A** remote (304.25 MHz) works too.
Setup can learn your remote from two presses of a button, or you pick it from a list. With a TX028C-S, each fan becomes a device in Home Assistant with:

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

> **Status: early test version.** Three real fans are controlled through this integration, two with a TX028C-S and one with a
> TR220A. Their owner reports that they work, without a check of every button. Not confirmed yet: the color and brightness
> buttons, and the TR220A's Power switch.

This is an unofficial project. It is not affiliated with DawnSun, Hampton Bay, Home Decorators Collection or The Home Depot.

## Which fans does it work with?

Look at the label on the back of the remote or inside its battery cover. The remote matters more than the name of the fan.

### Which remote do I pick?

Setup offers two remotes, which stand for two sets of codes. **Go by the exact model first:**

| Your remote | Pick | How we know |
| --- | --- | --- |
| TX028C-S | TX028C-S | Received from our own, and published by others |
| TX028C-2 | TX028C-S | [Published by an owner][spetry] |
| TR220A | TR220A | Received from our own |
| TR223A | TR220A | Received from our own. Its timer and wavy buttons aren't supported yet |
| TX028-RS, HD3 | TR220A | Published by owners ([TX028-RS][rs], [HD3][hd3]) |
| TX028-N, TX029 | probably TR220A | Our reading of the signal plots in their FCC filings |
| TX031 | maybe TR220A | The same, but its signal starts with a longer pulse, so it may not work |

**If your model isn't listed,** look at the remote:

1. It has a button that changes the **light's color**, or a **C** after the number, as in TX028**C**: try **TX028C-S** first.
2. It has an **O/D** (dimmer) switch: try **TR220A** first.
3. Neither: try **TR220A** first.

If the test during setup does nothing, go back and try the other one. We expect a fan to ignore the wrong codes, but
haven't tested that on every fan.

- That the C stands for color is our guess, from only two models.
- An LED light alone doesn't tell you. The TX028-RS came with an LED fan and uses the TR220A's codes.
- The FCC ID doesn't tell you either. `A25-TX028` covers remotes of both kinds.

### What has been tested

| Fan or remote | Light | Fan speeds | Based on |
| --- | --- | --- | --- |
| Our first fan, TX028C-S remote (fan model not recorded) | **Tested** with this integration | **Tested** with this integration | Its owner's report that it works, not a check of each speed |
| Our second fan, TX028C-S remote (fan model not recorded) | **Tested** with this integration | **Tested** with this integration | The same |
| Our third fan, TR220A remote (fan model not recorded) | **Tested** with this integration | **Tested** with this integration | The same |
| Home Decorators Collection Ashby Park 52 in. (59252), TX028C-S | **Uncertain**, see below | Expected: codes are identical | [Public recordings][flipper] of the remote that came with it, all 16 switch settings |
| Home Decorators Collection Beckford 52 in., **TX028C-2** remote | Expected: same codes | Expected: same codes | [spetryjohnson's project][spetry]. Pick TX028C-S during setup |
| Hampton Bay fans run by [rniemand's project][rniemand] | Expected: same codes | Expected: same codes | Its source code; remote model not stated |

**Tested** means a fan was seen to react. **Expected** means the codes match, but nobody has reported trying this integration.

**Ashby Park light.** In those recordings the files named light on and light off hold `7D` and `7E`. On our remote `7D` is
power off, and its light buttons send `72` and `71`. [Another project][patrickdk]
has the same meanings as our remote, so those two file names are probably mistakes. If your fan's speeds work but its light doesn't, please open an issue.

**Claimed elsewhere, not checked.** [One blog][blog] also lists the Ashby Park 59253 and 59259, Chelton 59246, Beckford
YG630BN and YG630MBK, and Mena 54 in. as TX028C-S fans. It gives no source.

### TR220A

The codes were received from one TR220A remote (Chungear, FCC ID `KUJCE10318`), and its fan reacts to this integration. Its fan,
light and power codes match rtl_433's [published decoder][ashby] for a Hampton Bay Ashby Park fan. Setup offers:

- a **fan**: off, low, medium, high
- **Toggle light**. This remote has one light code, so Home Assistant can't know whether the light is on
- a **Power** switch. Which of its two codes is on and which is off comes from owners of an [HD3][hd3] and a [TX028-RS][rs], and has not
  been confirmed on our TR220A's fan. It can't follow the light, so it shows as on only while the fan is on or after you turn it
  on. The HD3's owner says power on also sets the fan to high, which Home Assistant wouldn't show

It sends the light code of a remote whose O/D switch is on D. Hampton Bay's manual for a similar remote (TR221A) says D is for
dimmable bulbs and O for others.

These remotes use the same codes, so they may work if you pick TR220A. Nobody has tried it with this integration:

- **TR223A**, received at 304.19 MHz. Its timer and wavy buttons aren't supported yet
- [**HD3**][hd3], also at 304.25 MHz
- [**TX028-RS**][rs], near 304.05 MHz as far as its owner could tell. That owner never got a transmitter to control the fan

If you have one of these remotes, please
[tell us what happens](https://github.com/agreen/ha-dawnsun-rf-fan/issues/new?template=fan-report.yml).

### Unknown or probably not compatible

| Remote | Why |
| --- | --- |
| Other TX028 versions (TX028C-L, -N, -R and so on) | Unknown, see [Which remote do I pick?](#which-remote-do-i-pick). For the TX028-N, the plots in the FCC test reports for `A25-TX028` (page 19) and `A25-TXO28` (page 23) appear to show the TR220A's codes. That is our reading of the plots, not something the reports state. Sellers disagree on whether these remotes are interchangeable |
| Hampton Bay remotes with 12-bit codes, CHQ8BT7030T | [Recordings][flipper-fans] show a different, shorter code |
| Hampton Bay remotes with codes starting `D0BC` | [Similar signal][d0bc], different codes and timing |
| Harbor Breeze remotes with an `A25` FCC ID | Same way of sending bits, but different codes, frequency (315 MHz) and timing (about 440 to 490 / 880 to 950 µs). Home Assistant's [rf-protocols][rfp] library has its codes |

### Check your own remote

For a TX028C-S, with an RTL-SDR and [rtl_433](https://github.com/merbanan/rtl_433), run `rtl_433 -c tools/tx028.conf` and press a button.
If the code starts with `FC6` and ends in a byte from the [table below](#the-signal), your fan should work. Please open an
issue with your fan's model, the remote's label and what worked, so the table can grow.
There is a [form for it](https://github.com/agreen/ha-dawnsun-rf-fan/issues/new?template=fan-report.yml).

## Install

You need Home Assistant **2026.12 or later** and a transmitter that can send at 304 MHz.

**With HACS** (called *Marketplace* in Home Assistant 2026.11 and later):

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=agreen&repository=ha-dawnsun-rf-fan&category=integration)

Or open the three-dot menu, choose **Custom repositories**, and add `https://github.com/agreen/ha-dawnsun-rf-fan` with
type *Integration*. Download it, then restart Home Assistant.

**By hand:** copy `custom_components/dawnsun_rf_fan` into the `custom_components` folder of your Home Assistant
configuration, then restart Home Assistant.

Then:

1. Go to **Settings > Devices & services > Add integration** and search for **RF Ceiling Fan**.
2. Choose **Learn from the remote** and press a button on the remote when asked, twice in all. Home Assistant works out the
   remote and its switches. Then give the fan a name and pick your transmitter.
3. Choose **Send the test** to switch the light off and on, or save without testing.

**Learn needs a receiver** that hears 304 MHz and shows up in Home Assistant's radio frequency platform, like the sample board
below. It is only offered while a receiver is online. The fan reacts to your presses as usual. Learn has been tested with
recordings of our own three remotes, but not yet live in Home Assistant.

**Without a receiver,** or if the remote isn't heard, choose **Pick the remote by hand**:

1. Pick the model of your remote. If it isn't listed, see [Which remote do I pick?](#which-remote-do-i-pick)
2. Pick your transmitter, and your remote's switches from a list that shows the switch positions and the matching code, such as
   `up, down, up, down = 1010 (FC65)`. Either look at the four small switches under the battery cover, or go by the code
   if you already know it: a received code of `FC6574` is the line with `FC65`. Up is on.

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

    FC6     5             74
    fixed   DIP switches  button

**A short pulse counts as 1** and a long pulse as 0. That is how Holtek's data sheets, CAME, Flipper and RC Switch read this
kind of signal. rtl_433's Ashby Park decoder reads it the other way around, so subtract its codes from `FFFFFF` to compare.

**A switch that is on (up) is sent as 0.** You don't have to think about that: setup counts on as 1, so up, down, up, down is
`1010`, and the integration flips those 4 bits when it builds the code. That gives `0101`, the `5` in `FC65`.

| Button | Byte | Used here |
| --- | --- | --- |
| Power on | `7E` | yes |
| Power off (motor and light) | `7D` | yes |
| Fan off / low / medium / high | `77` / `76` / `75` / `74` | yes |
| Light on / off | `72` / `71` | yes |
| Brightness (repeats while held) | `6E` | yes |
| Light color (next one) | `6D` | yes |

| Property | Value |
| --- | --- |
| Frequency | 304.0 MHz |
| Modulation | On/off keying |
| Start | 400 µs on |
| Bit 1 | 800 µs off, 400 µs on |
| Bit 0 | 400 µs off, 800 µs on |
| Between repeats | 13.9 ms off |

### TR220A codes

The start is `FFF`, the switches work the same way, and the button is the last byte. Off, on, on, off gives `FFF9`.

| Button | Byte | Used here |
| --- | --- | --- |
| Fan off / high / medium / low | `00` / `01` / `02` / `03` | yes |
| Light, O/D switch on D / on O | `1B` / `1A` | `1B` |
| Power on / off, as reported for other remotes | `9A` / `9B` | yes |
| O/D switch moved to O / to D | `97` / `96` | no |

It uses 304.25 MHz, 380 µs short, 766 µs long and 12.65 ms between repeats. The real remote's pulses are a little shorter
than its pauses, and its repeats vary from 12.3 to 13.4 ms.

### How this relates to rf-protocols

[rf-protocols][rfp] is the library Home Assistant uses to describe radio signals.
This integration builds its commands on the library's `RadioFrequencyCommand` class, which is what lets it send through any
transmitter in Home Assistant. The library doesn't have these remotes yet. Their encoder is written in the library's own
style and kept in `rf_codes`, so it can be replaced by the library if it is accepted there.

Speed, brightness and color bytes match all 96 of those [public recordings][flipper], for every switch setting.

## Development

On Linux, macOS or WSL, with Python 3.14:

    uv venv && uv pip install -r requirements-test.txt
    uv pip install homeassistant==2026.12.4
    uv run --no-project python run_tests.py

The second line is there because the test plugin still brings Home Assistant 2026.10, which can't receive.

The signals live in `custom_components/dawnsun_rf_fan/rf_codes`, and what each remote can do in `models.py`. Neither depends on
Home Assistant itself. To add a remote with the same kind of signal, add its codes there and an entry to `MODELS`.

Up to version 0.4.0 this integration was called DawnSun RF Ceiling Fan, after a maker of these remotes. The repository and
the internal name `dawnsun_rf_fan` still carry it, because changing those would disconnect fans already set up. The icon is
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
