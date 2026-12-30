# platform-st

<p align="left">
  <a href="https://github.com/mrXena/platform-st/stargazers"><img src="https://img.shields.io/github/stars/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Stars" alt="GitHub stars"></a>
  <a href="https://github.com/mrXena/platform-st/network/members"><img src="https://img.shields.io/github/forks/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Forks" alt="GitHub forks"></a>
  <a href="https://github.com/mrXena/platform-st/actions/workflows/ci.yml"><img src="https://github.com/mrXena/platform-st/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-blue?style=flat-square" alt="License"></a>
  <img src="https://img.shields.io/badge/Language-C99-00599C?style=flat-square" alt="Language">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
</p>

[简体中文](README.md) | English

The [mrX](https://github.com/mrXena/mrX) port for STM32 Cortex-M projects uses
the startup files, clock tree and HAL from your Cube project. HardTree selects
the peripherals owned by mrX.

[Capabilities](#capabilities) · [Quick start](#quick-start) · [Peripheral guide](#peripheral-guide) · [Troubleshooting](#troubleshooting) · [Local checks and CI](#local-checks-and-ci)

## Architecture

```text
Application -> mrX kernel / driver APIs
                      |
             stm32/platform/
             |-- port/       mr_port_*
             `-- drivers/    HardTree -> peripheral instances
                      |
             STM32Cube HAL + CMSIS
```

## Repository layout

```text
platform-st/
├── stm32/
│   ├── package.toml       # Package manifest
│   ├── README.md          # Installed port guide
│   ├── include/platform/  # Kconfig + mr_platform.h + mr_stm32_tim.h
│   └── platform/          # platform.c + port/ + drivers/
├── documents/             # Documentation index
├── ci/stm32/              # SDK build checks and board examples
└── ci/run.py              # Local CI entry point
```

## Capabilities

| Area          | STM32                                                                                                                   |
|---------------|-------------------------------------------------------------------------------------------------------------------------|
| Time          | SysTick for system ticks; optional high-resolution timing on cores with DWT                                             |
| I/O           | GPIO / EXTI, UART, I2C, SPI and Ethernet                                                                                |
| Control       | ADC, DAC, DMA, timers, PWM and independent watchdog                                                                     |
| Device limits | Flash requires 128-bit quadword programming and sector erase. Ethernet requires a MAC with `DMACSR` and a matching HAL. |

Availability depends on the device, package, SDK and wiring. Start with a build
fixture: [f103](ci/stm32/f103.hts) · [f407](ci/stm32/f407.hts) · [h563](ci/stm32/h563.hts) · [h743](ci/stm32/h743.hts)

## Quick start

### 1. Install the port

Prepare Python 3.11+, Git and a board project. Run in the mrX `develop` root.
Uninstall any previous platform first.

```bash
python -m pip install -r scripts/requirements.txt
python scripts package install https://github.com/mrXena/platform-st.git --ref main --path stm32
python scripts package status st,stm32 --check
python scripts kconfig
```

The offline guide is at `platform/README.md`. For reproducible builds, merge
this entry into `packages.toml`, replace `main` with a tested commit ID and run
`python scripts package sync`.

```toml
[packages]
"st,stm32" = { git = "https://github.com/mrXena/platform-st.git", path = "stm32", ref = "main" }
```

### 2. Configure the board and assign resources

1. Set `MR_CFG_STM32_HAL_HEADER` to the HAL header used by the project, such as
   `stm32f4xx_hal.h` on F407. Keep the device defines, HAL modules and CMSIS
   include paths from Cube.
2. Enable the required drivers. For GPIOA on F407, set `st,gpiox` to `GPIOA` and
   supply a board clock callback in `st,clken`. Assign each EXTI handler to a
   single owner.
3. Call `mr_user_init()` after `HAL_Init()` and `SystemClock_Config()`. The port
   provides `HAL_IncTick()`; call it exactly once per HAL tick from SysTick.

### 3. Describe peripherals and build

From [f407.hts](ci/stm32/f407.hts) — enable `MR_USE_DRIVER_GPIO`, place this
GPIO node inside the root of `board.hts` and adapt the port, masks or callbacks
to your board.

```dts
gpio_a: gpio-a {
    compatible = "st,stm32-gpio";
    status = "early";
    st,gpiox = GPIOA;
    st,clken = board_gpioa_clock_enable;
    st,irq-handler-0 = EXTI0_IRQHandler;
};
```

```bash
python scripts htc -i board.hts --require-binding --strict-bindings
```

Add `include/` to the search path and compile the framework with the installed
`platform/` sources. For GNU ld, run
`python scripts sections -i <linker-script>` on the application script to retain
registration sections and the original memory layout.

## Peripheral guide

The [STM32 port guide](stm32/README.md) (Chinese) lists HardTree properties,
resource requirements and limits.

[GPIO](stm32/README.md#gpio) · [UART](stm32/README.md#uart) · [SPI and I2C](stm32/README.md#spi-与-i2c) · [Timers and PWM](stm32/README.md#定时器与-pwm) · [ADC and DAC](stm32/README.md#adc-与-dac) · [DMA](stm32/README.md#dma) · [Flash](stm32/README.md#flash) · [Ethernet](stm32/README.md#ethernet) · [IWDG](stm32/README.md#iwdg)

## Troubleshooting

- `stm32xxxx_hal.h` is a placeholder. Check `mr_config.h` and the HAL include
  path.
- For missing or doubled ticks, trace calls from SysTick to `HAL_IncTick()`.
  Disable `MR_USE_CLOCK_HIRES` on cores without DWT.
- To remove this port, run `python scripts package uninstall st,stm32` and
  update the project dependency list.

## Local checks and CI

ARM GCC compiles the platform against the SDK using the board fixtures above.
Linking, flashing and hardware validation belong to the application project.

Run from this repository with the mrX `develop` checkout at `../mrX` and the
required toolchain on PATH:

```bash
python -m pip install -r ../mrX/scripts/requirements.txt
python ci/run.py --list
python ci/run.py --mrx ../mrX --job f407
```

## Documentation

- [Package and documentation index](documents/README.md)
- [STM32 · Port guide (Chinese)](stm32/README.md) · [Kconfig](stm32/include/platform/Kconfig) · [package.toml](stm32/package.toml)
- [mrX · Integration](https://github.com/mrXena/mrX/blob/develop/documents/usage.md) · [Packages](https://github.com/mrXena/mrX/blob/develop/documents/scripts/package/package.md) · [Port API](https://github.com/mrXena/mrX/blob/develop/documents/platform/platform.md)
- [Test matrix and tools](ci/README.md) · [GitHub Actions](https://github.com/mrXena/platform-st/actions/workflows/ci.yml)

## License

[Apache-2.0](LICENSE)
