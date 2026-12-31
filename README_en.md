# platform-st

<p align="left">
  <a href="https://github.com/mrXena/platform-st/stargazers"><img src="https://img.shields.io/github/stars/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Stars" alt="GitHub stars"></a>
  <a href="https://github.com/mrXena/platform-st/network/members"><img src="https://img.shields.io/github/forks/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Forks" alt="GitHub forks"></a>
  <a href="https://github.com/mrXena/platform-st/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/mrXena/platform-st/ci.yml?branch=main&style=flat-square&label=CI" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-blue?style=flat-square" alt="License"></a>
  <img src="https://img.shields.io/badge/Language-C99-00599C?style=flat-square" alt="Language">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
</p>

[简体中文](README.md) | English

**platform-st** is the [mrX](https://github.com/mrXena/mrX) platform package for STM32 Cortex-M projects. It keeps your STM32Cube startup files, clock tree, and HAL, and uses HardTree to describe and instantiate mrX-managed peripherals.

## Architecture Overview

```text
  +-------------------------------------------------------------------+
  |           Your STM32 Application (CubeMX / Startup / HAL)         |
  +---------------------------------+---------------------------------+
                                    | Call API / mr_user_init()
                                    v
  +-------------------------------------------------------------------+
  |                      mrX Framework Core                           |
  |              kernel / libc / drivers / fs / components            |
  +---------------------------------+---------------------------------+
                                    | mr_port_* & driver ops
                                    v
  +-------------------------------------------------------------------+
  |                platform-st (installed to platform/)               |
  |  +--------------------------+----------------------------------+  |
  |  | port/                    | drivers/                         |  |
  |  | SysTick / DWT / IRQ /Log | HardTree -> peripheral instances |  |
  |  +--------------------------+----------------------------------+  |
  +---------------------------------+---------------------------------+
                                    |
                                    v
  +-------------------------------------------------------------------+
  |                    STM32Cube HAL + CMSIS                          |
  +-------------------------------------------------------------------+
```

## Key Features

- **Low-Intrusion Cube Integration**: Keeps your existing STM32Cube startup files, clock tree, device macros, HAL module configuration, and CMSIS include paths.
- **Complete System Port**: SysTick drives the system tick; cores with DWT can enable high-resolution timing (`MR_USE_CLOCK_HIRES`).
- **On-Chip Peripheral Drivers**: Covers GPIO / EXTI, UART, I2C, SPI, ADC, DAC, DMA, Timers, PWM, Independent Watchdog (IWDG), Flash, and Ethernet.
- **Hardware-Decoupled Configuration**: HardTree (`.hts`) binds peripheral instances and board-level clock/IRQ callbacks so different boards can share the same driver code.
- **Device Limits**: The Flash backend requires 128-bit quadword programming and sector erase; Ethernet requires a MAC with `DMACSR` and a matching HAL.

## Directory Structure

```text
platform-st/
├── stm32/
│   ├── package.toml       # Install manifest (package st,stm32)
│   ├── README.md          # Installed STM32 manual (platform/README.md)
│   ├── include/platform/  # Kconfig, mr_platform.h, mr_stm32_tim.h
│   └── platform/          # platform.c, port/, and on-chip drivers/
├── documents/             # Documentation index
├── ci/                    # SDK build scripts, board samples, and CI runner
└── LICENSE                # Apache-2.0 license
```

## Quick Start

- **Prerequisites**: Python 3.11+, Git, an existing STM32Cube HAL project, and your target cross-compiler toolchain.
- **Working directory**: Run steps 1–4 from the **`mrX/` root directory**. Only one platform package can be installed per project; uninstall the previous one before switching (`python scripts package uninstall <old-pkg>`).

### 1. Install Host Tool Dependencies

```bash
python -m pip install -r scripts/requirements.txt
```

### 2. Install the STM32 Platform Package

```bash
python scripts package install https://github.com/mrXena/platform-st.git --ref main --path stm32
```

> For reproducible team projects, declare the dependency in `packages.toml` (replace `main` with a verified commit SHA) and run `python scripts package sync`:
>
> ```toml
> [packages]
> "st,stm32" = { git = "https://github.com/mrXena/platform-st.git", path = "stm32", ref = "main" }
> ```

### 3. Configure Kconfig

Open menuconfig and generate `include/mrX/mr_config.h`:

```bash
python scripts kconfig
```

Check these key options:

- `MR_CFG_STM32_HAL_HEADER`: Set it to the HAL header used by your project (e.g., `stm32f4xx_hal.h` for F407).
- Enable the peripheral drivers you need (e.g., `MR_USE_DRIVER_GPIO`).
- Disable `MR_USE_CLOCK_HIRES` on cores without DWT (such as some Cortex-M0/M0+ parts).

### 4. Describe Peripherals and Generate Headers

Add the peripherals managed by mrX under the root node of `board.hts` (example from [f407.hts](ci/stm32/f407.hts)):

```dts
gpio_a: gpio-a {
    /* Bind STM32 GPIO backend and auto-init at early stage */
    compatible = "st,stm32-gpio";
    status = "early";
    /* HAL port instance and board clock-enable callback */
    st,gpiox = GPIOA;
    st,clken = board_gpioa_clock_enable;
    /* EXTI0 IRQ handler symbol */
    st,irq-handler-0 = EXTI0_IRQHandler;
};
```

Compile the hardware tree to generate `mr_hardgen.h`:

```bash
python scripts htc -i board.hts --require-binding --strict-bindings
```

See full board samples: [f103](ci/stm32/f103.hts) · [f407](ci/stm32/f407.hts) · [h563](ci/stm32/h563.hts) · [h743](ci/stm32/h743.hts).

### 5. Add to Your Build and Linker Script

- Add `<mrX>/include` to your include paths and compile the framework and installed `platform/` `.c` sources directly into the link (do not archive them into a static library first, or linker-section registrations will be dropped).
- For **GNU ld**, patch your linker script (not needed for Keil MDK / armlink):

```bash
python scripts sections -i <linker_script>.lds
```

### 6. Initialize the Framework in Your Application

Call `mr_user_init()` once after `HAL_Init()` and `SystemClock_Config()`:

```c
#include <mrX.h>

int main(void) {
    /* 1. Initialize Cube HAL and board clocks */
    HAL_Init();
    SystemClock_Config();

    /* 2. Initialize mrX platform, kernel services, and registered initcalls */
    mr_user_init();

    /* 3. Enter application main loop */
    while (1) {
    }
}
```

> **Note**: This platform provides `HAL_IncTick()`. Ensure SysTick calls it only once per HAL tick. When using EXTI, ensure each `EXTIx_IRQHandler` has a single implementation.

## Troubleshooting

- **Missing `stm32xxxx_hal.h`**: That is a placeholder default. Update `MR_CFG_STM32_HAL_HEADER` in Kconfig and check your HAL include paths.
- **Tick runs twice as fast or stalls**: Verify how many times SysTick calls `HAL_IncTick()`. Disable `MR_USE_CLOCK_HIRES` on cores without DWT.
- **Switching platforms**: Run `python scripts package uninstall st,stm32` first and update `packages.toml`.

## Local Verification & CI

Run from this repository root with `mrX` checked out at `../mrX` and ARM GCC installed. CI verifies object compilation against the SDK; linking, flashing, and hardware testing must be done in your application project.

```bash
python -m pip install -r ../mrX/scripts/requirements.txt
python ci/run.py --list
python ci/run.py --mrx ../mrX --job f407
```

## Documentation Navigation

| Category | Documents | Description |
|:---|:---|:---|
| **Platform Manual** | [STM32 Manual](stm32/README.md) · [Docs Index](documents/README.md) | Installed peripheral manual, properties, and limits (Chinese) |
| **Peripherals** | [GPIO](stm32/README.md#gpio) · [UART](stm32/README.md#uart) · [SPI & I2C](stm32/README.md#spi-与-i2c) · [Timer & PWM](stm32/README.md#定时器与-pwm) · [ADC & DAC](stm32/README.md#adc-与-dac) · [DMA](stm32/README.md#dma) · [Flash](stm32/README.md#flash) · [Ethernet](stm32/README.md#ethernet) · [IWDG](stm32/README.md#iwdg) | HardTree attributes, resource usage, and limits |
| **Config & Manifest** | [Kconfig](stm32/include/platform/Kconfig) · [package.toml](stm32/package.toml) | Platform options and install file mapping |
| **mrX Framework** | [Usage Guide](https://github.com/mrXena/mrX/blob/develop/documents/usage.md) · [Package Management](https://github.com/mrXena/mrX/blob/develop/documents/scripts/package/package.md) · [Platform Layer](https://github.com/mrXena/mrX/blob/develop/documents/platform/platform.md) | General integration, package commands, and `mr_port_*` contract |
| **Verification & CI** | [CI Matrix & Toolchains](ci/README.md) · [GitHub Actions](https://github.com/mrXena/platform-st/actions/workflows/ci.yml) | Build matrix, local reproduction, and CI status |

## License

This project is licensed under the [Apache-2.0](LICENSE) License.
